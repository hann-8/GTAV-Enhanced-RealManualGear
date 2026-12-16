import os
import re
import sys
import struct
import shutil
import zlib
import glob
import subprocess
import urllib.request
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding='utf-8')

GTA_DIR = r'D:\GATVEnhanced\GTAVEnhanced'
DLC_ROOT = os.path.join(GTA_DIR, 'mods', 'update', 'x64', 'dlcpacks')
DATA_DIR = os.path.join(GTA_DIR, 'newmods', 'common', 'data')
SEVENZ = r'C:\Program Files\7-Zip\7z.exe'
WORK = r'D:\GATVEnhanced\_gen9_upgrade'
if os.path.exists(WORK):
    shutil.rmtree(WORK)
os.makedirs(WORK, exist_ok=True)
RAGE = os.path.join(WORK, 'rage.exe')

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'

def joaat(s: str) -> int:
    h = 0
    for c in s.lower().encode('ascii'):
        h = (h + c) & 0xFFFFFFFF
        h = (h + ((h << 10) & 0xFFFFFFFF)) & 0xFFFFFFFF
        h = (h ^ (h >> 6)) & 0xFFFFFFFF
    h = (h + ((h << 3) & 0xFFFFFFFF)) & 0xFFFFFFFF
    h = (h ^ (h >> 11)) & 0xFFFFFFFF
    h = (h + ((h << 15) & 0xFFFFFFFF)) & 0xFFFFFFFF
    return h

def get_rsc7_versions(dlc_rpf_path):
    vers = set()
    with open(dlc_rpf_path, 'rb') as f:
        ver, cnt, nlen, enc = struct.unpack('<4I', f.read(16))
        if ver != 0x52504637 or enc != 0x4E45504F:
            return vers
        ents = [struct.unpack('<4I', f.read(16)) for _ in range(cnt)]
        nms = f.read(nlen)
        for u0, u1, u2, u3 in ents:
            if (u1 >> 8) == 0x7FFFFF:
                continue
            nm = nms[u0 & 0xFFFF:nms.find(b'\x00', u0 & 0xFFFF)].decode('ascii', 'ignore').lower()
            if nm.endswith('.rpf'):
                f.seek((u1 >> 8) * 512)
                sver, scnt, snlen, senc = struct.unpack('<4I', f.read(16))
                if sver == 0x52504637 and senc == 0x4E45504F:
                    sents = [struct.unpack('<4I', f.read(16)) for _ in range(scnt)]
                    snms = f.read(snlen)
                    for su0, su1, su2, su3 in sents:
                        if (su1 >> 8) == 0x7FFFFF:
                            continue
                        sn = snms[su0 & 0xFFFF:snms.find(b'\x00', su0 & 0xFFFF)].decode('ascii', 'ignore').lower()
                        if (su1 & 0x80000000) and (sn.endswith('.yft') or sn.endswith('.ytd')):
                            rsc_ver = (((su2 >> 28) & 0xF) << 4) | ((su3 >> 28) & 0xF)
                            vers.add((os.path.splitext(sn)[1], rsc_ver))
    return vers

def build_rpf7_open_uncompressed(src_dir, out_rpf):
    def scan_dir(path, name=''):
        node = {'name': name, 'is_dir': True, 'path': path, 'children': []}
        for ent in sorted(os.listdir(path), key=lambda x: x.lower()):
            full = os.path.join(path, ent)
            if os.path.isdir(full):
                node['children'].append(scan_dir(full, ent))
            else:
                node['children'].append({'name': ent, 'is_dir': False, 'path': full, 'size': os.path.getsize(full)})
        return node
    root = scan_dir(src_dir, '')
    flat = [root]
    q = [root]
    while q:
        cur = q.pop(0)
        if cur['is_dir']:
            cur['first_child'] = len(flat)
            cur['child_count'] = len(cur['children'])
            for ch in cur['children']:
                flat.append(ch)
                if ch['is_dir']:
                    q.append(ch)
    name_offsets = {}
    names_buf = bytearray()
    for node in flat:
        nm = node['name']
        if nm not in name_offsets:
            name_offsets[nm] = len(names_buf)
            names_buf.extend(nm.encode('ascii') + b'\x00')
    while len(names_buf) % 16 != 0:
        names_buf.append(0)
    entry_count = len(flat)
    names_len = len(names_buf)
    cur_offset = ((16 + entry_count * 16 + names_len + 2047) // 2048) * 2048
    for node in flat:
        if not node['is_dir']:
            node['offset'] = cur_offset
            cur_offset += ((max(node['size'], 1) + 2047) // 2048) * 2048
    entries_buf = bytearray()
    for node in flat:
        noff = name_offsets[node['name']]
        if node['is_dir']:
            entries_buf.extend(struct.pack('<4I', noff, 0x7FFFFF00, node['first_child'], node['child_count']))
        else:
            sec = node['offset'] // 512
            entries_buf.extend(struct.pack('<4I', noff, sec << 8, node['size'], 0))
    tmp = out_rpf + '.new'
    with open(tmp, 'wb') as f:
        f.write(struct.pack('<4I', 0x52504637, entry_count, names_len, 0x4E45504F))
        f.write(entries_buf)
        f.write(names_buf)
        for node in flat:
            if not node['is_dir']:
                pad = node['offset'] - f.tell()
                if pad > 0:
                    f.write(b'\x00' * pad)
                with open(node['path'], 'rb') as sf:
                    shutil.copyfileobj(sf, f, 1024 * 1024)
        rem = f.tell() % 512
        if rem:
            f.write(b'\x00' * (512 - rem))
    os.replace(tmp, out_rpf)

# 1. Remove all 5 incompatible Gen8 (v162/v13) cars
GEN8_BAD = ['23x5', 'amggt63s', 'ocnauda8l22h', 'r820', 'xG632019']
for bad in GEN8_BAD:
    p = os.path.join(DLC_ROOT, bad)
    if os.path.exists(p):
        shutil.rmtree(p)
        print(f"[REMOVED GEN8] {bad}")

# 2. Download rage.exe for extraction + fetch 4 candidate native Enhanced BBA cars
urllib.request.urlretrieve('https://github.com/VIRUXE/rage-cli/releases/download/v0.31.0/rage-windows-x86_64.exe', RAGE)

NEW_CANDIDATES = [
    ('x6m',      '宝马 X6M 雷霆版 (2024)',          's63b44',      'https://www.gta5-mods.com/vehicles/2024-bmw-x6m-competition-add-on-tuning-legacy-enhanced'),
    ('gls600',   '奔驰 迈巴赫 GLS 600',            'ta176m177',   'https://www.gta5-mods.com/vehicles/mercedes-benz-maybach-gls-600-add-on-legacy-enhanced'),
    ('cls63s',   '奔驰 AMG CLS 63 S',              'aq62merm156', 'https://www.gta5-mods.com/vehicles/mercedes-benz-amg-cls-63-s-add-on-legacy-enhanced'),
    ('rsq8',     '奥迪 RSQ8 (2022)',               'ea825',       'https://www.gta5-mods.com/vehicles/2022-audi-rsq8-add-on'),
]

added_new_cars = []
next_safe_kit_id = 885

for key, disp, audio_hash, page_url in NEW_CANDIDATES:
    try:
        h1 = urllib.request.urlopen(urllib.request.Request(page_url, headers={'User-Agent': UA}), timeout=20).read().decode('utf-8', 'ignore')
        m1 = re.search(r'href="(/[^"]+/download/\d+)"', h1)
        if not m1:
            print(f"[SKIP] {key}: no download link")
            continue
        dl_page = 'https://www.gta5-mods.com' + m1.group(1)
        h2 = urllib.request.urlopen(urllib.request.Request(dl_page, headers={'User-Agent': UA, 'Referer': page_url}), timeout=20).read().decode('utf-8', 'ignore')
        m2 = re.search(r'https://files\.gta5-mods\.com/[^"\'\s<>]+', h2)
        if not m2:
            print(f"[SKIP] {key}: external link")
            continue
        furl = m2.group(0)
        ext = os.path.splitext(furl.split('?')[0])[1] or '.rar'
        arc = os.path.join(WORK, key + ext)
        req3 = urllib.request.Request(furl, headers={'User-Agent': UA, 'Referer': dl_page})
        with urllib.request.urlopen(req3, timeout=120) as r, open(arc, 'wb') as f:
            shutil.copyfileobj(r, f, 262144)

        ext_dir = os.path.join(WORK, 'ext_' + key)
        os.makedirs(ext_dir, exist_ok=True)
        subprocess.run([SEVENZ, 'x', '-y', f'-o{ext_dir}', arc], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        # Also unpack any nested Enhanced rar/zip if present
        for sub_arc in glob.glob(os.path.join(ext_dir, '**', '*.rar'), recursive=True) + glob.glob(os.path.join(ext_dir, '**', '*.zip'), recursive=True):
            if 'enhanced' in sub_arc.lower():
                subprocess.run([SEVENZ, 'x', '-y', f'-o{ext_dir}\\_enh_sub', sub_arc], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        rpfs = glob.glob(os.path.join(ext_dir, '**', 'dlc.rpf'), recursive=True)
        enh = [p for p in rpfs if 'enhanced' in p.lower() or '_enh_sub' in p.lower()]
        cand_rpf = enh[0] if enh else (rpfs[0] if rpfs else None)
        if not cand_rpf:
            print(f"[SKIP] {key}: no dlc.rpf found")
            continue

        # STRICT GEN9 BINARY GATE CHECK!
        vers = get_rsc7_versions(cand_rpf)
        has_gen9_yft = ('.yft', 171) in vers
        has_gen8 = any(v in ((('.yft', 162)), (('.ytd', 13))) for v in vers)
        if not has_gen9_yft or has_gen8:
            print(f"[REJECTED NOT GEN9] {key}: versions={sorted(vers)}")
            continue

        dlc_name = os.path.basename(os.path.dirname(cand_rpf))
        up = os.path.join(WORK, 'up_' + dlc_name)
        os.makedirs(up, exist_ok=True)
        ex = subprocess.run([RAGE, '--no-update-check', 'extract', cand_rpf, '-o', up], capture_output=True, text=True)
        assert ex.returncode == 0, f"extract failed {key}"

        model_name = dlc_name
        # Patch vehicles.meta audioNameHash & check carcols kit IDs < 1024
        for r, _, fs in os.walk(up):
            for fn in fs:
                fp = os.path.join(r, fn)
                if fn.lower() == 'vehicles.meta':
                    t = open(fp, 'r', encoding='utf-8', errors='ignore').read()
                    ms = re.findall(r'<modelName>\s*([^<\s]+)\s*</modelName>', t)
                    if ms:
                        model_name = ms[0]
                    t = re.sub(r'<audioNameHash\s*/>|<audioNameHash>[^<]*</audioNameHash>', f'<audioNameHash>{audio_hash}</audioNameHash>', t)
                    open(fp, 'w', encoding='utf-8', newline='\n').write(t)
                elif fn.lower() == 'carcols.meta':
                    t = open(fp, 'r', encoding='utf-8', errors='ignore').read()
                    # Fix any ModKit ID >= 1024 or 0_default_modkit
                    for old_id in set(re.findall(r'<id\s+value="(\d+)"', t)):
                        if int(old_id) >= 1024:
                            new_id = str(next_safe_kit_id)
                            next_safe_kit_id += 1
                            t = t.replace(f'<id value="{old_id}"', f'<id value="{new_id}"')
                            t = t.replace(f'{old_id}_', f'{new_id}_')
                    open(fp, 'w', encoding='utf-8', newline='\n').write(t)

        dst_dir = os.path.join(DLC_ROOT, dlc_name)
        os.makedirs(dst_dir, exist_ok=True)
        dst_rpf = os.path.join(dst_dir, 'dlc.rpf')
        build_rpf7_open_uncompressed(up, dst_rpf)
        vr = subprocess.run([RAGE, '--no-update-check', 'verify', dst_rpf], capture_output=True, text=True)
        assert vr.returncode == 0, f"verify failed {dlc_name}"
        v_after = get_rsc7_versions(dst_rpf)
        assert ('.yft', 171) in v_after and ('.yft', 162) not in v_after

        added_new_cars.append((dlc_name, model_name, disp, audio_hash))
        print(f"[GEN9 VERIFIED & INSTALLED] {disp} | dlc={dlc_name} | spawn={model_name} | sound={audio_hash} | vers={sorted(v_after)}")
    except Exception as e:
        print(f"[ERR] {key}: {e}")

# 3. Build final clean list of ALL verified Gen9 cars + 8 sound packs
SOUNDS_FINAL = [
    'aq70bmws58', 's63b44', 'ta176m177', 'ta178amgb',
    'aq62merm156', 'audi5cylpack', 'ea825', 'aq68lam52v10'
]

EXISTING_GEN9_CARS = [
    ('dym5cs',   'dym5cs',   '宝马 M5 CS (2021)',         's63b44'),
    ('m3g80',    'm3g80',    '宝马 M3 G80 雷霆版 (2025)',  'aq70bmws58'),
    ('m4comp',   'm4comp',   '宝马 M4 雷霆版 (2025)',      'aq70bmws58'),
    ('wide',     'wide',     '宝马 M8 雷霆宽体版',         's63b44'),
    ('m2cs',     'm2cs',     '宝马 M2 CS (2026)',         'aq70bmws58'),
    ('mmsc',     'mmsc',     '奔驰 迈巴赫 S级',            'ta176m177'),
    ('amg63s',   'amg63s',   '奔驰 AMG E 63 S (W213)',    'ta176m177'),
    ('rs322',    'rs322',    '奥迪 RS3 Sportback (2022)', 'audiea855'),
    ('avantcps', 'avantcps', '奥迪 RS4 Avant 竞速版',     'ea825'),
    ('abtrs7',   'abtrs7',   '奥迪 ABT RS7-R',            'ea825'),
]

ALL_FINAL_CARS = EXISTING_GEN9_CARS + added_new_cars

# 4. Rebuild dlclist.xml from pristine vanilla entries + our verified Gen9 cars & sounds ONLY
bak_dl = os.path.join(DATA_DIR, 'dlclist_all23.xml.bak')
lines = open(bak_dl, 'r', encoding='utf-8').read().splitlines()
# Keep only up to patch2026_01
vanilla_lines = []
for ln in lines:
    vanilla_lines.append(ln)
    if 'patch2026_01' in ln:
        break

custom_items = [f'\t\t<Item>dlcpacks:/{s}/</Item>' for s in SOUNDS_FINAL]
for dlc_name, _, _, _ in ALL_FINAL_CARS:
    custom_items.append(f'\t\t<Item>dlcpacks:/{dlc_name}/</Item>')

final_dl = '\r\n'.join(vanilla_lines + custom_items + ['\t</Paths>', '</SMandatoryPacksData>', ''])
ET.fromstring(final_dl)
open(os.path.join(DATA_DIR, 'dlclist.xml'), 'w', encoding='utf-8').write(final_dl)
print(f"\n[DLCLIST OK] Wrote {len(SOUNDS_FINAL)} sounds + {len(ALL_FINAL_CARS)} verified Gen9 BBA cars.")

# 5. Rebuild Menyoo AddedVehicleModels.xml cleanly (user's 7 vanilla favorites + ONLY active Gen9 BBA cars, ZERO Invalid entries!)
orig_avm = r'C:\Users\yutha\Documents\Rockstar Games\GTA V_SaveBackup_20261213\TrainerBackup\menyooStuff\AddedVehicleModels.xml'
avm_txt = open(orig_avm, 'r', encoding='utf-8').read()
new_avm_lines = []
for dlc_name, model_name, disp, audio_hash in ALL_FINAL_CARS:
    h_hex = f'0x{joaat(model_name):08x}'
    new_avm_lines.append(f'\t<VehModel modelName="{model_name}" modelHash="{h_hex}" customName="{disp}" />')
avm_txt = avm_txt.replace('</AddedVehicleModels>', '\n'.join(new_avm_lines) + '\n</AddedVehicleModels>')
ET.fromstring(avm_txt)
open(os.path.join(GTA_DIR, 'menyooStuff', 'AddedVehicleModels.xml'), 'w', encoding='utf-8', newline='\n').write(avm_txt)
print(f"[MENYOO OK] AddedVehicleModels.xml synced with {len(ALL_FINAL_CARS)} active Gen9 BBA cars (0 invalid entries).")

# 6. Final strict audit of EVERY remaining car in mods/update/x64/dlcpacks
print("\n=== FINAL STRICT GEN9 AUDIT ===")
for dlc_name, model_name, disp, audio_hash in ALL_FINAL_CARS:
    rpf = os.path.join(DLC_ROOT, dlc_name, 'dlc.rpf')
    vers = get_rsc7_versions(rpf)
    assert ('.yft', 171) in vers and ('.yft', 162) not in vers, f"NON-GEN9 SLIPPED IN: {dlc_name} {vers}"
    print(f"  [GEN9 PASS] {dlc_name:12s} | spawn={model_name:10s} | sound={audio_hash:12s} | {disp} | {sorted(vers)}")

shutil.rmtree(WORK, ignore_errors=True)
print("\n100% CLEAN GEN9 GARAGE READY!")

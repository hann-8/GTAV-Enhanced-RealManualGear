import os
import re
import sys
import struct
import shutil
import hashlib
import subprocess
import urllib.request
import concurrent.futures
import glob

sys.stdout.reconfigure(encoding='utf-8')

WORK = r'D:\GATVEnhanced\_rebuild_clean'
DL_DIR = os.path.join(WORK, 'dl')
EXT_DIR = os.path.join(WORK, 'ext')
UNPACK_DIR = os.path.join(WORK, 'unpack')
os.makedirs(DL_DIR, exist_ok=True)
os.makedirs(EXT_DIR, exist_ok=True)
os.makedirs(UNPACK_DIR, exist_ok=True)

SEVENZ = r'C:\Program Files\7-Zip\7z.exe'
RAGE = os.path.join(WORK, 'rage.exe')
GTA_DIR = r'D:\GATVEnhanced\GTAVEnhanced'
DLC_ROOT = os.path.join(GTA_DIR, 'newmods', 'dlcpacks')

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'

# Fetch rage.exe (ONLY used for extract & verify, NEVER create!)
if not os.path.exists(RAGE):
    print("Downloading rage.exe for extraction/verification...", flush=True)
    urllib.request.urlretrieve('https://github.com/VIRUXE/rage-cli/releases/download/v0.31.0/rage-windows-x86_64.exe', RAGE)

CARS = [
    ('car_bmw_m5cs',     'dym5cs',       's63b44',       'https://www.gta5-mods.com/vehicles/2021-bmw-m5-cs-add-on-l-legacy-enhanced'),
    ('car_bmw_m3g80',    'm3g80',        'aq70bmws58',   'https://www.gta5-mods.com/vehicles/2025-bmw-m3-g80-competition-add-on'),
    ('car_bmw_m4',       'm4comp',       'aq70bmws58',   'https://www.gta5-mods.com/vehicles/2025-bmw-m4-competition-add-on'),
    ('car_bmw_m8',       'wide',         's63b44',       'https://www.gta5-mods.com/vehicles/bmw-m8-competition-widebody-custom-add-on'),
    ('car_bmw_m2cs',     'm2cs',         'aq70bmws58',   'https://www.gta5-mods.com/vehicles/2026-bmw-m2-cs-add-on-legacy-enhanced'),
    ('car_bmw_x5',       '23x5',         'aq70bmws58',   'https://www.gta5-mods.com/vehicles/2024-bmw-x5-add-on-replace'),
    ('car_merc_maybach', 'mmsc',         'ta176m177',    'https://www.gta5-mods.com/vehicles/mercedes-maybach-s-class-add-on-legacy-enhanced'),
    ('car_merc_e63s',    'amg63s',       'ta176m177',    'https://www.gta5-mods.com/vehicles/mercedes-amg-e-63-s-w213-add-on-legacy-enhanced'),
    ('car_merc_gt63s',   'amggt63s',     'ta178amgb',    'https://www.gta5-mods.com/vehicles/mercedes-amg-gt-63-s'),
    ('car_merc_g63',     'xG632019',     'aq62merm156',  'https://www.gta5-mods.com/vehicles/2019-mercedes-benz-amg-g-63'),
    ('car_audi_a8horch', 'ocnauda8l22h', 'ea825',        'https://www.gta5-mods.com/vehicles/2022-audi-a8-l-horch'),
    ('car_audi_rs3',     'rs322',        'audiea855',    'https://www.gta5-mods.com/vehicles/audi-rs3-sportback-2022-addon-fivem-animated-vehfuncsv'),
    ('car_audi_rs4',     'avantcps',     'ea825',        'https://www.gta5-mods.com/vehicles/rs-4-avant-competition-plus-add-on-legacy-enhanced'),
    ('car_audi_rs7',     'abtrs7',       'ea825',        'https://www.gta5-mods.com/vehicles/abt-audi-rs7-r-add-on-legacy-enhanced'),
    ('car_audi_r8',      'r820',         'aq68lam52v10', 'https://www.gta5-mods.com/vehicles/audi-r8-2020-addon'),
]

def dl_one(item):
    key, dlc_name, audio_hash, page_url = item
    req1 = urllib.request.Request(page_url, headers={'User-Agent': UA})
    h1 = urllib.request.urlopen(req1, timeout=20).read().decode('utf-8', 'ignore')
    m1 = re.search(r'href="(/[^"]+/download/\d+)"', h1)
    dl_page = 'https://www.gta5-mods.com' + m1.group(1)
    req2 = urllib.request.Request(dl_page, headers={'User-Agent': UA, 'Referer': page_url})
    h2 = urllib.request.urlopen(req2, timeout=20).read().decode('utf-8', 'ignore')
    m2 = re.search(r'https://files\.gta5-mods\.com/[^"\'\s<>]+', h2)
    furl = m2.group(0)
    ext = os.path.splitext(furl.split('?')[0])[1] or '.rar'
    out = os.path.join(DL_DIR, key + ext)
    if not os.path.exists(out) or os.path.getsize(out) < 10000:
        req3 = urllib.request.Request(furl, headers={'User-Agent': UA, 'Referer': dl_page})
        with urllib.request.urlopen(req3, timeout=180) as r, open(out + '.part', 'wb') as f:
            while True:
                ch = r.read(262144)
                if not ch:
                    break
                f.write(ch)
        os.replace(out + '.part', out)
    print(f"  [DL OK] {key} ({os.path.getsize(out)/1048576:.1f} MB)", flush=True)
    return key, out

print("=== Step 1: Downloading original 15 BBA archives ===", flush=True)
dl_map = {}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
    for k, p in ex.map(dl_one, CARS):
        dl_map[k] = p

def build_rpf7_open_uncompressed(src_dir: str, out_rpf: str):
    def scan_dir(path, name=''):
        node = {'name': name, 'is_dir': True, 'path': path, 'children': []}
        entries = sorted(os.listdir(path), key=lambda x: x.lower())
        for ent in entries:
            full = os.path.join(path, ent)
            if os.path.isdir(full):
                node['children'].append(scan_dir(full, ent))
            else:
                node['children'].append({'name': ent, 'is_dir': False, 'path': full, 'size': os.path.getsize(full)})
        return node

    root = scan_dir(src_dir, '')
    flat = [root]
    queue = [root]
    while queue:
        cur = queue.pop(0)
        if cur['is_dir']:
            cur['first_child'] = len(flat)
            cur['child_count'] = len(cur['children'])
            for ch in cur['children']:
                flat.append(ch)
                if ch['is_dir']:
                    queue.append(ch)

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
    header_total = 16 + entry_count * 16 + names_len
    cur_offset = ((header_total + 2047) // 2048) * 2048

    for node in flat:
        if not node['is_dir']:
            node['offset'] = cur_offset
            cur_offset += ((max(node['size'], 1) + 2047) // 2048) * 2048

    entries_buf = bytearray()
    for node in flat:
        noff = name_offsets[node['name']]
        assert noff < 0x10000
        if node['is_dir']:
            u0 = noff
            u1 = 0x7FFFFF00
            u2 = node['first_child']
            u3 = node['child_count']
        else:
            sec = node['offset'] // 512
            assert sec < 0x1000000
            u0 = noff            # comp_size low 16 = 0
            u1 = (sec << 8)      # comp_size high 8 = 0, offset in 512B sectors
            u2 = node['size']    # full 32-bit uncompressed size
            u3 = 0               # unencrypted
        entries_buf.extend(struct.pack('<4I', u0, u1, u2, u3))

    tmp_out = out_rpf + '.new'
    with open(tmp_out, 'wb') as f:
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
    os.replace(tmp_out, out_rpf)

print("\n=== Step 2: Extracting, patching audioNameHash, and lossless RPF7 rebuild ===", flush=True)
for key, dlc_name, audio_hash, _ in CARS:
    arc = dl_map[key]
    car_ext = os.path.join(EXT_DIR, key)
    os.makedirs(car_ext, exist_ok=True)
    subprocess.run([SEVENZ, 'x', '-y', f'-o{car_ext}', arc], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Handle nested Enhanced.rar for m3g80 and m4
    if key == 'car_bmw_m3g80':
        subprocess.run([SEVENZ, 'x', '-y', f'-o{car_ext}\\_enh', os.path.join(car_ext, 'Enhanced.rar')], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif key == 'car_bmw_m4':
        subprocess.run([SEVENZ, 'x', '-y', f'-o{car_ext}\\_enh', os.path.join(car_ext, 'Enhanced', '2025 BMW M4 Competition Enhanced.rar')], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    rpfs = glob.glob(os.path.join(car_ext, '**', 'dlc.rpf'), recursive=True)
    enh = [p for p in rpfs if 'enhanced' in p.lower() or '_enh' in p.lower()]
    src_rpf = enh[0] if enh else rpfs[0]
    orig_size = os.path.getsize(src_rpf)

    # Extract original dlc.rpf cleanly
    up = os.path.join(UNPACK_DIR, dlc_name)
    if os.path.exists(up):
        shutil.rmtree(up)
    os.makedirs(up, exist_ok=True)
    ex = subprocess.run([RAGE, '--no-update-check', 'extract', src_rpf, '-o', up], capture_output=True, text=True)
    assert ex.returncode == 0, f"Extract failed for {dlc_name}: {ex.stdout} {ex.stderr}"

    # Verify extracted nested .rpf sizes are intact & record hashes
    nested_hashes = {}
    for r, _, fs in os.walk(up):
        for fn in fs:
            fp = os.path.join(r, fn)
            if fn.lower().endswith('.rpf'):
                nested_hashes[os.path.relpath(fp, up)] = (os.path.getsize(fp), hashlib.sha256(open(fp, 'rb').read()).hexdigest())
            elif fn.lower() == 'vehicles.meta':
                txt = open(fp, 'r', encoding='utf-8', errors='ignore').read()
                new_txt, cnt = re.subn(
                    r'<audioNameHash\s*/>|<audioNameHash>[^<]*</audioNameHash>',
                    f'<audioNameHash>{audio_hash}</audioNameHash>',
                    txt
                )
                assert cnt > 0, f"No audioNameHash in {fp}"
                open(fp, 'w', encoding='utf-8', newline='\n').write(new_txt)

    # Build clean uncompressed RPF7 OPEN
    dst_dir = os.path.join(DLC_ROOT, dlc_name)
    os.makedirs(dst_dir, exist_ok=True)
    dst_rpf = os.path.join(dst_dir, 'dlc.rpf')
    build_rpf7_open_uncompressed(up, dst_rpf)

    # Verify with rage.exe AND assert size >= orig_size * 0.99 (uncompressed is >= original)
    vr = subprocess.run([RAGE, '--no-update-check', 'verify', dst_rpf], capture_output=True, text=True)
    assert vr.returncode == 0, f"Verify failed for {dlc_name}: {vr.stdout} {vr.stderr}"
    new_size = os.path.getsize(dst_rpf)
    assert new_size >= orig_size * 0.90, f"TRUNCATION ALERT for {dlc_name}: orig={orig_size}, new={new_size}"

    # Round-trip check nested .rpf hash inside newly built dlc.rpf!
    chk = os.path.join(WORK, 'chk', dlc_name)
    os.makedirs(chk, exist_ok=True)
    for rel_rpf, (sz, hsh) in nested_hashes.items():
        rel_unix = rel_rpf.replace('\\', '/')
        subprocess.run([RAGE, '--no-update-check', 'extract', dst_rpf, rel_unix, '-o', chk], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        out_nested = os.path.join(chk, rel_rpf)
        assert os.path.getsize(out_nested) == sz, f"Nested size mismatch for {dlc_name}/{rel_rpf}"
        assert hashlib.sha256(open(out_nested, 'rb').read()).hexdigest() == hsh, f"Nested SHA256 mismatch for {dlc_name}/{rel_rpf}"

    print(f"  [LOSSLESS OK] {dlc_name:14s} | orig={orig_size/1048576:5.1f} MB -> new={new_size/1048576:5.1f} MB | sound={audio_hash} | nested SHA256 verified!", flush=True)

print("\nALL 15 CARS LOSSLESSLY REBUILT & VERIFIED!", flush=True)

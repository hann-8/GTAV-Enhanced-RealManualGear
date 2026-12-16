import os
import re
import sys
import glob
import shutil
import struct
import subprocess
import urllib.request
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding='utf-8')

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
SEVENZ = r'C:\Program Files\7-Zip\7z.exe'
RPF_TOOL = r'C:\Users\yutha\.gemini\config\skills\gtav-enhanced-car-modding\scripts\rpf7_tool.py'
GTA_DIR = r'D:\GATVEnhanced\GTAVEnhanced'
DLC_ROOT = os.path.join(GTA_DIR, 'mods', 'update', 'x64', 'dlcpacks')
DLCLIST = os.path.join(GTA_DIR, 'newmods', 'common', 'data', 'dlclist.xml')

WORK = r'D:\GATVEnhanced\_merc_sound_fix'
if os.path.exists(WORK):
    shutil.rmtree(WORK)
os.makedirs(WORK, exist_ok=True)

def download_gta5mod(page_url, out_prefix):
    h1 = urllib.request.urlopen(urllib.request.Request(page_url, headers={'User-Agent': UA}), timeout=20).read().decode('utf-8', 'ignore')
    m1 = re.search(r'href="(/[^"]+/download/\d+)"', h1)
    assert m1, f'No download link on {page_url}'
    dl_page = 'https://www.gta5-mods.com' + m1.group(1)
    h2 = urllib.request.urlopen(urllib.request.Request(dl_page, headers={'User-Agent': UA, 'Referer': page_url}), timeout=20).read().decode('utf-8', 'ignore')
    m2 = re.search(r'https://files\.gta5-mods\.com/[^"\'\s<>]+', h2)
    assert m2, f'No direct file url on {dl_page}'
    furl = m2.group(0)
    ext = os.path.splitext(furl.split('?')[0])[1] or '.rar'
    out = out_prefix + ext
    with urllib.request.urlopen(urllib.request.Request(furl, headers={'User-Agent': UA, 'Referer': dl_page}), timeout=90) as r, open(out, 'wb') as f:
        shutil.copyfileobj(r, f, 262144)
    return out

def unpack_sound_pack(key, page_url):
    arc = download_gta5mod(page_url, os.path.join(WORK, key))
    ext_dir = os.path.join(WORK, 'ext_' + key)
    os.makedirs(ext_dir, exist_ok=True)
    subprocess.run([SEVENZ, 'x', '-y', f'-o{ext_dir}', arc], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Unpack .oiv if present
    oivs = glob.glob(os.path.join(ext_dir, '**', '*.oiv'), recursive=True)
    for idx, oiv in enumerate(oivs):
        subprocess.run([SEVENZ, 'x', '-y', f'-o{ext_dir}\\_oiv_{idx}', oiv], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    rpfs = glob.glob(os.path.join(ext_dir, '**', 'dlc.rpf'), recursive=True)
    assert rpfs, f'No dlc.rpf found in {key}'
    rpf = rpfs[0]
    dlc_name = os.path.basename(os.path.dirname(rpf))

    # Read audioNameHash from readme or nametable
    audio_hash = dlc_name
    for rd in glob.glob(os.path.join(ext_dir, '**', '*.txt'), recursive=True):
        t = open(rd, 'r', encoding='utf-8', errors='ignore').read()
        m = re.search(r'<audioNameHash>\s*([^<\s]+)\s*</audioNameHash>', t)
        if m:
            audio_hash = m.group(1)
            break

    # Check setup2.xml order value
    import zlib
    order_val = ''
    with open(rpf, 'rb') as f:
        ver, cnt, nlen, enc = struct.unpack('<4I', f.read(16))
        ents = [struct.unpack('<4I', f.read(16)) for _ in range(cnt)]
        nms = f.read(nlen)
        for u0, u1, u2, u3 in ents:
            if (u1 >> 8) == 0x7FFFFF:
                continue
            nm = nms[u0 & 0xFFFF:nms.find(b'\x00', u0 & 0xFFFF)].decode('ascii', 'ignore')
            if nm == 'setup2.xml':
                comp = ((u0 >> 16) & 0xFFFF) | ((u1 & 0xFF) << 16)
                f.seek((u1 >> 8) * 512)
                raw = f.read(comp if comp > 0 else u2)
                if comp > 0:
                    raw = zlib.decompress(raw, -15)
                om = re.search(r'<order\s+value="([^"]+)"', raw.decode('utf-8', 'ignore'))
                if om:
                    order_val = om.group(1)

    dst_dir = os.path.join(DLC_ROOT, dlc_name)
    os.makedirs(dst_dir, exist_ok=True)
    dst_rpf = os.path.join(dst_dir, 'dlc.rpf')
    shutil.copy2(rpf, dst_rpf)
    print(f'[SOUND INSTALLED] {key} -> dlc={dlc_name} | audioNameHash={audio_hash} | order={order_val} | size={os.path.getsize(dst_rpf)//1024} KB')
    return dlc_name, audio_hash

# 1. Install Aquaphobic M177 V8 and Aquaphobic M275 V12
m177_dlc, m177_hash = unpack_sound_pack('aq_m177', 'https://www.gta5-mods.com/vehicles/mercedes-amg-63-m177-v8-engine-sound-oiv-add-on-fivem')
m275_dlc, m275_hash = unpack_sound_pack('aq_m275', 'https://www.gta5-mods.com/vehicles/mercedes-amg-m279-v12-engine-sound-oiv-add-on-fivem-sound')

# 2. Remove problematic ta176m177 & ta178amgb
for old_snd in ('ta176m177', 'ta178amgb'):
    p = os.path.join(DLC_ROOT, old_snd)
    if os.path.exists(p):
        shutil.rmtree(p)
        print(f'[REMOVED OLD SOUND] {old_snd}')

# 3. Update dlclist.xml: replace ta176m177 & ta178amgb with the 2 new Aquaphobic packs
dl_txt = open(DLCLIST, 'r', encoding='utf-8').read()
lines = dl_txt.splitlines()
new_lines = []
for ln in lines:
    if 'dlcpacks:/ta176m177/' in ln or 'dlcpacks:/ta178amgb/' in ln:
        continue
    if f'dlcpacks:/{m177_dlc}/' in ln or f'dlcpacks:/{m275_dlc}/' in ln:
        continue
    new_lines.append(ln)

# Insert right after s63b44
out_lines = []
inserted = False
for ln in new_lines:
    out_lines.append(ln)
    if not inserted and 'dlcpacks:/s63b44/' in ln:
        out_lines.append(f'\t\t<Item>dlcpacks:/{m177_dlc}/</Item>')
        out_lines.append(f'\t\t<Item>dlcpacks:/{m275_dlc}/</Item>')
        inserted = True
if not inserted:
    raise RuntimeError('Could not find insertion point in dlclist.xml')

final_dl = '\r\n'.join(out_lines) + '\r\n'
ET.fromstring(final_dl)
open(DLCLIST, 'w', encoding='utf-8').write(final_dl)
print(f'[DLCLIST UPDATED] Replaced ta176m177/ta178amgb with {m177_dlc} & {m275_dlc}')

# 4. Rebind the 3 Mercedes cars using our verified skill rpf7_tool.py (lossless + SHA256 verified!)
rebinds = [
    ('amg63s',  m177_hash),  # AMG E 63 S -> Aquaphobic M177 4.0T V8
    ('mmsc',    m275_hash),  # Maybach S-Class -> Aquaphobic M275 6.0T V12
    ('mgls600', m275_hash),  # Maybach GLS 600 -> Aquaphobic M275 6.0T V12
]
for car_dlc, new_audio in rebinds:
    car_rpf = os.path.join(DLC_ROOT, car_dlc, 'dlc.rpf')
    # Copy to temp first so install reads from temp and writes cleanly to target
    tmp_src = os.path.join(WORK, f'{car_dlc}_src.rpf')
    shutil.copy2(car_rpf, tmp_src)
    res = subprocess.run([sys.executable, RPF_TOOL, 'install', tmp_src, car_dlc, new_audio], capture_output=True, text=True)
    print(res.stdout.strip())
    if res.returncode != 0:
        print(res.stderr)
        raise SystemExit(res.returncode)

# 5. Also quickly check Porsche / Aston Martin / Maserati / Range Rover Enhanced availability for recommendations
print("\n=== Extra Luxury/GT Enhanced Check ===")
for q in ['Porsche+Enhanced', 'Panamera+Enhanced', 'Cayenne+Enhanced', '911+Enhanced', 'Aston+Martin+Enhanced', 'Maserati+Enhanced', 'Defender+Enhanced', 'Cadillac+Enhanced']:
    try:
        h = urllib.request.urlopen(urllib.request.Request(f'https://www.gta5-mods.com/search/{q}', headers={'User-Agent': UA}), timeout=10).read().decode('utf-8', 'ignore')
        links = re.findall(r'href="(/vehicles/[a-z0-9-]+)"[^>]*title="([^"]+)"', h)
        seen = set()
        found = []
        for p, t in links:
            if p not in seen and '/tags/' not in p and 'enhanced' in t.lower():
                seen.add(p)
                found.append(f'{t} (https://www.gta5-mods.com{p})')
            if len(found) >= 3:
                break
        if found:
            print(f'  [{q}] -> ' + ' ; '.join(found))
    except Exception:
        pass

shutil.rmtree(WORK, ignore_errors=True)
print('\nCLEANUP DONE!')

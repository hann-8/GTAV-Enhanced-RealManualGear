import os
import re
import sys
import glob
import zlib
import shutil
import struct
import subprocess
import urllib.request

sys.stdout.reconfigure(encoding='utf-8')

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
SEVENZ = r'C:\Program Files\7-Zip\7z.exe'
DLC_ROOT = r'D:\GATVEnhanced\GTAVEnhanced\mods\update\x64\dlcpacks'
WORK = r'D:\GATVEnhanced\_batch2_sounds'
if os.path.exists(WORK):
    shutil.rmtree(WORK, ignore_errors=True)
os.makedirs(WORK, exist_ok=True)

SOUNDS = [
    ('snd_lexus_v8',  'https://www.gta5-mods.com/vehicles/lexus-f-500-toyota-2ur-gse-engine-sound-oiv-add-on-fivem'),
    ('snd_coyote',    'https://www.gta5-mods.com/vehicles/ford-f-150-5-0-coyote-v8-engine-sound-oiv-add-on-fivem-sound'),
    ('snd_aston_v12', 'https://www.gta5-mods.com/vehicles/aston-martin-5-9-v12-engine-sound-oiv-add-on-fivem-sound'),
    ('snd_ea888',     'https://www.gta5-mods.com/vehicles/volkswagen-golf-gti-7-ea888-dsg-i4-engine-sound-oiv-add-on-fivem-sound'),
    ('snd_lfa',       'https://www.gta5-mods.com/vehicles/lexus-lfa-v10-1lr-gue-engine-sound-add-on-fivem-sound'),
]

def curl_dl(url, referer, out_path, timeout=90):
    cmd = [
        'curl.exe', '-fSL',
        '--retry', '3', '--retry-delay', '2',
        '--connect-timeout', '15',
        '--speed-limit', '10000', '--speed-time', '20',
        '--max-time', str(timeout),
        '-A', UA, '-e', referer,
        '-o', out_path, url
    ]
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        raise RuntimeError(f'curl rc={r.returncode}: {r.stderr.strip()[-200:]}')

installed = []
for key, page_url in SOUNDS:
    try:
        h1 = urllib.request.urlopen(urllib.request.Request(page_url, headers={'User-Agent': UA}), timeout=20).read().decode('utf-8', 'ignore')
        m1 = re.search(r'href="(/[^"]+/download/\d+)"', h1)
        dl_page = 'https://www.gta5-mods.com' + m1.group(1)
        h2 = urllib.request.urlopen(urllib.request.Request(dl_page, headers={'User-Agent': UA, 'Referer': page_url}), timeout=20).read().decode('utf-8', 'ignore')
        m2 = re.search(r'https://files\.gta5-mods\.com/[^"\'\s<>]+', h2)
        furl = m2.group(0)
        ext = os.path.splitext(furl.split('?')[0])[1] or '.rar'
        arc = os.path.join(WORK, key + ext)
        curl_dl(furl, dl_page, arc, timeout=90)

        ext_dir = os.path.join(WORK, 'ext_' + key)
        os.makedirs(ext_dir, exist_ok=True)
        subprocess.run([SEVENZ, 'x', '-y', f'-o{ext_dir}', arc], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for idx, oiv in enumerate(glob.glob(os.path.join(ext_dir, '**', '*.oiv'), recursive=True)):
            subprocess.run([SEVENZ, 'x', '-y', f'-o{ext_dir}\\_oiv_{idx}', oiv], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for idx, sub in enumerate(glob.glob(os.path.join(ext_dir, '**', '*.rar'), recursive=True) + glob.glob(os.path.join(ext_dir, '**', '*.zip'), recursive=True)):
            subprocess.run([SEVENZ, 'x', '-y', f'-o{ext_dir}\\_sub_{idx}', sub], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        rpfs = glob.glob(os.path.join(ext_dir, '**', 'dlc.rpf'), recursive=True)
        if not rpfs:
            print(f'  [SKIP NO RPF] {key} | files={os.listdir(ext_dir)[:8]}', flush=True)
            continue
        rpf = rpfs[0]
        dlc_name = os.path.basename(os.path.dirname(rpf))
        if dlc_name.lower() in ('content', 'add-on', 'addon', 'singleplayer', 'sp'):
            # check setup2.xml for nameHash
            dlc_name = key

        audio_hash = dlc_name
        for rd in glob.glob(os.path.join(ext_dir, '**', '*.txt'), recursive=True):
            t = open(rd, 'r', encoding='utf-8', errors='ignore').read()
            m = re.search(r'<audioNameHash>\s*([^<\s]+)\s*</audioNameHash>', t)
            if m:
                audio_hash = m.group(1)
                break

        order_val = ''
        setup_name = ''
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
                    txt = raw.decode('utf-8', 'ignore')
                    om = re.search(r'<order\s+value="([^"]+)"', txt)
                    if om:
                        order_val = om.group(1)
                    nm_m = re.search(r'<nameHash>\s*([^<\s]+)\s*</nameHash>', txt)
                    if nm_m:
                        setup_name = nm_m.group(1)

        if setup_name and dlc_name == key:
            dlc_name = setup_name.lower()
        dst_dir = os.path.join(DLC_ROOT, dlc_name)
        os.makedirs(dst_dir, exist_ok=True)
        dst_rpf = os.path.join(dst_dir, 'dlc.rpf')
        shutil.copy2(rpf, dst_rpf)
        installed.append((key, dlc_name, audio_hash, order_val))
        print(f'  [SOUND OK] {key:14s} -> dlc={dlc_name:18s} | hash={audio_hash:18s} | order={order_val} | {os.path.getsize(dst_rpf)//1024} KB', flush=True)
    except Exception as e:
        print(f'  [ERR] {key}: {e}', flush=True)

shutil.rmtree(WORK, ignore_errors=True)
print('\nDONE SOUNDS:', installed, flush=True)

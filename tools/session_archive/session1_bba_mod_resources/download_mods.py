import os
import re
import sys
import urllib.request
import concurrent.futures

sys.stdout.reconfigure(encoding='utf-8')

OUT_DIR = r'D:\GATVEnhanced\ModStaging\downloads'
os.makedirs(OUT_DIR, exist_ok=True)

ITEMS = [
    # Gameconfig
    ('gameconfig', 'https://www.gta5-mods.com/misc/gta-5-gameconfig-300-cars'),
    # Engine Sounds (7 packs)
    ('snd_bmw_s58', 'https://www.gta5-mods.com/vehicles/bmw-m3-m4-s58-i6-engine-sound-oiv-add-on-fivem-sound'),
    ('snd_bmw_s63', 'https://www.gta5-mods.com/vehicles/bmw-m5-m8-s63-v8-engine-sound-oiv-add-on-fivem'),
    ('snd_amg_m177', 'https://www.gta5-mods.com/vehicles/mercedes-amg-m177-m178-amg-gt-engine-sound-pack-oiv-add-on-fivem'),
    ('snd_amg_m156', 'https://www.gta5-mods.com/vehicles/mercedes-benz-amg-63-m156-6-2l-v8-engine-sound-oiv-add-on-fivem-sound'),
    ('snd_audi_i5', 'https://www.gta5-mods.com/vehicles/audi-5-cylinder-engine-sound-pack-oiv-addon-fivem'),
    ('snd_audi_v8', 'https://www.gta5-mods.com/vehicles/volkswagen-audi-rs6-ea825-v8-engine-sound'),
    ('snd_audi_v10', 'https://www.gta5-mods.com/vehicles/lamborghini-huracan-audi-r8-5-2-v10-engine-sound-oiv-add-on-fivem-sound'),
    # BMW (6)
    ('car_bmw_m5cs', 'https://www.gta5-mods.com/vehicles/2021-bmw-m5-cs-add-on-l-legacy-enhanced'),
    ('car_bmw_m3g80', 'https://www.gta5-mods.com/vehicles/2025-bmw-m3-g80-competition-add-on'),
    ('car_bmw_m4', 'https://www.gta5-mods.com/vehicles/2025-bmw-m4-competition-add-on'),
    ('car_bmw_m8', 'https://www.gta5-mods.com/vehicles/bmw-m8-competition-widebody-custom-add-on'),
    ('car_bmw_m2cs', 'https://www.gta5-mods.com/vehicles/2026-bmw-m2-cs-add-on-legacy-enhanced'),
    ('car_bmw_x5', 'https://www.gta5-mods.com/vehicles/2024-bmw-x5-add-on-replace'),
    # Mercedes (4)
    ('car_merc_maybach', 'https://www.gta5-mods.com/vehicles/mercedes-maybach-s-class-add-on-legacy-enhanced'),
    ('car_merc_e63s', 'https://www.gta5-mods.com/vehicles/mercedes-amg-e-63-s-w213-add-on-legacy-enhanced'),
    ('car_merc_gt63s', 'https://www.gta5-mods.com/vehicles/mercedes-amg-gt-63-s'),
    ('car_merc_g63', 'https://www.gta5-mods.com/vehicles/2019-mercedes-benz-amg-g-63'),
    # Audi (5)
    ('car_audi_a8horch', 'https://www.gta5-mods.com/vehicles/2022-audi-a8-l-horch'),
    ('car_audi_rs3', 'https://www.gta5-mods.com/vehicles/audi-rs3-sportback-2022-addon-fivem-animated-vehfuncsv'),
    ('car_audi_rs4', 'https://www.gta5-mods.com/vehicles/rs-4-avant-competition-plus-add-on-legacy-enhanced'),
    ('car_audi_rs7', 'https://www.gta5-mods.com/vehicles/abt-audi-rs7-r-add-on-legacy-enhanced'),
    ('car_audi_r8', 'https://www.gta5-mods.com/vehicles/audi-r8-2020-addon'),
]

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'

def download_one(item):
    key, page_url = item
    try:
        req1 = urllib.request.Request(page_url, headers={'User-Agent': UA})
        html1 = urllib.request.urlopen(req1, timeout=20).read().decode('utf-8', 'ignore')
        m_dl = re.search(r'href="(/[^"]+/download/\d+)"', html1)
        if not m_dl:
            return f'SKIP [{key}]: no download button found'
        dl_page_url = 'https://www.gta5-mods.com' + m_dl.group(1)

        req2 = urllib.request.Request(dl_page_url, headers={'User-Agent': UA, 'Referer': page_url})
        html2 = urllib.request.urlopen(req2, timeout=20).read().decode('utf-8', 'ignore')
        if re.search(r'cf-turnstile|recaptcha|hcaptcha', html2, re.I):
            return f'CAPTCHA [{key}]: blocked'
        m_file = re.search(r'https://files\.gta5-mods\.com/[^"\'\s<>]+', html2)
        if not m_file:
            return f'EXTERNAL [{key}]: no direct files.gta5-mods.com link (maybe external host)'
        file_url = m_file.group(0)
        ext = os.path.splitext(file_url.split('?')[0])[1] or '.zip'
        out_path = os.path.join(OUT_DIR, f'{key}{ext}')
        if os.path.exists(out_path) and os.path.getsize(out_path) > 10000:
            return f'CACHED [{key}]: {os.path.basename(out_path)} ({os.path.getsize(out_path)//1024} KB)'

        req3 = urllib.request.Request(file_url, headers={'User-Agent': UA, 'Referer': dl_page_url})
        with urllib.request.urlopen(req3, timeout=180) as r, open(out_path + '.part', 'wb') as f:
            total = 0
            while True:
                chunk = r.read(262144)
                if not chunk:
                    break
                f.write(chunk)
                total += len(chunk)
        os.replace(out_path + '.part', out_path)
        return f'OK [{key}]: {os.path.basename(out_path)} ({total/1048576:.1f} MB)'
    except Exception as e:
        return f'ERR [{key}]: {e}'

with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
    for res in ex.map(download_one, ITEMS):
        print(res, flush=True)

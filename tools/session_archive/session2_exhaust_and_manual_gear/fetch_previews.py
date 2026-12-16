import os
import re
import sys
import urllib.request
import concurrent.futures

sys.stdout.reconfigure(encoding='utf-8')

OUT_DIR = r'C:\Users\yutha\.gemini\antigravity\brain\4c3686b0-a00c-4bb8-8c04-912e0217dbc6\car_previews'
os.makedirs(OUT_DIR, exist_ok=True)
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'

CARS = [
    (1,  '01_cullinan',   'https://www.gta5-mods.com/vehicles/2026-rolls-royce-cullinan-add-on-legacy-enhanced'),
    (2,  '02_bentley_gt', 'https://www.gta5-mods.com/vehicles/bentley-continental-gt-speed-bentley-continental-gt-convertible-add-on-legacy-enhanced'),
    (3,  '03_alpina_xb7', 'https://www.gta5-mods.com/vehicles/bmw-alpina-xb7-add-on-legacy-enhanced'),
    (4,  '04_lc300',      'https://www.gta5-mods.com/vehicles/toyota-land-cruiser-300-vx-r-add-on-legacy-enhanced'),
    (5,  '05_m5_g90',     'https://www.gta5-mods.com/vehicles/bmw-m5-g90-add-on-legacy-enhanced'),
    (6,  '06_m3_touring', 'https://www.gta5-mods.com/vehicles/2026-bmw-m3-cs-touring-add-on-legacy-enhanced'),
    (7,  '07_bmw_330i',   'https://www.gta5-mods.com/vehicles/2021-bmw-330i-m-sport-g20-add-on-enahnced-legacy-animated-badged-debadged-tuning'),
    (8,  '08_x3_m40i',    'https://www.gta5-mods.com/vehicles/bmw-x3-m40i-add-on-legacy-enhanced'),
    (9,  '09_cle53',      'https://www.gta5-mods.com/vehicles/2027-mercedes-amg-cle-53-add-on-legacy-enhanced'),
    (10, '10_sl63',       'https://www.gta5-mods.com/vehicles/mercedes-benz-sl63-mansory-add-on-legacy-enhanced-automated-roof'),
    (11, '11_ct5v',       'https://www.gta5-mods.com/vehicles/cadillac-ct5-v-blackwing-add-on'),
    (12, '12_lc500',      'https://www.gta5-mods.com/vehicles/lexus-lc-500-wald-sports-line-add-on-legacy-enhanced'),
    (13, '13_dbs_zagato', 'https://www.gta5-mods.com/vehicles/aston-martin-dbs-gt-zagato-add-on-legacy-enhanced'),
    (14, '14_durango',    'https://www.gta5-mods.com/vehicles/2018-dodge-durango-srt-add-on-template-tuning-lods-extras-animated-engine'),
    (15, '15_mustang_dh', 'https://www.gta5-mods.com/vehicles/ford-mustang-dark-horse-add-on-legacy-enhanced'),
    (16, '16_polo_gti',   'https://www.gta5-mods.com/vehicles/2014-volkswagen-polo-gti-mk5-add-on-enhanced-legacy-badged-debadged'),
]

def fetch_img(item):
    num, slug, url = item
    try:
        html = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=15).read().decode('utf-8', 'ignore')
        # Prefer og:image or first img.gta5-mods.com/q75/images/...
        m = re.search(r'<meta\s+property="og:image"\s+content="([^"]+)"', html)
        if not m:
            m = re.search(r'https://img\.gta5-mods\.com/[^"\'\s<>]+\.(?:jpg|jpeg|png|webp)', html)
        if not m:
            return f'MISS [{num}] {slug}'
        img_url = m.group(1) if m.lastindex else m.group(0)
        ext = os.path.splitext(img_url.split('?')[0])[1].lower()
        if ext not in ('.jpg', '.jpeg', '.png', '.webp'):
            ext = '.jpg'
        out = os.path.join(OUT_DIR, slug + ext)
        data = urllib.request.urlopen(urllib.request.Request(img_url, headers={'User-Agent': UA, 'Referer': url}), timeout=20).read()
        open(out, 'wb').write(data)
        return f'OK [{num}] {os.path.basename(out)} ({len(data)//1024} KB)'
    except Exception as e:
        return f'ERR [{num}] {slug}: {e}'

with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
    for r in ex.map(fetch_img, CARS):
        print(r, flush=True)

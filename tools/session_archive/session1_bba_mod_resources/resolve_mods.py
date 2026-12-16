import urllib.request
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

queries = [
    ('gameconfig', 'https://www.gta5-mods.com/misc/gta-5-gameconfig-300-cars'),
    ('bmw_m5', 'https://www.gta5-mods.com/search/BMW+M5+Enhanced'),
    ('bmw_m3', 'https://www.gta5-mods.com/search/BMW+M3+Enhanced'),
    ('bmw_m4', 'https://www.gta5-mods.com/search/BMW+M4+Enhanced'),
    ('bmw_m8', 'https://www.gta5-mods.com/search/BMW+M8+Enhanced'),
    ('bmw_m2', 'https://www.gta5-mods.com/search/BMW+M2+Enhanced'),
    ('bmw_x5', 'https://www.gta5-mods.com/search/2024+BMW+X5+Add-On'),
    ('merc_maybach', 'https://www.gta5-mods.com/vehicles/mercedes-maybach-s-class-add-on-legacy-enhanced'),
    ('merc_e63', 'https://www.gta5-mods.com/search/Mercedes-AMG+E+63+Enhanced'),
    ('merc_gt63', 'https://www.gta5-mods.com/search/Mercedes-AMG+GT63+Enhanced'),
    ('merc_g63', 'https://www.gta5-mods.com/search/Mercedes-AMG+G63+Enhanced'),
    ('audi_a8_horch', 'https://www.gta5-mods.com/vehicles/2022-audi-a8-l-horch'),
    ('audi_rs3', 'https://www.gta5-mods.com/search/Audi+RS3+Enhanced'),
    ('audi_rs4', 'https://www.gta5-mods.com/search/RS+4+Avant+Enhanced'),
    ('audi_rs6', 'https://www.gta5-mods.com/search/Audi+RS6+Enhanced'),
    ('audi_rs7', 'https://www.gta5-mods.com/search/Audi+RS7+Enhanced'),
    ('audi_r8', 'https://www.gta5-mods.com/search/Audi+R8+Enhanced'),
    ('snd_s58', 'https://www.gta5-mods.com/search/S58+Engine+Sound'),
    ('snd_s63', 'https://www.gta5-mods.com/search/S63+Engine+Sound'),
    ('snd_m177', 'https://www.gta5-mods.com/search/M177+Engine+Sound'),
    ('snd_m156', 'https://www.gta5-mods.com/search/M156+Engine+Sound'),
    ('snd_audi5', 'https://www.gta5-mods.com/search/Audi+5+Cylinder+Engine+Sound'),
    ('snd_v10', 'https://www.gta5-mods.com/search/Audi+R8+V10+Engine+Sound'),
    ('snd_v8_audi', 'https://www.gta5-mods.com/search/Audi+RS6+Engine+Sound'),
]

hdr = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}

for key, url in queries:
    try:
        req = urllib.request.Request(url, headers=hdr)
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode('utf-8', 'ignore')
        if '/search/' in url:
            links = re.findall(r'href="(/(?:vehicles|misc)/[a-z0-9-]+)"[^>]*title="([^"]+)"', html)
            if not links:
                links = [(m, '') for m in dict.fromkeys(re.findall(r'href="(/(?:vehicles|misc)/[a-z0-9-]+)"', html))]
            print(f'[{key}]')
            seen = set()
            for p, t in links:
                if p not in seen and '/tags/' not in p and '/most-downloaded' not in p:
                    seen.add(p)
                    print(f'  https://www.gta5-mods.com{p} | {t}')
                if len(seen) >= 4:
                    break
        else:
            m = re.search(r'<title>\s*(.*?)\s*</title>', html, re.S)
            dl = re.findall(r'href="(/[^"]+/download/\d+)"', html)
            title = m.group(1).strip() if m else ''
            print(f'[{key}] {title} | dl={dl[0] if dl else "NONE"}')
    except Exception as e:
        print(f'[{key}] ERR: {e}')

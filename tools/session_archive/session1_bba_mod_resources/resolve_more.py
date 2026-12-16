import urllib.request
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

qs = [
    ('merc_gt63', 'https://www.gta5-mods.com/search/GT63+Enhanced'),
    ('merc_gt63_b', 'https://www.gta5-mods.com/search/Mercedes+AMG+GT+63+Add-On'),
    ('merc_g63', 'https://www.gta5-mods.com/search/G63+Enhanced'),
    ('merc_g63_b', 'https://www.gta5-mods.com/search/Mercedes+G63+Add-On'),
    ('audi_rs6', 'https://www.gta5-mods.com/search/RS6+Enhanced'),
    ('audi_rs6_b', 'https://www.gta5-mods.com/search/Audi+RS6+C8+Add-On'),
    ('audi_r8', 'https://www.gta5-mods.com/search/R8+Enhanced'),
    ('audi_r8_b', 'https://www.gta5-mods.com/search/Audi+R8+2020+Add-On'),
    ('bmw_x5_enh', 'https://www.gta5-mods.com/search/BMW+X5+Enhanced'),
    ('audi_a8_enh', 'https://www.gta5-mods.com/search/Audi+A8+Enhanced'),
]

hdr = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
for k, u in qs:
    try:
        h = urllib.request.urlopen(urllib.request.Request(u, headers=hdr), timeout=12).read().decode('utf-8', 'ignore')
        links = re.findall(r'href="(/vehicles/[a-z0-9-]+)"[^>]*title="([^"]+)"', h)
        print(f'[{k}]')
        seen = set()
        for p, t in links:
            if p not in seen and '/tags/' not in p and '/most-downloaded' not in p:
                seen.add(p)
                print(f'  https://www.gta5-mods.com{p} | {t}')
            if len(seen) >= 3:
                break
    except Exception as e:
        print(f'[{k}] ERR: {e}')

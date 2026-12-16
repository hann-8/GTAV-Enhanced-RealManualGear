import urllib.request
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'

pages = [
    ('bmw_p1',  'https://www.gta5-mods.com/vehicles/tags/bmw+enhanced/most-downloaded'),
    ('bmw_p2',  'https://www.gta5-mods.com/vehicles/tags/bmw+enhanced/most-downloaded/2'),
    ('merc_p1', 'https://www.gta5-mods.com/vehicles/tags/mercedes-benz+enhanced/most-downloaded'),
    ('merc_p2', 'https://www.gta5-mods.com/vehicles/tags/mercedes-benz+enhanced/most-downloaded/2'),
    ('audi_p1', 'https://www.gta5-mods.com/vehicles/tags/audi+enhanced/most-downloaded'),
    ('audi_p2', 'https://www.gta5-mods.com/vehicles/tags/audi+enhanced/most-downloaded/2'),
    ('hammer1', 'https://www.gta5-mods.com/users/Hammer76/files'),
]

for key, u in pages:
    try:
        h = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=12).read().decode('utf-8', 'ignore')
        links = re.findall(r'href="(/vehicles/[a-z0-9-]+)"[^>]*title="([^"]+)"', h)
        seen = set()
        print(f'=== {key} ===')
        for p, t in links:
            if p not in seen and '/tags/' not in p and '/most-downloaded' not in p:
                seen.add(p)
                print(f'  https://www.gta5-mods.com{p} | {t}')
    except Exception as e:
        print(f'=== {key} ERR: {e} ===')

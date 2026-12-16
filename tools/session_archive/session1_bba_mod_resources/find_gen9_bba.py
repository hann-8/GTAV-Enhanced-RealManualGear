import urllib.request
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'

# Search specifically with the 'enhanced' tag on gta5-mods.com!
urls = [
    ('x5_enh',    'https://www.gta5-mods.com/vehicles/tags/enhanced/most-downloaded?search=X5'),
    ('x5_s',      'https://www.gta5-mods.com/search/X5+Enhanced'),
    ('x5m_s',     'https://www.gta5-mods.com/search/X5M+Enhanced'),
    ('a8_s',      'https://www.gta5-mods.com/search/A8+Enhanced'),
    ('s8_s',      'https://www.gta5-mods.com/search/S8+Enhanced'),
    ('g63_s',     'https://www.gta5-mods.com/search/G63+Enhanced'),
    ('gclass_s',  'https://www.gta5-mods.com/search/Brabus+Enhanced'),
    ('amggt_s',   'https://www.gta5-mods.com/search/AMG+GT+Enhanced'),
    ('r8_s',      'https://www.gta5-mods.com/search/Audi+R8+Enhanced'),
    ('rs6_s',     'https://www.gta5-mods.com/search/Audi+RS6+Enhanced'),
    ('merc_enh',  'https://www.gta5-mods.com/vehicles/tags/mercedes-benz+enhanced/most-downloaded'),
    ('bmw_enh',   'https://www.gta5-mods.com/vehicles/tags/bmw+enhanced/most-downloaded'),
    ('audi_enh',  'https://www.gta5-mods.com/vehicles/tags/audi+enhanced/most-downloaded'),
]

for key, u in urls:
    try:
        h = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=12).read().decode('utf-8', 'ignore')
        links = re.findall(r'href="(/vehicles/[a-z0-9-]+)"[^>]*title="([^"]+)"', h)
        seen = set()
        out = []
        for p, t in links:
            if p not in seen and '/tags/' not in p and '/most-downloaded' not in p:
                seen.add(p)
                out.append((p, t))
            if len(out) >= 12:
                break
        if out:
            print(f'=== {key} ({len(out)}) ===')
            for p, t in out:
                if key.endswith('_enh'):
                    if any(k in t.lower() for k in ['x5', 'x6', 'x7', 'a8', 's8', 'horch', 'g63', 'g 63', 'g-class', 'brabus', 'gt63', 'gt 63', 'amg gt', 'r8', 'rs6', 'rs 6', 'maybach']):
                        print(f'  https://www.gta5-mods.com{p} | {t}')
                else:
                    print(f'  https://www.gta5-mods.com{p} | {t}')
    except Exception as e:
        print(f'=== {key} ERR: {e} ===')

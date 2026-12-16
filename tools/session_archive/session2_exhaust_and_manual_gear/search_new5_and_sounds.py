import urllib.request
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'

def search_page(url, limit=8):
    try:
        h = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=12).read().decode('utf-8', 'ignore')
        links = re.findall(r'href="(/vehicles/[a-z0-9-]+)"[^>]*title="([^"]+)"', h)
        seen, out = set(), []
        for p, t in links:
            if p not in seen and '/tags/' not in p and '/most-downloaded' not in p:
                seen.add(p)
                out.append((f'https://www.gta5-mods.com{p}', t))
            if len(out) >= limit:
                break
        return out
    except Exception as e:
        return [('ERR', str(e))]

print("=== A. New 5 Requested Cars (Enhanced check) ===")
car_queries = [
    ('LFA',      'https://www.gta5-mods.com/search/LFA+Enhanced'),
    ('LFA_tag',  'https://www.gta5-mods.com/vehicles/tags/lexus+enhanced/most-downloaded'),
    ('GTR',      'https://www.gta5-mods.com/search/GT-R+Enhanced'),
    ('GTR2',     'https://www.gta5-mods.com/search/GTR+Enhanced'),
    ('GTR_tag',  'https://www.gta5-mods.com/vehicles/tags/nissan+enhanced/most-downloaded'),
    ('Escalade', 'https://www.gta5-mods.com/search/Escalade+Enhanced'),
    ('Cad_tag',  'https://www.gta5-mods.com/vehicles/tags/cadillac+enhanced/most-downloaded'),
    ('Hellcat',  'https://www.gta5-mods.com/search/Hellcat+Enhanced'),
    ('R8',       'https://www.gta5-mods.com/search/Audi+R8+Enhanced'),
    ('R8_2',     'https://www.gta5-mods.com/search/R8+Legacy+Enhanced'),
]
for k, u in car_queries:
    res = search_page(u, 6)
    if res:
        print(f'[{k}]')
        for url, title in res:
            print(f'  {url} | {title}')

print("\n=== B. Aquaphobic Engine Sound Packs ===")
sound_queries = [
    ('snd_lfa',      'https://www.gta5-mods.com/search/LFA+Engine+Sound'),
    ('snd_gtr',      'https://www.gta5-mods.com/search/VR38DETT+Engine+Sound'),
    ('snd_hellcat',  'https://www.gta5-mods.com/search/Hellcat+Engine+Sound'),
    ('snd_ls_v8',    'https://www.gta5-mods.com/search/LT4+Engine+Sound'),
    ('snd_lexus_v8', 'https://www.gta5-mods.com/search/2UR-GSE+Engine+Sound'),
    ('snd_coyote',   'https://www.gta5-mods.com/search/Coyote+V8+Engine+Sound'),
    ('snd_aston_v12','https://www.gta5-mods.com/search/Aston+Martin+V12+Engine+Sound'),
    ('snd_ea888',    'https://www.gta5-mods.com/search/EA888+Engine+Sound'),
]
for k, u in sound_queries:
    res = search_page(u, 4)
    print(f'[{k}]')
    for url, title in res:
        if 'sound' in title.lower():
            print(f'  {url} | {title}')

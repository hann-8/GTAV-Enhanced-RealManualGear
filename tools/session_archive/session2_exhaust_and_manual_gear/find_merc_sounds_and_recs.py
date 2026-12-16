import urllib.request
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'

def search_page(url, limit=25):
    h = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=15).read().decode('utf-8', 'ignore')
    links = re.findall(r'href="(/vehicles/[a-z0-9-]+)"[^>]*title="([^"]+)"', h)
    seen, out = set(), []
    for p, t in links:
        if p not in seen and '/tags/' not in p and '/most-downloaded' not in p:
            seen.add(p)
            out.append((f'https://www.gta5-mods.com{p}', t))
        if len(out) >= limit:
            break
    return out

print("=== 1. Aquaphobic Mercedes Sound Packs ===")
for q in [
    'https://www.gta5-mods.com/search/Aquaphobic+Mercedes',
    'https://www.gta5-mods.com/search/M177+Aquaphobic',
    'https://www.gta5-mods.com/search/M275+Engine+Sound',
    'https://www.gta5-mods.com/search/Mercedes+AMG+63+M177+Engine+Sound',
]:
    print(f'-- {q}')
    for u, t in search_page(q, 5):
        if 'sound' in t.lower():
            print(f'  {u} | {t}')

print("\n=== 2. Tasteful Enhanced Cars (Luxury / Executive / SUV / GT / Performance Sedan) ===")
brand_pages = [
    ('Enhanced Top P1', 'https://www.gta5-mods.com/vehicles/tags/enhanced/most-downloaded'),
    ('Enhanced Top P2', 'https://www.gta5-mods.com/vehicles/tags/enhanced/most-downloaded/2'),
    ('Enhanced Top P3', 'https://www.gta5-mods.com/vehicles/tags/enhanced/most-downloaded/3'),
    ('Porsche Enhanced', 'https://www.gta5-mods.com/vehicles/tags/porsche+enhanced/most-downloaded'),
    ('Rolls-Royce/Bentley/RangeRover', 'https://www.gta5-mods.com/search/Rolls+Royce+Enhanced'),
    ('Bentley Enhanced', 'https://www.gta5-mods.com/search/Bentley+Enhanced'),
    ('Range Rover Enhanced', 'https://www.gta5-mods.com/search/Range+Rover+Enhanced'),
    ('Lexus Enhanced', 'https://www.gta5-mods.com/search/Lexus+Enhanced'),
    ('Volkswagen Enhanced', 'https://www.gta5-mods.com/search/Volkswagen+Enhanced'),
]
for label, url in brand_pages:
    try:
        items = search_page(url, 15)
        if items:
            print(f'-- {label} ({len(items)}) --')
            for u, t in items:
                print(f'  {u} | {t}')
    except Exception as e:
        print(f'-- {label} ERR: {e}')

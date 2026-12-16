import urllib.request
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'

pages = [
    ('RageOpenV', 'https://www.gta5-mods.com/tools/rageopenv'),
    ('OpenRPF', 'https://www.gta5-mods.com/tools/openrpf-openiv-asi-for-gta-v-enhanced'),
    ('HeapAdjusterEnhanced', 'https://www.gta5-mods.com/tools/heapadjuster-enhanced'),
    ('PackfileLimitAdjusterEnhanced', 'https://www.gta5-mods.com/scripts/packfile-limit-adjuster-enhanced'),
]

for name, url in pages:
    try:
        h = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=15).read().decode('utf-8', 'ignore')
        cmts = re.findall(r'<div class="comment-text"[^>]*>(.*?)</div>', h, re.S)
        print(f'=== {name} ({len(cmts)} comments) ===')
        for c in cmts[:5]:
            t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', c)).strip()
            print('  *', t[:240])
    except Exception as e:
        print(f'=== {name} ERR: {e} ===')

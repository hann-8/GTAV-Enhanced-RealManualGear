import re, sys, urllib.request
sys.stdout.reconfigure(encoding='utf-8')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'

URLS = [
    'https://www.gta5-mods.com/scripts/manual-transmission-continued',
    'https://www.gta5-mods.com/scripts/manual-transmission-net',
    'https://www.gta5-mods.com/scripts/manual-transmission-v',
    'https://www.gta5-mods.com/scripts/manual-transmission-for-controller',
]

for u in URLS:
    print('========================================')
    print('URL:', u)
    try:
        h = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=15).read().decode('utf-8', 'ignore')
        title = re.search(r'<title>([^<]+)</title>', h)
        ver = re.search(r'class="version">([^<]+)<', h)
        upd = re.search(r'Last Updated[^<]*</[^>]+>\s*<[^>]+>([^<]+)', h, re.I)
        dl = re.search(r'href="(/[^"]+/download/\d+)"', h)
        tags = re.findall(r'/scripts/tags/([a-z0-9-]+)', h)
        # Extract description text between file-description or similar
        m_desc = re.search(r'id="file-description"[^>]*>(.*?)</div>\s*</div>', h, re.S)
        if not m_desc:
            m_desc = re.search(r'class="[^"]*description[^"]*"[^>]*>(.*?)</div', h, re.S)
        dtxt = re.sub(r'<[^>]+>', ' ', m_desc.group(1)) if m_desc else ''
        dtxt = re.sub(r'\s+', ' ', dtxt).strip()[:700]
        print('Title:', title.group(1).strip() if title else '')
        print('Ver:', ver.group(1).strip() if ver else '', '| DL:', dl.group(1) if dl else '', '| Tags:', sorted(set(tags)))
        print('Mentions Enhanced:', 'enhanced' in h.lower(), '| Mentions 1158:', '1158' in h, '| Mentions controller/gamepad:', ('controller' in h.lower() or 'gamepad' in h.lower()))
        print('Desc:', dtxt)
    except Exception as e:
        print('ERR:', e)

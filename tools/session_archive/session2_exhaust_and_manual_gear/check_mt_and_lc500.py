import os, re, sys, struct, urllib.request
sys.stdout.reconfigure(encoding='utf-8')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'

# 1. Check waldlc vehicles.rpf contents
p = r'D:\GATVEnhanced\GTAVEnhanced\mods\update\x64\dlcpacks\waldlc\dlc.rpf'
with open(p, 'rb') as f:
    ver, cnt, nlen, enc = struct.unpack('<4I', f.read(16))
    ents = [struct.unpack('<4I', f.read(16)) for _ in range(cnt)]
    nms = f.read(nlen)
    for u0, u1, u2, u3 in ents:
        if (u1 >> 8) == 0x7FFFFF: continue
        nm = nms[u0 & 0xFFFF:nms.find(b'\x00', u0 & 0xFFFF)].decode('ascii', 'ignore')
        if nm.endswith('.rpf'):
            f.seek((u1 >> 8) * 512)
            sv, sc, snl, se = struct.unpack('<4I', f.read(16))
            sents = [struct.unpack('<4I', f.read(16)) for _ in range(sc)]
            snms = f.read(snl)
            sub_names = [snms[su0 & 0xFFFF:snms.find(b'\x00', su0 & 0xFFFF)].decode('ascii', 'ignore') for su0, su1, su2, su3 in sents if (su1 >> 8) != 0x7FFFFF]
            print(f'waldlc/{nm}:', sub_names)

# 2. Check ScriptHookVDotNetEnhanced latest release via HTML
print('\n=== ScriptHookVDotNetEnhanced Releases ===')
req = urllib.request.Request('https://github.com/Chiheb-Bacha/ScriptHookVDotNetEnhanced/releases/latest', headers={'User-Agent': UA})
with urllib.request.urlopen(req, timeout=15) as r:
    final_url = r.geturl()
    html = r.read().decode('utf-8', 'ignore')
    print('Latest URL:', final_url)
    tag = final_url.rstrip('/').split('/')[-1]
    exp_url = f'https://github.com/Chiheb-Bacha/ScriptHookVDotNetEnhanced/releases/expanded_assets/{tag}'
    html2 = urllib.request.urlopen(urllib.request.Request(exp_url, headers={'User-Agent': UA}), timeout=15).read().decode('utf-8', 'ignore')
    zips = re.findall(r'href="([^"]+\.(?:zip|rar|7z))"', html2)
    print('Assets:', zips)

# 3. Search gta5-mods.com for manual transmission scripts
print('\n=== gta5-mods.com manual transmission scripts ===')
for url in [
    'https://www.gta5-mods.com/scripts/manual-transmission-net',
    'https://www.gta5-mods.com/search/manual+transmission',
]:
    try:
        h = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=15).read().decode('utf-8', 'ignore')
        if '/search/' in url:
            hits = re.findall(r'href="(/scripts/[a-z0-9-]+)"[^>]*title="([^"]+)"', h)
            seen = set()
            for hp, ht in hits:
                if hp not in seen:
                    seen.add(hp)
                    print(f'  https://www.gta5-mods.com{hp} | {ht}')
        else:
            title = re.search(r'<title>([^<]+)</title>', h)
            ver = re.search(r'class="version">([^<]+)<', h)
            dl = re.search(r'href="(/[^"]+/download/\d+)"', h)
            desc = re.search(r'<div id="description"[^>]*>(.*?)</div>', h, re.S)
            txt = re.sub(r'<[^>]+>', ' ', desc.group(1)) if desc else ''
            txt = re.sub(r'\s+', ' ', txt)[:600]
            print('Page:', title.group(1).strip() if title else '', '| ver:', ver.group(1).strip() if ver else '', '| dl:', dl.group(1) if dl else '')
            print('Desc:', txt)
    except Exception as e:
        print('Err', url, e)

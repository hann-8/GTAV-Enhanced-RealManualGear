import urllib.request
import re
import os
import subprocess

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
page_url = 'https://www.gta5-mods.com/tools/openrpf-openiv-asi-for-gta-v-enhanced'
h1 = urllib.request.urlopen(urllib.request.Request(page_url, headers={'User-Agent': UA}), timeout=15).read().decode('utf-8', 'ignore')
m1 = re.search(r'href="(/[^"]+/download/\d+)"', h1)
dl_page = 'https://www.gta5-mods.com' + m1.group(1)
h2 = urllib.request.urlopen(urllib.request.Request(dl_page, headers={'User-Agent': UA, 'Referer': page_url}), timeout=15).read().decode('utf-8', 'ignore')
m2 = re.search(r'https://files\.gta5-mods\.com/[^"\'\s<>]+', h2)
furl = m2.group(0)
ext = os.path.splitext(furl.split('?')[0])[1] or '.zip'
tmp = r'D:\GATVEnhanced\_openrpf'
os.makedirs(tmp, exist_ok=True)
arc = os.path.join(tmp, 'openrpf' + ext)
data = urllib.request.urlopen(urllib.request.Request(furl, headers={'User-Agent': UA, 'Referer': dl_page}), timeout=30).read()
open(arc, 'wb').write(data)
print('Downloaded:', arc, len(data), 'from', furl)

out = os.path.join(tmp, 'ext')
subprocess.run([r'C:\Program Files\7-Zip\7z.exe', 'x', '-y', f'-o{out}', arc], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for r, _, fs in os.walk(out):
    for fn in fs:
        fp = os.path.join(r, fn)
        print('  FILE:', os.path.relpath(fp, out), os.path.getsize(fp))
        if fn.lower().endswith(('.txt', '.md', '.ini')):
            print('--- CONTENT ---')
            print(open(fp, 'r', encoding='utf-8', errors='ignore').read()[:1500])
            print('--- END ---')

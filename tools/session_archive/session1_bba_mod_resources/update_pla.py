import urllib.request
import re
import os
import subprocess
import shutil
import glob

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
page_url = 'https://www.gta5-mods.com/scripts/packfile-limit-adjuster-enhanced'
h1 = urllib.request.urlopen(urllib.request.Request(page_url, headers={'User-Agent': UA}), timeout=15).read().decode('utf-8', 'ignore')
m1 = re.search(r'href="(/[^"]+/download/\d+)"', h1)
dl_page = 'https://www.gta5-mods.com' + m1.group(1)
h2 = urllib.request.urlopen(urllib.request.Request(dl_page, headers={'User-Agent': UA, 'Referer': page_url}), timeout=15).read().decode('utf-8', 'ignore')
m2 = re.search(r'https://files\.gta5-mods\.com/[^"\'\s<>]+', h2)
furl = m2.group(0)
ext = os.path.splitext(furl.split('?')[0])[1] or '.zip'
tmp_dir = r'D:\GATVEnhanced\ModUpdate'
os.makedirs(tmp_dir, exist_ok=True)
arc = os.path.join(tmp_dir, 'pla_1.2' + ext)
data = urllib.request.urlopen(urllib.request.Request(furl, headers={'User-Agent': UA, 'Referer': dl_page}), timeout=30).read()
open(arc, 'wb').write(data)
print('Downloaded:', arc, len(data))

out_dir = os.path.join(tmp_dir, 'ext')
subprocess.run([r'C:\Program Files\7-Zip\7z.exe', 'x', '-y', f'-o{out_dir}', arc], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

asis = glob.glob(os.path.join(out_dir, '**', '*.asi'), recursive=True)
print('Found ASI:', asis)
gta_dir = r'D:\GATVEnhanced\GTAVEnhanced'
for a in asis:
    dst = os.path.join(gta_dir, os.path.basename(a))
    shutil.copy2(a, dst)
    print('Updated:', dst, os.path.getsize(dst), 'bytes')

old_log = os.path.join(gta_dir, 'PackfileLimitAdjusterEnhanced.log')
if os.path.exists(old_log):
    os.remove(old_log)
shutil.rmtree(tmp_dir, ignore_errors=True)
print('DONE!')

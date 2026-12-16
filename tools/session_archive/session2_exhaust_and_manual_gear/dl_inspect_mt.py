import os, re, sys, glob, shutil, subprocess, urllib.request
sys.stdout.reconfigure(encoding='utf-8')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
SEVENZ = r'C:\Program Files\7-Zip\7z.exe'
WORK = r'D:\GATVEnhanced\_mt_tmp'
if os.path.exists(WORK):
    shutil.rmtree(WORK, ignore_errors=True)
os.makedirs(WORK, exist_ok=True)

def py_dl(url, referer, out_path, timeout=45):
    hdrs = {'User-Agent': UA}
    if referer:
        hdrs['Referer'] = referer
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as r, open(out_path, 'wb') as f:
        shutil.copyfileobj(r, f, 131072)

# 1. Check waldlc comments
try:
    h = urllib.request.urlopen(urllib.request.Request('https://www.gta5-mods.com/vehicles/lexus-lc-500-wald-sports-line-add-on-legacy-enhanced', headers={'User-Agent': UA}), timeout=15).read().decode('utf-8', 'ignore')
    print('=== waldlc page title ===', re.search(r'<title>([^<]+)</title>', h).group(1).strip(), flush=True)
except Exception as e:
    print('waldlc page err:', e, flush=True)

# 2. Download SHVDNE v1.1.0.6 via urllib (uses Windows system proxy)
shvdne_url = 'https://github.com/Chiheb-Bacha/ScriptHookVDotNetEnhanced/releases/download/v1.1.0.6/ScriptHookVDotNetEnhanced-v1.1.0.6.zip'
shvdne_zip = os.path.join(WORK, 'shvdne.zip')
py_dl(shvdne_url, '', shvdne_zip, timeout=45)
shvdne_dir = os.path.join(WORK, 'shvdne')
subprocess.run([SEVENZ, 'x', '-y', f'-o{shvdne_dir}', shvdne_zip], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print('\n=== SHVDNE v1.1.0.6 files ===', flush=True)
for r, _, fs in os.walk(shvdne_dir):
    for f in fs:
        print(' ', os.path.relpath(os.path.join(r, f), shvdne_dir), flush=True)

# 3. Download manual-transmission-net and manual-transmission-v
for slug in ['manual-transmission-net', 'manual-transmission-v']:
    page = f'https://www.gta5-mods.com/scripts/{slug}'
    h1 = urllib.request.urlopen(urllib.request.Request(page, headers={'User-Agent': UA}), timeout=15).read().decode('utf-8', 'ignore')
    m1 = re.search(r'href="(/[^"]+/download/\d+)"', h1)
    dl_page = 'https://www.gta5-mods.com' + m1.group(1)
    h2 = urllib.request.urlopen(urllib.request.Request(dl_page, headers={'User-Agent': UA, 'Referer': page}), timeout=15).read().decode('utf-8', 'ignore')
    m2 = re.search(r'https://files\.gta5-mods\.com/[^"\'\s<>]+', h2)
    furl = m2.group(0)
    ext = os.path.splitext(furl.split('?')[0])[1] or '.zip'
    arc = os.path.join(WORK, slug + ext)
    py_dl(furl, dl_page, arc, timeout=45)
    out = os.path.join(WORK, slug)
    subprocess.run([SEVENZ, 'x', '-y', f'-o{out}', arc], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f'\n=== {slug} files ===', flush=True)
    for r, _, fs in os.walk(out):
        for f in fs:
            fp = os.path.join(r, f)
            print(' ', os.path.relpath(fp, out), f'({os.path.getsize(fp)} B)', flush=True)
            if f.lower().endswith(('.ini', '.txt', '.md', '.xml', '.json', '.cs')):
                print('   --- CONTENT ---', flush=True)
                print(open(fp, 'r', encoding='utf-8', errors='ignore').read()[:2500], flush=True)

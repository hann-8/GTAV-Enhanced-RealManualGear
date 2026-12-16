import os
import re
import sys
import json
import glob
import shutil
import subprocess
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r'C:\Users\yutha\.gemini\config\skills\gtav-enhanced-car-modding\scripts')
import rpf7_tool

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
SEVENZ = r'C:\Program Files\7-Zip\7z.exe'
WORK = r'D:\GATVEnhanced\_batch2_cars'
os.makedirs(WORK, exist_ok=True)

CARS = [
    ('01_cullinan',     '劳斯莱斯 库里南 2026',          'https://www.gta5-mods.com/vehicles/2026-rolls-royce-cullinan-add-on-legacy-enhanced'),
    ('03_alpina_xb7',   '宝马 Alpina XB7',               'https://www.gta5-mods.com/vehicles/bmw-alpina-xb7-add-on-legacy-enhanced'),
    ('04_lc300',        '丰田 兰德酷路泽 LC300 VX.R',    'https://www.gta5-mods.com/vehicles/toyota-land-cruiser-300-vx-r-add-on-legacy-enhanced'),
    ('05_m5_g90',       '宝马 M5 (G90)',                 'https://www.gta5-mods.com/vehicles/bmw-m5-g90-add-on-legacy-enhanced'),
    ('06_m3_touring',   '宝马 M3 CS 旅行版 2026',        'https://www.gta5-mods.com/vehicles/2026-bmw-m3-cs-touring-add-on-legacy-enhanced'),
    ('07_bmw_330i',     '宝马 330i M运动版 (G20)',       'https://www.gta5-mods.com/vehicles/2021-bmw-330i-m-sport-g20-add-on-enahnced-legacy-animated-badged-debadged-tuning'),
    ('09_cle53',        '奔驰 AMG CLE 53 2027',          'https://www.gta5-mods.com/vehicles/2027-mercedes-amg-cle-53-add-on-legacy-enhanced'),
    ('10_sl63',         '奔驰 SL63 Mansory (电动敞篷)',  'https://www.gta5-mods.com/vehicles/mercedes-benz-sl63-mansory-add-on-legacy-enhanced-automated-roof'),
    ('11_ct5v',         '凯迪拉克 CT5-V Blackwing',      'https://www.gta5-mods.com/vehicles/cadillac-ct5-v-blackwing-add-on'),
    ('12_lc500',        '雷克萨斯 LC 500 WALD',          'https://www.gta5-mods.com/vehicles/lexus-lc-500-wald-sports-line-add-on-legacy-enhanced'),
    ('13_dbs_zagato',   '阿斯顿马丁 DBS GT Zagato',      'https://www.gta5-mods.com/vehicles/aston-martin-dbs-gt-zagato-add-on-legacy-enhanced'),
    ('14_durango',      '道奇 杜兰戈 SRT 2018',          'https://www.gta5-mods.com/vehicles/2018-dodge-durango-srt-add-on-template-tuning-lods-extras-animated-engine'),
    ('15_mustang_dh',   '福特 野马 Dark Horse',          'https://www.gta5-mods.com/vehicles/ford-mustang-dark-horse-add-on-legacy-enhanced'),
    ('16_polo_gti',     '大众 Polo GTI Mk5 2014',        'https://www.gta5-mods.com/vehicles/2014-volkswagen-polo-gti-mk5-add-on-enhanced-legacy-badged-debadged'),
    ('17_hellcat',      '道奇 地狱猫 Redeye',            'https://www.gta5-mods.com/vehicles/dodge-charger-srt-hellcat-redeye-dodge-challenger-srt-hellcat-redeye-add-on-legacy-enhanced'),
    ('18_gtr50',        '日产 GT-R50 by Italdesign',     'https://www.gta5-mods.com/vehicles/nissan-gt-r50-by-italdesign-add-on-legacy-enhanced'),
]

def unpack_recursive(ext_dir):
    # Unpack up to 2 levels of nested archives (e.g., Enhanced.rar / .zip / .oiv)
    unpacked = set()
    for _ in range(2):
        found = []
        for pat in ('*.rar', '*.zip', '*.7z', '*.oiv'):
            found.extend(glob.glob(os.path.join(ext_dir, '**', pat), recursive=True))
        new_arcs = [a for a in found if a not in unpacked]
        if not new_arcs:
            break
        for idx, a in enumerate(new_arcs):
            unpacked.add(a)
            # Skip FiveM / Legacy-only archives if there is an Enhanced one? No, unpack everything cleanly unless named fivem
            bn = os.path.basename(a).lower()
            if 'fivem' in bn or 'replace' in bn:
                continue
            sub_out = os.path.splitext(a)[0] + '_unpacked'
            os.makedirs(sub_out, exist_ok=True)
            subprocess.run([SEVENZ, 'x', '-y', f'-o{sub_out}', a], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def curl_dl(url, referer, out_path, timeout=1200):
    cmd = [
        'curl.exe', '-fSL', '-C', '-',
        '--retry', '5', '--retry-delay', '3',
        '--connect-timeout', '20',
        '--speed-limit', '5000', '--speed-time', '45',
        '--max-time', str(timeout),
        '-A', UA, '-e', referer,
        '-o', out_path, url
    ]
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        # If server rejects resume (e.g. rc=33 or 416), retry from scratch
        if os.path.exists(out_path):
            os.remove(out_path)
        cmd2 = [c for c in cmd if c not in ('-C', '-')]
        r = subprocess.run(cmd2, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if r.returncode != 0:
            raise RuntimeError(f'curl rc={r.returncode}: {r.stderr.strip()[-200:]}')

def process_car(item):
    key, cn_name, page_url = item
    res = {'key': key, 'cn_name': cn_name, 'url': page_url, 'candidates': [], 'error': None}
    try:
        ext_dir = os.path.join(WORK, 'ext_' + key)
        if not os.path.exists(ext_dir) or not glob.glob(os.path.join(ext_dir, '**', 'dlc.rpf'), recursive=True):
            if os.path.exists(ext_dir):
                shutil.rmtree(ext_dir, ignore_errors=True)
            h1 = urllib.request.urlopen(urllib.request.Request(page_url, headers={'User-Agent': UA}), timeout=25).read().decode('utf-8', 'ignore')
            m1 = re.search(r'href="(/[^"]+/download/\d+)"', h1)
            if not m1:
                raise RuntimeError('No download link on page')
            dl_page = 'https://www.gta5-mods.com' + m1.group(1)
            h2 = urllib.request.urlopen(urllib.request.Request(dl_page, headers={'User-Agent': UA, 'Referer': page_url}), timeout=25).read().decode('utf-8', 'ignore')
            m2 = re.search(r'https://files\.gta5-mods\.com/[^"\'\s<>]+', h2)
            if not m2:
                raise RuntimeError('No file URL on download page')
            furl = m2.group(0)
            ext = os.path.splitext(furl.split('?')[0])[1] or '.rar'
            arc = os.path.join(WORK, key + ext)
            curl_dl(furl, dl_page, arc, timeout=1200)
            os.makedirs(ext_dir, exist_ok=True)
            subprocess.run([SEVENZ, 'x', '-y', f'-o{ext_dir}', arc], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            unpack_recursive(ext_dir)

        rpfs = glob.glob(os.path.join(ext_dir, '**', 'dlc.rpf'), recursive=True)
        for rpf in sorted(rpfs):
            rel = os.path.relpath(rpf, ext_dir)
            dlc_dir_name = os.path.basename(os.path.dirname(rpf))
            try:
                info = rpf7_tool.inspect_dlc(rpf)
                vers = sorted(list(info['rsc7_versions']))
                is_gen9 = (('.yft', 171) in info['rsc7_versions']
                           and ('.yft', 162) not in info['rsc7_versions']
                           and ('.ytd', 13) not in info['rsc7_versions'])
                res['candidates'].append({
                    'rpf': rpf,
                    'rel': rel,
                    'dlc_folder': dlc_dir_name,
                    'size_mb': round(os.path.getsize(rpf) / (1024 * 1024), 2),
                    'is_gen9': is_gen9,
                    'rsc7': vers,
                    'models': info['models'],
                    'audios': info['audios'],
                    'kit_ids': info['kit_ids'],
                    'missing_files': info['missing_files'],
                    'has_default_kit_override': info['has_default_kit_override'],
                })
            except Exception as ie:
                res['candidates'].append({
                    'rpf': rpf,
                    'rel': rel,
                    'dlc_folder': dlc_dir_name,
                    'inspect_err': str(ie),
                })
        gen9_cnt = sum(1 for c in res['candidates'] if c.get('is_gen9'))
        print(f'  [DONE] {key:14s} | rpfs={len(rpfs)} | gen9_pass={gen9_cnt} | models={[c.get("models") for c in res["candidates"] if c.get("is_gen9")]}', flush=True)
    except Exception as e:
        res['error'] = str(e)
        print(f'  [ERR]  {key:14s} | {e}', flush=True)
    return res

if __name__ == '__main__':
    print(f'=== Downloading & Gen9-inspecting {len(CARS)} car packages (6 workers, curl resume) ===', flush=True)
    results = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(process_car, c) for c in CARS]
        for f in as_completed(futs):
            results.append(f.result())
    results.sort(key=lambda x: x['key'])
    out_json = os.path.join(WORK, 'manifest.json')
    with open(out_json, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f'\n=== Manifest saved to {out_json} ===', flush=True)
    for r in results:
        if r['error']:
            print(f'  FAIL {r["key"]}: {r["error"]}')
        else:
            g9 = [c for c in r['candidates'] if c.get('is_gen9')]
            g8 = [c for c in r['candidates'] if c.get('is_gen9') is False]
            err = [c for c in r['candidates'] if 'inspect_err' in c]
            print(f'  {r["key"]:14s} | GEN9={len(g9)} GEN8={len(g8)} ERR={len(err)}')
            for c in g9:
                print(f'      -> [GEN9] {c["rel"]} | dlc={c["dlc_folder"]} | models={c["models"]} | miss={c["missing_files"]} | {c["size_mb"]}MB')
            if not g9:
                for c in g8:
                    print(f'      -> [GEN8] {c["rel"]} | rsc7={c["rsc7"]} | models={c["models"]}')
                for c in err:
                    print(f'      -> [INSP_ERR] {c["rel"]} | {c["inspect_err"]}')

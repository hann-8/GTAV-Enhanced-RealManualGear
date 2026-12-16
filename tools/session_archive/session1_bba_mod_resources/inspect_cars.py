import os
import re
import sys
import subprocess
import glob

sys.stdout.reconfigure(encoding='utf-8')

SEVENZ = r'C:\Program Files\7-Zip\7z.exe'
RAGE = r'D:\GATVEnhanced\ModStaging\rage.exe'
DL_DIR = r'D:\GATVEnhanced\ModStaging\downloads'
CAR_EXT = r'D:\GATVEnhanced\ModStaging\extracted\cars'
os.makedirs(CAR_EXT, exist_ok=True)

car_archives = sorted(glob.glob(os.path.join(DL_DIR, 'car_*')))

for arc in car_archives:
    key = os.path.splitext(os.path.basename(arc))[0]
    out_dir = os.path.join(CAR_EXT, key)
    if not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)
        subprocess.run([SEVENZ, 'x', '-y', f'-o{out_dir}', arc], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Also unpack any .oiv inside if no dlc.rpf directly found
    rpfs = glob.glob(os.path.join(out_dir, '**', 'dlc.rpf'), recursive=True)
    if not rpfs:
        oivs = glob.glob(os.path.join(out_dir, '**', '*.oiv'), recursive=True)
        for idx, oiv in enumerate(oivs):
            oout = os.path.join(out_dir, f'_oiv_{idx}')
            subprocess.run([SEVENZ, 'x', '-y', f'-o{oout}', oiv], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        rpfs = glob.glob(os.path.join(out_dir, '**', 'dlc.rpf'), recursive=True)

    # Prefer Enhanced version if multiple dlc.rpf exist
    chosen = None
    if len(rpfs) == 1:
        chosen = rpfs[0]
    elif len(rpfs) > 1:
        enh = [p for p in rpfs if 'enhanced' in p.lower() or 'gen9' in p.lower()]
        addon = [p for p in rpfs if 'add-on' in p.lower() or 'addon' in p.lower() or 'single' in p.lower()]
        if enh:
            chosen = enh[0]
        elif addon:
            chosen = addon[0]
        else:
            chosen = rpfs[0]

    print(f'=== {key} (found {len(rpfs)} dlc.rpf) ===')
    for p in rpfs:
        rel = os.path.relpath(p, out_dir)
        mark = ' [CHOSEN]' if p == chosen else ''
        print(f'  RPF: {rel}{mark}')

    if chosen:
        dlc_folder = os.path.basename(os.path.dirname(chosen))
        # List entries inside dlc.rpf
        res = subprocess.run([RAGE, '--no-update-check', 'list', chosen], capture_output=True, text=True)
        lines = [l.strip() for l in res.stdout.splitlines() if l.strip()]
        has_awc = any(l.lower().endswith('.awc') for l in lines)
        vmeta_entries = [l for l in lines if l.lower().endswith('vehicles.meta')]
        print(f'  dlc_folder={dlc_folder} | has_own_awc={has_awc} | vehicles.meta={vmeta_entries}')
        if vmeta_entries:
            tmp_meta = os.path.join(out_dir, '_meta_check')
            os.makedirs(tmp_meta, exist_ok=True)
            subprocess.run([RAGE, '--no-update-check', 'extract', chosen, vmeta_entries[0], '-o', tmp_meta], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            extracted_metas = glob.glob(os.path.join(tmp_meta, '**', 'vehicles.meta'), recursive=True)
            if extracted_metas:
                txt = open(extracted_metas[0], 'r', encoding='utf-8', errors='ignore').read()
                models = re.findall(r'<modelName>\s*([^<\s]+)\s*</modelName>', txt)
                audios = re.findall(r'<audioNameHash>\s*([^<]*)\s*</audioNameHash>', txt)
                print(f'  modelName={models} | audioNameHash={audios}')

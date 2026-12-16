import os
import re
import sys
import subprocess
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding='utf-8')

GTA_DIR = r'D:\GATVEnhanced\GTAVEnhanced'
RAGE = r'D:\GATVEnhanced\ModStaging\rage.exe'

# 1. Validate XML files
xml_files = [
    os.path.join(GTA_DIR, 'newmods', 'common', 'data', 'dlclist.xml'),
    os.path.join(GTA_DIR, 'newmods', 'common', 'data', 'gameconfig.xml'),
    os.path.join(GTA_DIR, 'menyooStuff', 'AddedVehicleModels.xml'),
]
for xf in xml_files:
    tree = ET.parse(xf)
    root = tree.getroot()
    print(f'[XML OK] {xf} (root=<{root.tag}>)')

# 2. Verify every installed DLC entry in dlclist.xml exists in newmods/dlcpacks (for our 23 custom ones)
dlc_tree = ET.parse(xml_files[0])
items = [el.text.strip() for el in dlc_tree.findall('.//Item') if el.text]
print(f'Total dlclist.xml entries: {len(items)}')
custom_dlcs = items[-23:]
missing = []
for it in custom_dlcs:
    m = re.match(r'dlcpacks:/([^/]+)/', it)
    if not m:
        missing.append(it)
        continue
    name = m.group(1)
    rpf = os.path.join(GTA_DIR, 'newmods', 'dlcpacks', name, 'dlc.rpf')
    if not os.path.exists(rpf):
        missing.append(rpf)
assert not missing, f'Missing DLCs: {missing}'
print(f'[DLC OK] All 23 custom dlc.rpf files exist and match dlclist.xml!')

# 3. Verify root binaries & configs
required_root = [
    'xinput1_4.dll',
    'ScriptHookV.dll',
    'Menyoo.asi',
    'RageOpenV.asi',
    'PackfileLimitAdjusterEnhanced.asi',
    'PackfileLimitAdjusterEnhanced.ini',
    'HeapAdjuster.asi',
    'HeapAdjuster.ini',
    'args.txt',
    'commandline.txt',
    r'menyooStuff\menyooConfig.ini',
    r'menyooStuff\Language\chinese.json',
    r'menyooStuff\AddedVehicleModels.xml',
]
for rel in required_root:
    p = os.path.join(GTA_DIR, rel)
    assert os.path.exists(p), f'Missing required file: {p}'
assert not os.path.exists(os.path.join(GTA_DIR, 'dinput8.dll')), 'dinput8.dll should not coexist with xinput1_4.dll'
print(f'[ROOT OK] All {len(required_root)} core files present, no duplicate dinput8.dll.')

# 4. Read back audioNameHash from 5 representative repacked cars to double-check
check_cars = ['dym5cs', 'm3g80', '23x5', 'mmsc', 'ocnauda8l22h', 'rs322', 'r820']
tmp = r'D:\GATVEnhanced\ModStaging\_verify_tmp'
os.makedirs(tmp, exist_ok=True)
for c in check_cars:
    rpf = os.path.join(GTA_DIR, 'newmods', 'dlcpacks', c, 'dlc.rpf')
    lst = subprocess.run([RAGE, '--no-update-check', 'list', rpf], capture_output=True, text=True).stdout
    vm = [l.strip() for l in lst.splitlines() if l.strip().lower().endswith('vehicles.meta')][0]
    sub = os.path.join(tmp, c)
    subprocess.run([RAGE, '--no-update-check', 'extract', rpf, vm, '-o', sub], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for r, _, fs in os.walk(sub):
        for fn in fs:
            if fn.lower() == 'vehicles.meta':
                t = open(os.path.join(r, fn), encoding='utf-8', errors='ignore').read()
                ah = re.findall(r'<audioNameHash>([^<]+)</audioNameHash>', t)
                print(f'  [VERIFY AUDIO] {c} -> audioNameHash={ah}')

# 5. Check imported save files
save_dir = r'C:\Users\yutha\Documents\Rockstar Games\GTAV Enhanced\Profiles\13D6500B'
for sf in ['SGTA50000', 'SGTA50015']:
    assert os.path.exists(os.path.join(save_dir, sf)), f'Missing save: {sf}'
print('[SAVE OK] Local saves SGTA50000 & SGTA50015 verified in GTAV Enhanced profile!')

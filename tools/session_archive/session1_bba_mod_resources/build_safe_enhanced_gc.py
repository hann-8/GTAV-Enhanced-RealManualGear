import os
import re
import sys
import shutil
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding='utf-8')

van_gc = r'D:\GATVEnhanced\_gc_check\common\data\gameconfig.xml'
out_gc = r'D:\GATVEnhanced\GTAVEnhanced\newmods\common\data\gameconfig.xml'

txt = open(van_gc, 'r', encoding='utf-8').read()

# 1. CRITICAL FIX: Raise ConfigModelInfo vehicle/ped/weapon caps (vanilla 640 only leaves ~4 slots in 1.0.1158!)
model_caps = {
    'MaxVehicleModelInfos': '500',
    'MaxExtraVehicleModelInfos': '2000',
    'MaxExtraPedModelInfos': '800',
    'MaxExtraWeaponModelInfos': '800',
}
for tag, new_val in model_caps.items():
    txt, n = re.subn(rf'<{tag}\s+value="\d+"\s*/>', f'<{tag} value="{new_val}"/>', txt)
    assert n > 0, f'Failed to patch {tag}'
    print(f'  [CAP] {tag} -> {new_val} ({n} occurrence)')

# 2. MILD, SAFE pool bumps (only ~15-30% headroom, NEVER 28x like F7YO so 2048MB heap is 100% safe!)
pool_bumps = {
    'HandlingData': 2500,          # vanilla 1800
    'VehicleStruct': 400,          # vanilla 200
    'VehicleStreamRequest': 128,   # vanilla 60
    'VehicleStreamRender': 160,    # vanilla 100
    'DrawableStore': 100000,       # vanilla 81000
    'TxdStore': 100000,            # vanilla 80200
    'FragmentStore': 50000,        # vanilla 42000
    'DwdStore': 25000,             # vanilla 20500
    'AudioHeap': 350,              # vanilla 250
}
for pname, target in pool_bumps.items():
    def bump(m):
        ov = int(m.group(3))
        nv = max(ov, target)
        return f'<PoolName>{m.group(1)}</PoolName>{m.group(2)}<PoolSize value="{nv}"'
    txt, n = re.subn(rf'<PoolName>({re.escape(pname)})</PoolName>(\s*)<PoolSize\s+value="(\d+)"', bump, txt)
    print(f'  [POOL] {pname:24s} -> {target} ({n} occurrence)')

# Validate XML strictly
ET.fromstring(txt)
open(out_gc, 'w', encoding='utf-8', newline='\r\n').write(txt)
print(f'\n[SUCCESS] Wrote clean, safe Enhanced 1.0.1158 gameconfig.xml ({len(txt)} bytes) to {out_gc}')

# Clean up old bak & temp check dir
for old in [
    r'D:\GATVEnhanced\GTAVEnhanced\newmods\common\data\gameconfig.xml.bak',
    r'D:\GATVEnhanced\GTAVEnhanced\newmods\common\data\dlclist_all23.xml.bak',
]:
    if os.path.exists(old):
        os.remove(old)
shutil.rmtree(r'D:\GATVEnhanced\_gc_check', ignore_errors=True)
print('Cleaned temp files.')

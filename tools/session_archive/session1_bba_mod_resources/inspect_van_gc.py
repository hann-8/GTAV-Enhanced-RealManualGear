import os
import re
import sys
import struct

sys.stdout.reconfigure(encoding='utf-8')

p = r'D:\GATVEnhanced\_gc_check\common\data\gameconfig.xml'
if os.path.exists(p):
    txt = open(p, encoding='utf-8').read()
    keys = ['HandlingData','VehicleStruct','CVehicleStreamRequestGfx','CVehicleStreamRenderGfx','CBaseModelInfo','DrawableStore','TxdStore','DwdStore','FragmentStore','AudioHeap','CExtraContent','Vehicle','ModelInfo','MapDataStore','Object','Building','scrGlobals','ModelBvh']
    print("=== Vanilla Enhanced 1.0.1158.16 gameconfig pools ===")
    for m in re.finditer(r'<PoolName>([^<]+)</PoolName>\s*<PoolSize\s+value="(\d+)"', txt):
        n, v = m.group(1), m.group(2)
        if any(k.lower() in n.lower() for k in keys):
            print(f"  {n:35s} = {v}")
    # Also check ConfigModelInfo / Vehicle limits outside PoolName!
    print("\n=== ConfigModelInfo / Vehicle section ===")
    m2 = re.search(r'<ConfigModelInfo>.*?</ConfigModelInfo>', txt, re.S)
    if m2:
        print(m2.group(0)[:1200])
else:
    print("Waiting for gameconfig.xml extraction...")

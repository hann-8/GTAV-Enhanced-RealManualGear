import os
import re
import sys
import json
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r'C:\Users\yutha\.gemini\config\skills\gtav-enhanced-car-modding\scripts')
import rpf7_tool

MANIFEST = r'D:\GATVEnhanced\_batch2_cars\manifest.json'
DLCLIST_PATH = rpf7_tool.DLCLIST_PATH
MENYOO_AVM_PATH = rpf7_tool.MENYOO_AVM_PATH

NEW_SOUNDS = [
    'aq91hellcatv8',
    'aq10nisvr38dett',
    'ta007toy2ur',
    'aq02coyotef150',
    'aston59v12',
    'ea888',
    'st37lfa',
]

# key -> (audioNameHash, {modelName: chinese_display_name})
CAR_PLAN = {
    '01_cullinan':   ('aq98amgm279',     {'mrrc':      '劳斯莱斯 库里南 (2026)'}),
    '03_alpina_xb7': ('s63b44',          {'alpina':    '宝马 Alpina XB7'}),
    '04_lc300':      ('ta007toy2ur',     {'300vxr':    '丰田 兰德酷路泽 LC300 VX.R'}),
    '05_m5_g90':     ('s63b44',          {'m5g90':     '宝马 M5 (G90)'}),
    '06_m3_touring': ('aq70bmws58',      {'m3cst':     '宝马 M3 CS 旅行版 (2026)'}),
    '07_bmw_330i':   ('ea888',           {'3erg20':    '宝马 330i M运动版 (G20)'}),
    '09_cle53':      ('aq67merm177',     {'amgcle27':  '奔驰 AMG CLE 53 (2027)'}),
    '10_sl63':       ('aq67merm177',     {'man63':     '奔驰 SL63 Mansory (电动敞篷)'}),
    '11_ct5v':       ('aq91hellcatv8',   {'cv5':       '凯迪拉克 CT5-V Blackwing'}),
    '12_lc500':      ('ta007toy2ur',     {'waldlc':    '雷克萨斯 LC 500 WALD'}),
    '13_dbs_zagato': ('aston59v12',      {'zagato':    '阿斯顿马丁 DBS GT Zagato'}),
    '14_durango':    ('aq91hellcatv8',   {'durango18': '道奇 杜兰戈 SRT (2018)'}),
    '15_mustang_dh': ('aq02coyotef150',  {'fmdh':      '福特 野马 Dark Horse'}),
    '16_polo_gti':   ('ea888',           {'pologti14': '大众 Polo GTI Mk5 (2014)'}),
    '17_hellcat':    ('aq91hellcatv8',   {
        'hellcat': '道奇 挑战者 SRT 地狱猫 Redeye',
        'redeye':  '道奇 战马 SRT 地狱猫 Redeye',
    }),
    '18_gtr50':      ('aq10nisvr38dett', {'ital50':    '日产 GT-R50 by Italdesign'}),
}

manifest = json.load(open(MANIFEST, 'r', encoding='utf-8'))

installed_dlcs = []
installed_models = []

print('=== Step 1: Installing 16 Gen9 car DLCs (17 vehicles) ===', flush=True)
for entry in manifest:
    key = entry['key']
    audio_hash, model_cn_map = CAR_PLAN[key]
    gen9_cands = [c for c in entry['candidates'] if c.get('is_gen9')]
    assert len(gen9_cands) == 1, f'Expected 1 Gen9 candidate for {key}, got {len(gen9_cands)}'
    cand = gen9_cands[0]
    src_rpf = cand['rpf']
    dlc_name = cand['dlc_folder']
    rpf7_tool.cmd_install(src_rpf, dlc_name, audio_hash)
    installed_dlcs.append(dlc_name)
    for m in cand['models']:
        cn = model_cn_map.get(m, m)
        installed_models.append((m, cn, dlc_name, audio_hash))

print('\n=== Step 2: Updating dlclist.xml ===', flush=True)
dlclist_txt = open(DLCLIST_PATH, 'r', encoding='utf-8').read()
existing_items = set(x.lower() for x in re.findall(r'dlcpacks:/([^/]+)/', dlclist_txt, re.I))
to_add_dlc = []
for d in NEW_SOUNDS + installed_dlcs:
    if d.lower() not in existing_items:
        to_add_dlc.append(d)
        existing_items.add(d.lower())

if to_add_dlc:
    insert_block = ''.join(f'\t\t<Item>dlcpacks:/{d}/</Item>\n' for d in to_add_dlc)
    dlclist_txt = dlclist_txt.replace('\t</Paths>', insert_block + '\t</Paths>')
    open(DLCLIST_PATH, 'w', encoding='utf-8', newline='\n').write(dlclist_txt)
    ET.parse(DLCLIST_PATH)
print(f'  Added {len(to_add_dlc)} new DLC entries to dlclist.xml: {to_add_dlc}', flush=True)

print('\n=== Step 3: Updating Menyoo AddedVehicleModels.xml ===', flush=True)
avm_txt = open(MENYOO_AVM_PATH, 'r', encoding='utf-8').read()
existing_models = set(x.lower() for x in re.findall(r'modelName="([^"]+)"', avm_txt, re.I))
to_add_models = []
for m, cn, dlc_name, audio_hash in installed_models:
    if m.lower() not in existing_models:
        h = f'0x{rpf7_tool.joaat(m):08x}'
        to_add_models.append((m, h, cn))
        existing_models.add(m.lower())

if to_add_models:
    insert_block = ''.join(f'\t<VehModel modelName="{m}" modelHash="{h}" customName="{cn}" />\n' for m, h, cn in to_add_models)
    avm_txt = avm_txt.replace('</AddedVehicleModels>', insert_block + '</AddedVehicleModels>')
    open(MENYOO_AVM_PATH, 'w', encoding='utf-8', newline='\n').write(avm_txt)
    ET.parse(MENYOO_AVM_PATH)
print(f'  Added {len(to_add_models)} new vehicles to Menyoo AddedVehicleModels.xml', flush=True)
for m, h, cn in to_add_models:
    print(f'    + {m:12s} | {h} | {cn}', flush=True)

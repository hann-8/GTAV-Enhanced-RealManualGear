import os
import re
import sys
import shutil
import subprocess

sys.stdout.reconfigure(encoding='utf-8')

RAGE = r'D:\GATVEnhanced\ModStaging\rage.exe'
GTA_DIR = r'D:\GATVEnhanced\GTAVEnhanced'
NEWMODS_DATA = os.path.join(GTA_DIR, 'newmods', 'common', 'data')
NEWMODS_DLC = os.path.join(GTA_DIR, 'newmods', 'dlcpacks')
WORK_DIR = r'D:\GATVEnhanced\ModStaging\work_repack'

os.makedirs(NEWMODS_DATA, exist_ok=True)
os.makedirs(NEWMODS_DLC, exist_ok=True)
os.makedirs(WORK_DIR, exist_ok=True)

def joaat(s: str) -> int:
    h = 0
    for c in s.lower().encode('ascii'):
        h = (h + c) & 0xFFFFFFFF
        h = (h + ((h << 10) & 0xFFFFFFFF)) & 0xFFFFFFFF
        h = (h ^ (h >> 6)) & 0xFFFFFFFF
    h = (h + ((h << 3) & 0xFFFFFFFF)) & 0xFFFFFFFF
    h = (h ^ (h >> 11)) & 0xFFFFFFFF
    h = (h + ((h << 15) & 0xFFFFFFFF)) & 0xFFFFFFFF
    return h

# Unit test joaat against user's existing entry
assert joaat('POSTLUDE') == 0xee6f8f79, f"joaat mismatch: {hex(joaat('POSTLUDE'))}"
print("joaat() verified: POSTLUDE == 0xee6f8f79")

SOUNDS = [
    ('aq70bmws58', r'D:\GATVEnhanced\ModStaging\extracted\sounds\snd_bmw_s58\_oiv_unpacked\content\mod\aq70bmws58\dlc.rpf'),
    ('s63b44', r'D:\GATVEnhanced\ModStaging\extracted\sounds\snd_bmw_s63\_oiv_unpacked\content\mod\s63b44\dlc.rpf'),
    ('ta176m177', r'D:\GATVEnhanced\ModStaging\extracted\sounds\snd_amg_m177\_oiv_unpacked\content\mod\ta176m177\dlc.rpf'),
    ('ta178amgb', r'D:\GATVEnhanced\ModStaging\extracted\sounds\snd_amg_m177\_oiv_gtbs\content\mod\ta178amgb\dlc.rpf'),
    ('aq62merm156', r'D:\GATVEnhanced\ModStaging\extracted\sounds\snd_amg_m156\_oiv_unpacked\content\mod\aq62merm156\dlc.rpf'),
    ('audi5cylpack', r'D:\GATVEnhanced\ModStaging\extracted\sounds\snd_audi_i5\_oiv_unpacked\content\mod\audi5cylpack\dlc.rpf'),
    ('ea825', r'D:\GATVEnhanced\ModStaging\extracted\sounds\snd_audi_v8\_oiv_unpacked\content\mod\ea825\dlc.rpf'),
    ('aq68lam52v10', r'D:\GATVEnhanced\ModStaging\extracted\sounds\snd_audi_v10\_oiv_unpacked\content\mod\aq68lam52v10\dlc.rpf'),
]

CARS = [
    # (dlc_name, model_name, display_name, target_audio_hash, source_rpf)
    ('dym5cs',       'dym5cs',       '宝马 M5 CS (2021)',            's63b44',       r'D:\GATVEnhanced\ModStaging\extracted\cars\car_bmw_m5cs\BMW M5 CS [DY]\Enhanced\dym5cs\dlc.rpf'),
    ('m3g80',        'm3g80',        '宝马 M3 G80 雷霆版 (2025)',     'aq70bmws58',   r'D:\GATVEnhanced\ModStaging\extracted\cars\car_bmw_m3g80\_enh\m3g80\dlc.rpf'),
    ('m4comp',       'm4comp',       '宝马 M4 雷霆版 (2025)',         'aq70bmws58',   r'D:\GATVEnhanced\ModStaging\extracted\cars\car_bmw_m4\_enh\m4comp\dlc.rpf'),
    ('wide',         'wide',         '宝马 M8 雷霆宽体版',            's63b44',       r'D:\GATVEnhanced\ModStaging\extracted\cars\car_bmw_m8\Enhanced\wide\dlc.rpf'),
    ('m2cs',         'm2cs',         '宝马 M2 CS (2026)',            'aq70bmws58',   r'D:\GATVEnhanced\ModStaging\extracted\cars\car_bmw_m2cs\Enhanced\m2cs\dlc.rpf'),
    ('23x5',         '23x5',         '宝马 X5 (2024)',               'aq70bmws58',   r'D:\GATVEnhanced\ModStaging\extracted\cars\car_bmw_x5\24x5\Add-On\23x5\dlc.rpf'),
    ('mmsc',         'mmsc',         '奔驰 迈巴赫 S级',               'ta176m177',    r'D:\GATVEnhanced\ModStaging\extracted\cars\car_merc_maybach\Enhanced\mmsc\dlc.rpf'),
    ('amg63s',       'amg63s',       '奔驰 AMG E 63 S (W213)',       'ta176m177',    r'D:\GATVEnhanced\ModStaging\extracted\cars\car_merc_e63s\Enhanced\amg63s\dlc.rpf'),
    ('amggt63s',     'amggt63s',     '奔驰 AMG GT 63 S',             'ta178amgb',    r'D:\GATVEnhanced\ModStaging\extracted\cars\car_merc_gt63s\amggt63s\dlc.rpf'),
    ('xG632019',     'XG632019',     '奔驰 AMG G63 大G',             'aq62merm156',  r'D:\GATVEnhanced\ModStaging\extracted\cars\car_merc_g63\xG632019\dlc.rpf'),
    ('ocnauda8l22h', 'ocnauda8l22h', '奥迪 A8 L 霍希版 (2022)',      'ea825',        r'D:\GATVEnhanced\ModStaging\extracted\cars\car_audi_a8horch\Audi A8 L Horch 2022\Add-On\ocnauda8l22h\dlc.rpf'),
    ('rs322',        'rs322',        '奥迪 RS3 Sportback (2022)',    'audiea855',    r'D:\GATVEnhanced\ModStaging\extracted\cars\car_audi_rs3\Audi rs3 2022 By RsMods 1.0a\Enhanced\Addon\rs322\dlc.rpf'),
    ('avantcps',     'avantcps',     '奥迪 RS4 Avant 竞速版',        'ea825',        r'D:\GATVEnhanced\ModStaging\extracted\cars\car_audi_rs4\Enhanced\avantcps\dlc.rpf'),
    ('abtrs7',       'abtrs7',       '奥迪 ABT RS7-R',               'ea825',        r'D:\GATVEnhanced\ModStaging\extracted\cars\car_audi_rs7\Enhanced\abtrs7\dlc.rpf'),
    ('r820',         'r820',         '奥迪 R8 V10 (2020)',           'aq68lam52v10', r'D:\GATVEnhanced\ModStaging\extracted\cars\car_audi_r8\Audi r8 2020 By RsMods 1.3\Addon\r820\dlc.rpf'),
]

installed_dlcs = []

print("\n=== Step 1: Installing 8 Engine Sound Packs ===")
for dlc_name, src_rpf in SOUNDS:
    assert os.path.exists(src_rpf), f"Missing sound RPF: {src_rpf}"
    dst_dir = os.path.join(NEWMODS_DLC, dlc_name)
    os.makedirs(dst_dir, exist_ok=True)
    dst_rpf = os.path.join(dst_dir, 'dlc.rpf')
    shutil.copy2(src_rpf, dst_rpf)
    v = subprocess.run([RAGE, '--no-update-check', 'verify', dst_rpf], capture_output=True, text=True)
    if v.returncode != 0:
        raise RuntimeError(f"Sound verify failed for {dlc_name}: {v.stdout} {v.stderr}")
    installed_dlcs.append(dlc_name)
    print(f"  [SOUND OK] {dlc_name} ({os.path.getsize(dst_rpf)//1024} KB)")

print("\n=== Step 2: Patching audioNameHash & Installing 15 BBA Cars ===")
for dlc_name, model_name, disp, audio_hash, src_rpf in CARS:
    assert os.path.exists(src_rpf), f"Missing car RPF: {src_rpf}"
    car_work = os.path.join(WORK_DIR, dlc_name)
    if os.path.exists(car_work):
        shutil.rmtree(car_work)
    os.makedirs(car_work, exist_ok=True)

    # Extract full outer dlc.rpf (nested .rpf files remain untouched!)
    ex = subprocess.run([RAGE, '--no-update-check', 'extract', src_rpf, '-o', car_work], capture_output=True, text=True)
    if ex.returncode != 0:
        raise RuntimeError(f"Extract failed for {dlc_name}: {ex.stdout} {ex.stderr}")

    # Find vehicles.meta and patch <audioNameHash>
    patched = False
    for root, _, files in os.walk(car_work):
        for fn in files:
            if fn.lower() == 'vehicles.meta':
                fp = os.path.join(root, fn)
                txt = open(fp, 'r', encoding='utf-8', errors='ignore').read()
                new_txt, cnt = re.subn(
                    r'<audioNameHash\s*/>|<audioNameHash>[^<]*</audioNameHash>',
                    f'<audioNameHash>{audio_hash}</audioNameHash>',
                    txt
                )
                if cnt == 0:
                    raise RuntimeError(f"No <audioNameHash> found in {fp}")
                open(fp, 'w', encoding='utf-8', newline='\n').write(new_txt)
                patched = True

    if not patched:
        raise RuntimeError(f"vehicles.meta not found after extracting {dlc_name}")

    # Repack into V7 OPEN dlc.rpf directly in newmods/dlcpacks/<dlc_name>/dlc.rpf
    dst_dir = os.path.join(NEWMODS_DLC, dlc_name)
    os.makedirs(dst_dir, exist_ok=True)
    dst_rpf = os.path.join(dst_dir, 'dlc.rpf')
    cr = subprocess.run([RAGE, '--no-update-check', 'create', '--version', '7', '-e', 'open', '-o', dst_rpf, car_work], capture_output=True, text=True)
    if cr.returncode != 0:
        raise RuntimeError(f"Create RPF failed for {dlc_name}: {cr.stdout} {cr.stderr}")

    # Verify newly created dlc.rpf
    vr = subprocess.run([RAGE, '--no-update-check', 'verify', dst_rpf], capture_output=True, text=True)
    if vr.returncode != 0:
        raise RuntimeError(f"Verify failed for {dlc_name}: {vr.stdout} {vr.stderr}")

    installed_dlcs.append(dlc_name)
    print(f"  [CAR OK] {disp} | dlc={dlc_name} | spawn={model_name} | sound={audio_hash} ({os.path.getsize(dst_rpf)/1048576:.1f} MB)")

print("\n=== Step 3: Building newmods/common/data/dlclist.xml ===")
van_dlc_path = r'D:\GATVEnhanced\ModStaging\vanilla_extract\dlclist.xml\common\data\dlclist.xml'
van_txt = open(van_dlc_path, 'r', encoding='utf-8').read()
insert_lines = '\n'.join(f'\t\t<Item>dlcpacks:/{d}/</Item>' for d in installed_dlcs)
new_dlc_txt = van_txt.replace('\t</Paths>', f'{insert_lines}\n\t</Paths>')
assert new_dlc_txt != van_txt, "Failed to inject items into dlclist.xml"
out_dlc_path = os.path.join(NEWMODS_DATA, 'dlclist.xml')
open(out_dlc_path, 'w', encoding='utf-8', newline='\r\n').write(new_dlc_txt)
print(f"  Wrote {out_dlc_path} (+{len(installed_dlcs)} entries)")

print("\n=== Step 4: Installing Enhanced Gameconfig (The Kortz Center Heist / 1.0.1158) ===")
src_gc = r'D:\GATVEnhanced\ModStaging\extracted\gameconfig\Gta Config for The Kortz Center Heist\Stock Traffic (Means Gta base)\gameconfig.xml'
assert os.path.exists(src_gc), f"Missing gameconfig: {src_gc}"
dst_gc = os.path.join(NEWMODS_DATA, 'gameconfig.xml')
shutil.copy2(src_gc, dst_gc)
print(f"  Installed {dst_gc} ({os.path.getsize(dst_gc)} bytes)")

print("\n=== Step 5: Updating Adjuster INIs ===")
open(os.path.join(GTA_DIR, 'HeapAdjuster.ini'), 'w', encoding='ascii').write('[HEAP_SETTINGS]\nHEAP_SIZE = 2048\n')
open(os.path.join(GTA_DIR, 'PackfileLimitAdjusterEnhanced.ini'), 'w', encoding='ascii').write('[PACKFILE_SETTINGS]\nPACKFILEARRAY_SIZE = 26640\n')
print("  Updated HeapAdjuster.ini (2048) & PackfileLimitAdjusterEnhanced.ini (26640)")

print("\n=== Step 6: Updating Menyoo AddedVehicleModels.xml ===")
avm_path = os.path.join(GTA_DIR, 'menyooStuff', 'AddedVehicleModels.xml')
avm_txt = open(avm_path, 'r', encoding='utf-8').read()
added_cnt = 0
new_entries = []
for dlc_name, model_name, disp, audio_hash, _ in CARS:
    if f'modelName="{model_name}"' not in avm_txt and f'modelName="{model_name.upper()}"' not in avm_txt:
        h_hex = f'0x{joaat(model_name):08x}'
        new_entries.append(f'\t<VehModel modelName="{model_name}" modelHash="{h_hex}" customName="{disp}" />')
        added_cnt += 1
if new_entries:
    block = '\n'.join(new_entries)
    avm_txt = avm_txt.replace('</AddedVehicleModels>', f'{block}\n</AddedVehicleModels>')
    open(avm_path, 'w', encoding='utf-8', newline='\n').write(avm_txt)
print(f"  Added {added_cnt} BBA vehicles to {avm_path}")

print("\nALL DONE SUCCESSFULLY!")

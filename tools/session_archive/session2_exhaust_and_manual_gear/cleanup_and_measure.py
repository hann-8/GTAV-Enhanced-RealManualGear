import os, shutil, sys
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r'C:\Users\yutha\.gemini\config\skills\gtav-enhanced-car-modding\scripts')
import rpf7_tool

# Clean temp download dirs
for name in os.listdir(r'D:\GATVEnhanced'):
    if name.startswith('_batch'):
        p = os.path.join(r'D:\GATVEnhanced', name)
        shutil.rmtree(p, ignore_errors=True)
        print(f'[CLEANED] {p}')

# Measure exact disk usage
DLC_ROOT = rpf7_tool.DLC_ROOT
car_bytes = 0
snd_bytes = 0
car_dlcs = 0
car_models = 0
snd_dlcs = 0
batch2_dlcs = {'mrrc','alpina','300vxr','m5g90','m3cst','21BMW330iG20','amgcle27','man63','cv5','waldlc','zagato','durango18','fmdh','14VWPoloGTI','chargenger','ital50'}
batch2_car_bytes = 0

for d in sorted(os.listdir(DLC_ROOT)):
    rpf = os.path.join(DLC_ROOT, d, 'dlc.rpf')
    if not os.path.exists(rpf):
        continue
    sz = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(os.path.join(DLC_ROOT, d)) for f in fs)
    info = rpf7_tool.inspect_dlc(rpf)
    if info['is_sound_pack']:
        snd_dlcs += 1
        snd_bytes += sz
    else:
        car_dlcs += 1
        car_models += len(info['models'])
        car_bytes += sz
        if d in batch2_dlcs:
            batch2_car_bytes += sz

total_bytes = car_bytes + snd_bytes
free_bytes = shutil.disk_usage('D:\\').free
print(f'\n=== Storage Summary ===')
print(f'Car DLCs:   {car_dlcs} packs ({car_models} vehicles) = {car_bytes/1024/1024:.1f} MB ({car_bytes/1024/1024/1024:.2f} GB)')
print(f'  - Batch 1 (13 BBA cars):       {(car_bytes - batch2_car_bytes)/1024/1024:.1f} MB ({(car_bytes - batch2_car_bytes)/1024/1024/1024:.2f} GB)')
print(f'  - Batch 2 (17 new cars):       {batch2_car_bytes/1024/1024:.1f} MB ({batch2_car_bytes/1024/1024/1024:.2f} GB)')
print(f'Sound DLCs: {snd_dlcs} packs              = {snd_bytes/1024/1024:.1f} MB ({snd_bytes/1024/1024/1024:.2f} GB)')
print(f'Grand Total (all car+sound mods): {total_bytes/1024/1024:.1f} MB ({total_bytes/1024/1024/1024:.2f} GB)')
print(f'D:\\ Free Space Remaining:         {free_bytes/1024/1024/1024:.2f} GB')

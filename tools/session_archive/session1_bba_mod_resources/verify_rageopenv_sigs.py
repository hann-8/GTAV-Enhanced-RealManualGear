import re

with open(r'D:\GATVEnhanced\GTAVEnhanced\GTA5_Enhanced.exe', 'rb') as f:
    exe = f.read()

def scan(sig):
    parts = sig.split()
    pat = b''.join(b'.' if p in ('?', '??') else re.escape(bytes([int(p, 16)])) for p in parts)
    matches = [m.start() for m in re.finditer(pat, exe, re.DOTALL)]
    return matches

sigs = {
    'main_rpf_cache_skip': 'e8 ? ? ? ? 48 8d 0d ? ? ? ? 48 8d 15 ? ? ? ? 48 8d 35',
    'CustomDevice_InitialMount': 'e8 ? ? ? ? 48 8d 05 ? ? ? ? 66 c7 44 58 02 00 00 66 89 3d',
    'CustomDevice_OpenArchive': '41 57 41 56 41 55 41 54 56 57 55 53 48 81 ec ? ? ? ? 45 89 cd 45 89 c6 49 89 d7 48 89 ce 8b 05',
    'CustomDevice_GetDevice': '41 57 41 56 41 55 41 54 56 57 55 53 48 81 ec ? ? ? ? 89 d6 49 89 ce',
    'FileRead_OpenBulk1': '41 56 56 57 53 48 81 ec ? ? ? ? 4c 89 c7 66 c7 ? ? ? ? ? 4c 8d 74 24',
    'FileRead_OpenBulk2': '41 57 41 56 56 57 53 48 81 ec 60 02 00 00 48 89 d3 48 89 cf',
}

for name, s in sigs.items():
    ms = scan(s)
    print(f'{name}: {len(ms)} matches {[hex(x) for x in ms[:3]]}')

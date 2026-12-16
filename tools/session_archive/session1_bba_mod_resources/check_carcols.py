import os
import re
import struct
import zlib
import sys

sys.stdout.reconfigure(encoding='utf-8')

DLC_ROOT = r'D:\GATVEnhanced\GTAVEnhanced\mods\update\x64\dlcpacks'

def get_file(rpf_path, target_name):
    with open(rpf_path, 'rb') as f:
        ver, cnt, nlen, enc = struct.unpack('<4I', f.read(16))
        entries = [struct.unpack('<4I', f.read(16)) for _ in range(cnt)]
        names = f.read(nlen)
        for u0, u1, u2, u3 in entries:
            if (u1 >> 8) == 0x7FFFFF:
                continue
            off_n = u0 & 0xFFFF
            nm = names[off_n:names.find(b'\x00', off_n)].decode('ascii', 'ignore')
            if nm.lower() == target_name.lower():
                comp = ((u0 >> 16) & 0xFFFF) | ((u1 & 0xFF) << 16)
                off = (u1 >> 8) * 512
                f.seek(off)
                raw = f.read(comp if comp > 0 else u2)
                if comp > 0:
                    raw = zlib.decompress(raw, -15)
                return raw.decode('utf-8', 'ignore')
    return None

for d in ['ocnauda8l22h', 'rs322', '23x5', 'r820', 'amggt63s', 'xG632019']:
    cc = get_file(os.path.join(DLC_ROOT, d, 'dlc.rpf'), 'carcols.meta')
    if cc:
        print(f'=== {d} carcols.meta (first 40 lines) ===')
        lines = [l for l in cc.splitlines() if l.strip()]
        for l in lines[:35]:
            print('  ' + l)
        # Also print any <id value="..."> where value > 1000
        big = re.findall(r'.{0,60}<id\s+value="(\d{4,})".{0,40}', cc)
        if big:
            print(f'  BIG IDs in {d}: {big[:5]}')

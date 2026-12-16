import os
import re
import sys
import struct
import zlib

sys.stdout.reconfigure(encoding='utf-8')
DLC_ROOT = r'D:\GATVEnhanced\GTAVEnhanced\mods\update\x64\dlcpacks'

def inspect_rpf7(rpf_path):
    all_paths = {}
    with open(rpf_path, 'rb') as f:
        ver, cnt, nlen, enc = struct.unpack('<4I', f.read(16))
        entries = [struct.unpack('<4I', f.read(16)) for _ in range(cnt)]
        names = f.read(nlen)
        def get_name(u0):
            off = u0 & 0xFFFF
            return names[off:names.find(b'\x00', off)].decode('ascii', 'ignore')
        def walk(idx, prefix):
            u0, u1, u2, u3 = entries[idx]
            nm = get_name(u0)
            rel = f"{prefix}/{nm}" if prefix and nm else (nm or prefix)
            if (u1 >> 8) == 0x7FFFFF:
                for ci in range(u2, u2 + u3):
                    walk(ci, rel)
            else:
                comp = ((u0 >> 16) & 0xFFFF) | ((u1 & 0xFF) << 16)
                off = (u1 >> 8) * 512
                all_paths[rel.lower()] = (comp, off, u2, u3)
        walk(0, '')

        def read_text(rel_l):
            if rel_l not in all_paths:
                return ''
            comp, off, u2, u3 = all_paths[rel_l]
            f.seek(off)
            raw = f.read(comp if comp > 0 else u2)
            if comp > 0:
                raw = zlib.decompress(raw, -15)
            return raw.decode('utf-8', 'ignore')

        return all_paths, read_text('content.xml'), read_text('setup2.xml')

for d in sorted(os.listdir(DLC_ROOT)):
    rpf = os.path.join(DLC_ROOT, d, 'dlc.rpf')
    if not os.path.exists(rpf):
        continue
    paths, cxml, sxml = inspect_rpf7(rpf)
    dev_m = re.search(r'<deviceName>\s*([^<]+)\s*</deviceName>', sxml)
    dev = dev_m.group(1).strip() if dev_m else 'NONE'
    items = re.findall(r'<filename>\s*([^<]+)\s*</filename>\s*<fileType>\s*([^<]+)\s*</fileType>', cxml)
    missing = []
    suspicious = []
    for fn, ft in items:
        fn_norm = fn.replace('%PLATFORM%', 'x64').replace('\\', '/')
        # Strip device prefix e.g. dlc_xxx:/
        if ':/' in fn_norm:
            pfx, rel = fn_norm.split(':/', 1)
            if pfx.lower() != dev.lower():
                suspicious.append(f"DEV_MISMATCH({pfx}!={dev}):{fn}")
        else:
            rel = fn_norm
        rel_l = rel.lstrip('/').lower()
        # Note: AUDIO_GAMEDATA/SOUNDDATA strip .rel extension, AUDIO_WAVEPACK is a directory
        if ft in ('AUDIO_GAMEDATA', 'AUDIO_SOUNDDATA'):
            if not any(p.startswith(rel_l) for p in paths):
                missing.append(f"{ft}:{rel}")
        elif ft == 'AUDIO_WAVEPACK':
            if not any(p.startswith(rel_l + '/') for p in paths):
                missing.append(f"{ft}:{rel}")
        else:
            if rel_l not in paths:
                missing.append(f"{ft}:{rel}")
        if ft == 'VEHICLE_LAYOUTS_FILE':
            suspicious.append(f"LAYOUTS:{rel}")
    if missing or suspicious:
        print(f"[WARN] {d:14s} | missing={missing} | suspicious={suspicious}")
    else:
        print(f"[OK]   {d:14s} | {len(items)} dataFiles verified")

import os
import re
import sys
import struct

sys.stdout.reconfigure(encoding='utf-8')

DLC_ROOT = r'D:\GATVEnhanced\GTAVEnhanced\mods\update\x64\dlcpacks'

def read_rpf7_files(rpf_path):
    """Read uncompressed text/xml files from OPEN RPF7."""
    files = {}
    with open(rpf_path, 'rb') as f:
        ver, cnt, nlen, enc = struct.unpack('<4I', f.read(16))
        if ver != 0x52504637 or enc != 0x4E45504F:
            return files
        entries = [struct.unpack('<4I', f.read(16)) for _ in range(cnt)]
        names = f.read(nlen)
        def get_name(u0):
            off = u0 & 0xFFFF
            end = names.find(b'\x00', off)
            return names[off:end].decode('ascii', 'ignore')
        for u0, u1, u2, u3 in entries:
            if (u1 >> 8) == 0x7FFFFF:
                continue
            nm = get_name(u0)
            comp = ((u0 >> 16) & 0xFFFF) | ((u1 & 0xFF) << 16)
            off = (u1 >> 8) * 512
            if nm.lower().endswith(('.xml', '.meta')) and u3 == 0:
                f.seek(off)
                raw = f.read(comp if comp > 0 else u2)
                if comp > 0:
                    import zlib
                    try:
                        raw = zlib.decompress(raw, -15)
                    except Exception:
                        continue
                files[nm] = raw.decode('utf-8', 'ignore')
    return files

kit_ids = {}
all_dups = []
over_1024 = []

for d in sorted(os.listdir(DLC_ROOT)):
    rpf = os.path.join(DLC_ROOT, d, 'dlc.rpf')
    if not os.path.exists(rpf):
        continue
    files = read_rpf7_files(rpf)
    cxml = files.get('content.xml', '')
    sxml = files.get('setup2.xml', '')
    dev_m = re.search(r'<deviceName>\s*([^<]+)\s*</deviceName>', sxml)
    dev = dev_m.group(1) if dev_m else 'NONE'
    has_audio = 'AUDIO_' in cxml or '.dat151' in cxml or '.dat54' in cxml
    cc = files.get('carcols.meta', '')
    ids = re.findall(r'<id\s+value="(\d+)"\s*/>', cc)
    for kid in ids:
        ik = int(kid)
        if ik > 1024:
            over_1024.append((d, ik))
        if ik in kit_ids:
            all_dups.append((ik, kit_ids[ik], d))
        else:
            kit_ids[ik] = d
    # Check if vehicles.meta has valid XML
    vm = files.get('vehicles.meta', '')
    print(f"{d:14s} | dev={dev:22s} | files={len(files):2d} | audio={str(has_audio):5s} | kitIDs={ids}")

print("\n=== ModKit IDs > 1024 ===", over_1024)
print("=== Duplicate ModKit IDs ===", all_dups)

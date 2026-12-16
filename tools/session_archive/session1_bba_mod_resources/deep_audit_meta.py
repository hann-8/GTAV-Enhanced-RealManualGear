import os
import re
import sys
import struct
import zlib
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding='utf-8')

DLC_ROOT = r'D:\GATVEnhanced\GTAVEnhanced\mods\update\x64\dlcpacks'

def read_all_text_files(rpf_path):
    files = {}
    with open(rpf_path, 'rb') as f:
        ver, cnt, nlen, enc = struct.unpack('<4I', f.read(16))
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
                    try:
                        raw = zlib.decompress(raw, -15)
                    except Exception:
                        continue
                files[nm] = raw.decode('utf-8', 'ignore')
    return files

for d in sorted(os.listdir(DLC_ROOT)):
    rpf = os.path.join(DLC_ROOT, d, 'dlc.rpf')
    if not os.path.exists(rpf):
        continue
    files = read_all_text_files(rpf)
    for fn, txt in files.items():
        try:
            ET.fromstring(txt.lstrip('\ufeff'))
        except Exception as e:
            print(f"[XML ERR] {d}/{fn}: {e}")
    # Check carcols kits and sirens
    cc = files.get('carcols.meta', '')
    if cc:
        kits = re.findall(r'<kitName>([^<]+)</kitName>.*?<id\s+value="(\d+)"', cc, re.S)
        sirens = re.findall(r'<Sirens>.*?</Sirens>', cc, re.S)
        if kits:
            print(f"[KITS] {d:14s}: {kits}")
        if sirens:
            sids = re.findall(r'<id\s+value="(\d+)"', sirens[0])
            print(f"[SIRENS] {d:14s}: {sids}")
    # Check setup2.xml nameHash & deviceName
    sxml = files.get('setup2.xml', '')
    cxml = files.get('content.xml', '')
    if d in ('ocnauda8l22h', 'rs322', 'aq70bmws58'):
        print(f"--- {d} content.xml ---")
        print(cxml[:600])

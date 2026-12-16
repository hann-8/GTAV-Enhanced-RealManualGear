import struct
import xml.etree.ElementTree as ET

path = r'D:\GATVEnhanced\GTAVEnhanced\newmods\dlcpacks\s63b44\dlc.rpf'
with open(path, 'rb') as f:
    ver, count, name_len, enc = struct.unpack('<4I', f.read(16))
    entries = f.read(count * 16)
    names = f.read(name_len)
    print(f'Header: ver={hex(ver)} count={count} name_len={name_len} enc={hex(enc)}')
    for i in range(count):
        e = entries[i*16:(i+1)*16]
        u0, u1, u2, u3 = struct.unpack('<4I', e)
        b0, b1 = struct.unpack('<QQ', e)
        name_off = b0 & 0xFFFF
        nm = names[name_off:names.find(b'\x00', name_off)].decode('ascii', 'ignore')
        print(f'{i:2d}: {nm:28s} u0={u0:#010x} u1={u1:#010x} u2={u2:#010x} u3={u3:#010x}')

print('\n=== Compare Vanilla Enhanced vs F7YO gameconfig pools ===')
vgc = r'D:\GATVEnhanced\_diag\van_gc\common\data\gameconfig.xml'
fgc = r'D:\GATVEnhanced\GTAVEnhanced\newmods\common\data\gameconfig.xml'

def get_pools(fp):
    tree = ET.parse(fp)
    res = {}
    for item in tree.findall('.//Item[@type="CGameConfig__CPoolSize"]'):
        pn = item.find('PoolName')
        ps = item.find('PoolSize')
        if pn is not None and ps is not None:
            res[pn.text.strip()] = ps.attrib.get('value', '')
    return res

vp = get_pools(vgc)
fp = get_pools(fgc)
print(f'Vanilla pools: {len(vp)}, F7YO pools: {len(fp)}')
only_in_van = sorted(set(vp) - set(fp))
print(f'Pools ONLY in Vanilla Enhanced ({len(only_in_van)}): {only_in_van[:25]}')
bigger_in_f7 = [(k, vp[k], fp[k]) for k in sorted(set(vp) & set(fp)) if fp[k].isdigit() and vp[k].isdigit() and int(fp[k]) > int(vp[k])]
print(f'Pools increased in F7YO ({len(bigger_in_f7)}):')
for k, v1, v2 in bigger_in_f7[:25]:
    print(f'  {k:35s}: {v1} -> {v2}')

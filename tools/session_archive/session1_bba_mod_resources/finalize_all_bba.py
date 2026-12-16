import os
import re
import sys
import struct
import shutil
import zlib

sys.stdout.reconfigure(encoding='utf-8')

GTA_DIR = r'D:\GATVEnhanced\GTAVEnhanced'
DLC_ROOT = os.path.join(GTA_DIR, 'mods', 'update', 'x64', 'dlcpacks')

# 1. Disable vehicle preview hooks in menyooConfig.ini (fixes DX12 Enhanced Menyoo.asi crash in spawner/favorites!)
mcfg_path = os.path.join(GTA_DIR, 'menyooStuff', 'menyooConfig.ini')
mcfg = open(mcfg_path, 'r', encoding='utf-8', errors='ignore').read()
mcfg = re.sub(r'vehicle_spawner_enable_previews\s*=\s*true', 'vehicle_spawner_enable_previews = false', mcfg, flags=re.I)
mcfg = re.sub(r'ShowModelPreviews\s*=\s*true', 'ShowModelPreviews = false', mcfg, flags=re.I)
open(mcfg_path, 'w', encoding='utf-8', newline='\r\n').write(mcfg)
print("[1/4] Disabled Menyoo DX12 model previews in menyooConfig.ini")

# Helper: extract all files from OPEN RPF7 (our own clean uncompressed RPF7) and rebuild cleanly
def extract_rpf7_open(rpf_path, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    with open(rpf_path, 'rb') as f:
        ver, cnt, nlen, enc = struct.unpack('<4I', f.read(16))
        assert ver == 0x52504637 and enc == 0x4E45504F
        entries = [struct.unpack('<4I', f.read(16)) for _ in range(cnt)]
        names = f.read(nlen)
        def get_name(u0):
            off = u0 & 0xFFFF
            return names[off:names.find(b'\x00', off)].decode('ascii')

        def walk(idx, cur_path):
            u0, u1, u2, u3 = entries[idx]
            nm = get_name(u0)
            p = os.path.join(cur_path, nm) if nm else cur_path
            if (u1 >> 8) == 0x7FFFFF:
                os.makedirs(p, exist_ok=True)
                for ci in range(u2, u2 + u3):
                    walk(ci, p)
            else:
                comp = ((u0 >> 16) & 0xFFFF) | ((u1 & 0xFF) << 16)
                off = (u1 >> 8) * 512
                f.seek(off)
                raw = f.read(comp if comp > 0 else u2)
                if comp > 0:
                    raw = zlib.decompress(raw, -15)
                open(p, 'wb').write(raw)
        walk(0, out_dir)

def build_rpf7_open_uncompressed(src_dir, out_rpf):
    def scan_dir(path, name=''):
        node = {'name': name, 'is_dir': True, 'path': path, 'children': []}
        for ent in sorted(os.listdir(path), key=lambda x: x.lower()):
            full = os.path.join(path, ent)
            if os.path.isdir(full):
                node['children'].append(scan_dir(full, ent))
            else:
                node['children'].append({'name': ent, 'is_dir': False, 'path': full, 'size': os.path.getsize(full)})
        return node
    root = scan_dir(src_dir, '')
    flat = [root]
    q = [root]
    while q:
        cur = q.pop(0)
        if cur['is_dir']:
            cur['first_child'] = len(flat)
            cur['child_count'] = len(cur['children'])
            for ch in cur['children']:
                flat.append(ch)
                if ch['is_dir']:
                    q.append(ch)
    name_offsets = {}
    names_buf = bytearray()
    for node in flat:
        nm = node['name']
        if nm not in name_offsets:
            name_offsets[nm] = len(names_buf)
            names_buf.extend(nm.encode('ascii') + b'\x00')
    while len(names_buf) % 16 != 0:
        names_buf.append(0)
    entry_count = len(flat)
    names_len = len(names_buf)
    cur_offset = ((16 + entry_count * 16 + names_len + 2047) // 2048) * 2048
    for node in flat:
        if not node['is_dir']:
            node['offset'] = cur_offset
            cur_offset += ((max(node['size'], 1) + 2047) // 2048) * 2048
    entries_buf = bytearray()
    for node in flat:
        noff = name_offsets[node['name']]
        if node['is_dir']:
            entries_buf.extend(struct.pack('<4I', noff, 0x7FFFFF00, node['first_child'], node['child_count']))
        else:
            sec = node['offset'] // 512
            entries_buf.extend(struct.pack('<4I', noff, sec << 8, node['size'], 0))
    tmp = out_rpf + '.new'
    with open(tmp, 'wb') as f:
        f.write(struct.pack('<4I', 0x52504637, entry_count, names_len, 0x4E45504F))
        f.write(entries_buf)
        f.write(names_buf)
        for node in flat:
            if not node['is_dir']:
                pad = node['offset'] - f.tell()
                if pad > 0:
                    f.write(b'\x00' * pad)
                with open(node['path'], 'rb') as sf:
                    shutil.copyfileobj(sf, f, 1024 * 1024)
        rem = f.tell() % 512
        if rem:
            f.write(b'\x00' * (512 - rem))
    os.replace(tmp, out_rpf)

# 2. Patch rs322 (ModKit 3221 -> 882) and ocnauda8l22h (0_default_modkit -> 883_ocnauda8l22h_modkit)
tmp_work = r'D:\GATVEnhanced\_kitfix'
if os.path.exists(tmp_work):
    shutil.rmtree(tmp_work)

# Fix rs322
rs_rpf = os.path.join(DLC_ROOT, 'rs322', 'dlc.rpf')
rs_dir = os.path.join(tmp_work, 'rs322')
extract_rpf7_open(rs_rpf, rs_dir)
for r, _, fs in os.walk(rs_dir):
    for fn in fs:
        if fn.lower() in ('carcols.meta', 'carvariations.meta'):
            fp = os.path.join(r, fn)
            t = open(fp, 'r', encoding='utf-8', errors='ignore').read()
            t = t.replace('3221_rs322_modkit', '882_rs322_modkit')
            t = re.sub(r'<id\s+value="3221"\s*/>', '<id value="882" />', t)
            open(fp, 'w', encoding='utf-8', newline='\n').write(t)
build_rpf7_open_uncompressed(rs_dir, rs_rpf)
print("[2a/4] Patched rs322 ModKit ID 3221 -> 882")

# Fix ocnauda8l22h (don't overwrite 0_default_modkit!)
a8_rpf = os.path.join(DLC_ROOT, 'ocnauda8l22h', 'dlc.rpf')
a8_dir = os.path.join(tmp_work, 'ocnauda8l22h')
extract_rpf7_open(a8_rpf, a8_dir)
for r, _, fs in os.walk(a8_dir):
    for fn in fs:
        if fn.lower() == 'carcols.meta':
            fp = os.path.join(r, fn)
            t = open(fp, 'r', encoding='utf-8', errors='ignore').read()
            t = t.replace('<kitName>0_default_modkit</kitName>', '<kitName>883_ocnauda8l22h_modkit</kitName>')
            t = re.sub(r'<kitName>883_ocnauda8l22h_modkit</kitName>\s*<id\s+value="0"\s*/>',
                       '<kitName>883_ocnauda8l22h_modkit</kitName>\n      <id value="883" />', t)
            open(fp, 'w', encoding='utf-8', newline='\n').write(t)
        elif fn.lower() == 'carvariations.meta':
            fp = os.path.join(r, fn)
            t = open(fp, 'r', encoding='utf-8', errors='ignore').read()
            t = t.replace('<Item>0_default_modkit</Item>', '<Item>883_ocnauda8l22h_modkit</Item>')
            open(fp, 'w', encoding='utf-8', newline='\n').write(t)
build_rpf7_open_uncompressed(a8_dir, a8_rpf)
print("[2b/4] Patched ocnauda8l22h ModKit 0_default_modkit -> 883_ocnauda8l22h_modkit")

shutil.rmtree(tmp_work, ignore_errors=True)

# 3. Restore all 23 custom entries (8 sound packs + 15 BBA cars) in dlclist.xml
data_dir = os.path.join(GTA_DIR, 'newmods', 'common', 'data')
shutil.copy2(os.path.join(data_dir, 'dlclist_all23.xml.bak'), os.path.join(data_dir, 'dlclist.xml'))
print("[3/4] Restored all 23 entries (8 sounds + 15 BBA cars) in dlclist.xml (using native Enhanced gameconfig)")

# 4. Turn off verbose logging in RageOpenV.ini (fast startup)
open(os.path.join(GTA_DIR, 'RageOpenV.ini'), 'w', encoding='ascii').write('[config]\nconsole=false\n[log]\ndevice=false\ninfo=false\nmods=false\nrpf=false\n')
for lf in ['RageOpenV.log']:
    p = os.path.join(GTA_DIR, lf)
    if os.path.exists(p):
        os.remove(p)
print("[4/4] Disabled verbose RageOpenV logging.")

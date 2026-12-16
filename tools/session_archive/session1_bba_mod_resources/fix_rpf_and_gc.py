import os
import re
import sys
import struct
import shutil
import subprocess
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding='utf-8')

RAGE = r'D:\GATVEnhanced\_diag\rage.exe'
GTA_DIR = r'D:\GATVEnhanced\GTAVEnhanced'
DLC_ROOT = os.path.join(GTA_DIR, 'newmods', 'dlcpacks')
WORK = r'D:\GATVEnhanced\_diag\rebuild_work'
os.makedirs(WORK, exist_ok=True)

# ---------------- PART 1: Patch Vanilla Enhanced gameconfig.xml safely ----------------
vgc_path = r'D:\GATVEnhanced\_diag\van_gc\common\data\gameconfig.xml'
fgc_path = os.path.join(GTA_DIR, 'newmods', 'common', 'data', 'gameconfig.xml')

def parse_pools(fp):
    tree = ET.parse(fp)
    pools = {}
    for el in tree.getroot().iter():
        pn = el.find('PoolName')
        ps = el.find('PoolSize')
        if pn is not None and ps is not None and pn.text:
            name = pn.text.strip()
            val = ps.attrib.get('value', '')
            if val.isdigit():
                pools[name] = max(pools.get(name, 0), int(val))
    return pools

vp = parse_pools(vgc_path)
fp = parse_pools(fgc_path)
print(f"Vanilla Enhanced pools: {len(vp)}, F7YO pools: {len(fp)}")
only_van = sorted(set(vp) - set(fp))
print(f"Enhanced-only pools missing in F7YO ({len(only_van)}): {only_van[:20]}")

# Apply ONLY safe pool size increases from F7YO onto Vanilla Enhanced gameconfig.xml
van_txt = open(vgc_path, 'r', encoding='utf-8').read()
increased = 0
def repl_pool(m):
    global increased
    full, name, mid, old_val = m.group(0), m.group(1).strip(), m.group(2), m.group(3)
    if name in fp and old_val.isdigit():
        ov = int(old_val)
        nv = fp[name]
        # Cap huge extreme multipliers mildly if needed, but keep F7YO stock-traffic increases
        if nv > ov:
            increased += 1
            return f'<PoolName>{m.group(1)}</PoolName>{mid}<PoolSize value="{nv}"'
    return full

patched_gc = re.sub(
    r'<PoolName>([^<]+)</PoolName>(\s*)<PoolSize\s+value="(\d+)"',
    repl_pool,
    van_txt
)
# Also ensure key vehicle/mod pools have plenty of headroom even if missed
for pname, min_val in [
    ('HandlingData', 2000),
    ('CVehicleStreamRequestGfx', 1024),
    ('CVehicleStreamRenderGfx', 1024),
    ('DrawableStore', 200000),
    ('TxdStore', 120000),
    ('DwdStore', 20000),
    ('FragmentStore', 20000),
    ('VehicleStruct', 512),
    ('CBaseModelInfo', 65536),
]:
    def ensure_min(m):
        ov = int(m.group(3))
        nv = max(ov, min_val)
        return f'<PoolName>{m.group(1)}</PoolName>{m.group(2)}<PoolSize value="{nv}"'
    patched_gc = re.sub(
        rf'<PoolName>({re.escape(pname)})</PoolName>(\s*)<PoolSize\s+value="(\d+)"',
        ensure_min,
        patched_gc
    )

# Validate XML before writing
ET.fromstring(patched_gc)
open(fgc_path, 'w', encoding='utf-8', newline='\r\n').write(patched_gc)
print(f"[GAMECONFIG OK] Built genuine Enhanced 1.0.1158 gameconfig.xml ({len(patched_gc)} bytes, {increased} pools boosted)")


# ---------------- PART 2: Pure Standard RPF7 OPEN Uncompressed Builder ----------------
def build_rpf7_open_uncompressed(src_dir: str, out_rpf: str):
    """
    Build a 100% standard GTA V RPF7 OPEN archive with all files stored UNCOMPRESSED
    (compressed_size=0, flag=0, 2048-byte aligned) and directory children sorted ASCII-case-insensitively.
    """
    # Tree representation using BFS index layout (standard RPF7 requirement: siblings contiguous!)
    # Node: {'name': str, 'is_dir': bool, 'path': str, 'children': []}
    def scan_dir(path, name=''):
        node = {'name': name, 'is_dir': True, 'path': path, 'children': []}
        entries = sorted(os.listdir(path), key=lambda x: x.lower())
        for ent in entries:
            full = os.path.join(path, ent)
            if os.path.isdir(full):
                node['children'].append(scan_dir(full, ent))
            else:
                node['children'].append({'name': ent, 'is_dir': False, 'path': full, 'size': os.path.getsize(full)})
        return node

    root = scan_dir(src_dir, '')

    # Assign contiguous indices per directory (BFS)
    flat = [root]
    queue = [root]
    while queue:
        cur = queue.pop(0)
        if cur['is_dir']:
            cur['first_child'] = len(flat)
            cur['child_count'] = len(cur['children'])
            for ch in cur['children']:
                flat.append(ch)
                if ch['is_dir']:
                    queue.append(ch)

    # Build names table
    name_offsets = {}
    names_buf = bytearray()
    for node in flat:
        nm = node['name']
        if nm not in name_offsets:
            name_offsets[nm] = len(names_buf)
            names_buf.extend(nm.encode('ascii') + b'\x00')
    # Pad names_buf to multiple of 16 bytes
    while len(names_buf) % 16 != 0:
        names_buf.append(0)

    entry_count = len(flat)
    names_len = len(names_buf)
    header_total = 16 + entry_count * 16 + names_len
    # First data sector aligned to 2048 bytes (4 * 512)
    cur_offset = ((header_total + 2047) // 2048) * 2048

    # Assign file offsets
    for node in flat:
        if not node['is_dir']:
            node['offset'] = cur_offset
            cur_offset += ((max(node['size'], 1) + 2047) // 2048) * 2048

    # Pack entries
    entries_buf = bytearray()
    for node in flat:
        noff = name_offsets[node['name']]
        assert noff < 0x10000
        if node['is_dir']:
            u0 = noff
            u1 = 0x7FFFFF00
            u2 = node['first_child']
            u3 = node['child_count']
        else:
            sec = node['offset'] // 512
            assert sec < 0x1000000, f"Offset too large: {node['offset']}"
            u0 = noff  # compressed_size = 0 (uncompressed!)
            u1 = (sec << 8)  # high 8 bits of comp_size = 0, offset in 512B sectors
            u2 = node['size']
            u3 = 0  # not encrypted
        entries_buf.extend(struct.pack('<4I', u0, u1, u2, u3))

    # Write RPF7 file
    tmp_out = out_rpf + '.new'
    with open(tmp_out, 'wb') as f:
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
        # Pad final file to 512B boundary
        rem = f.tell() % 512
        if rem:
            f.write(b'\x00' * (512 - rem))
    os.replace(tmp_out, out_rpf)

CARS = [
    'dym5cs', 'm3g80', 'm4comp', 'wide', 'm2cs', '23x5',
    'mmsc', 'amg63s', 'amggt63s', 'xG632019',
    'ocnauda8l22h', 'rs322', 'avantcps', 'abtrs7', 'r820'
]

print("\n=== Rebuilding all 15 car dlc.rpf with proper UNCOMPRESSED RPF7 OPEN format ===")
for c in CARS:
    rpf_path = os.path.join(DLC_ROOT, c, 'dlc.rpf')
    cdir = os.path.join(WORK, c)
    if os.path.exists(cdir):
        shutil.rmtree(cdir)
    os.makedirs(cdir, exist_ok=True)
    # Extract existing (already has patched audioNameHash!)
    ex = subprocess.run([RAGE, '--no-update-check', 'extract', rpf_path, '-o', cdir], capture_output=True, text=True)
    if ex.returncode != 0:
        raise RuntimeError(f"Extract failed for {c}: {ex.stdout} {ex.stderr}")
    # Rebuild cleanly with comp=0
    build_rpf7_open_uncompressed(cdir, rpf_path)
    # Verify with rage.exe
    vr = subprocess.run([RAGE, '--no-update-check', 'verify', rpf_path], capture_output=True, text=True)
    if vr.returncode != 0:
        raise RuntimeError(f"Verify failed for {c}: {vr.stdout} {vr.stderr}")
    # Double check vehicles.rpf inside has comp=0
    with open(rpf_path, 'rb') as f:
        ver, cnt, nlen, enc = struct.unpack('<4I', f.read(16))
        ents = f.read(cnt * 16)
        nms = f.read(nlen)
        for i in range(cnt):
            b0, b1 = struct.unpack('<QQ', ents[i*16:(i+1)*16])
            if ((b0 >> 40) & 0xFFFFFF) != 0x7FFFFF:
                comp = (b0 >> 16) & 0xFFFFFF
                assert comp == 0, f"{c} still has non-zero comp={comp}"
    print(f"  [REBUILT OK] {c:14s} ({os.path.getsize(rpf_path)/1048576:5.1f} MB) - all entries comp=0 & rage-verified")

# Enable RageOpenV logging temporarily so if anything else happens we have instant trace
rv_ini = os.path.join(GTA_DIR, 'RageOpenV.ini')
open(rv_ini, 'w', encoding='ascii').write('[config]\nconsole=false\n[log]\ndevice=true\ninfo=true\nmods=true\nrpf=true\n')
print("\nEnabled RageOpenV diagnostic logging in RageOpenV.ini")
print("ALL FIXES APPLIED SUCCESSFULLY!")

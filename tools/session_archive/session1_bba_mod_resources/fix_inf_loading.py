import os
import re
import sys
import struct
import shutil
import zlib
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding='utf-8')

GTA_DIR = r'D:\GATVEnhanced\GTAVEnhanced'
DLC_ROOT = os.path.join(GTA_DIR, 'mods', 'update', 'x64', 'dlcpacks')

def extract_rpf7_open(rpf_path, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    with open(rpf_path, 'rb') as f:
        ver, cnt, nlen, enc = struct.unpack('<4I', f.read(16))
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

tmp = r'D:\GATVEnhanced\_fix_inf'
if os.path.exists(tmp):
    shutil.rmtree(tmp)

# 1. Clean ocnauda8l22h content.xml
a8_rpf = os.path.join(DLC_ROOT, 'ocnauda8l22h', 'dlc.rpf')
a8_dir = os.path.join(tmp, 'ocnauda8l22h')
extract_rpf7_open(a8_rpf, a8_dir)
a8_cxml = """<?xml version="1.0" encoding="UTF-8"?>
<CDataFileMgr__ContentsOfDataFileXml>
  <disabledFiles />
  <includedXmlFiles />
  <includedDataFiles />
  <dataFiles>
    <Item>
      <filename>dlc_ocnauda8l22h:/data/vehicles.meta</filename>
      <fileType>VEHICLE_METADATA_FILE</fileType>
      <overlay value="false" />
      <disabled value="true" />
      <persistent value="false" />
    </Item>
    <Item>
      <filename>dlc_ocnauda8l22h:/data/carcols.meta</filename>
      <fileType>CARCOLS_FILE</fileType>
      <overlay value="false" />
      <disabled value="true" />
      <persistent value="false" />
    </Item>
    <Item>
      <filename>dlc_ocnauda8l22h:/data/carvariations.meta</filename>
      <fileType>VEHICLE_VARIATION_FILE</fileType>
      <overlay value="false" />
      <disabled value="true" />
      <persistent value="false" />
    </Item>
    <Item>
      <filename>dlc_ocnauda8l22h:/data/dlctext.meta</filename>
      <fileType>TEXTFILE_METAFILE</fileType>
      <overlay value="false" />
      <disabled value="true" />
      <persistent value="false" />
    </Item>
    <Item>
      <filename>dlc_ocnauda8l22h:/data/handling.meta</filename>
      <fileType>HANDLING_FILE</fileType>
      <overlay value="false" />
      <disabled value="true" />
      <persistent value="false" />
    </Item>
    <Item>
      <filename>dlc_ocnauda8l22h:/%PLATFORM%/vehicles.rpf</filename>
      <fileType>RPF_FILE</fileType>
      <overlay value="false" />
      <disabled value="true" />
      <persistent value="true" />
    </Item>
    <Item>
      <filename>dlc_ocnauda8l22h:/%PLATFORM%/vehiclemods/vehicle_mods.rpf</filename>
      <fileType>RPF_FILE</fileType>
      <overlay value="false" />
      <disabled value="true" />
      <persistent value="true" />
    </Item>
  </dataFiles>
  <contentChangeSets>
    <Item>
      <changeSetName>ocnauda8l22h_AUTOGEN</changeSetName>
      <filesToDisable />
      <filesToEnable>
        <Item>dlc_ocnauda8l22h:/data/handling.meta</Item>
        <Item>dlc_ocnauda8l22h:/data/vehicles.meta</Item>
        <Item>dlc_ocnauda8l22h:/data/carcols.meta</Item>
        <Item>dlc_ocnauda8l22h:/data/carvariations.meta</Item>
        <Item>dlc_ocnauda8l22h:/data/dlctext.meta</Item>
        <Item>dlc_ocnauda8l22h:/%PLATFORM%/vehicles.rpf</Item>
        <Item>dlc_ocnauda8l22h:/%PLATFORM%/vehiclemods/vehicle_mods.rpf</Item>
      </filesToEnable>
      <txdToLoad />
      <txdToUnload />
      <residentResources />
      <unregisterResources />
    </Item>
  </contentChangeSets>
  <patchFiles />
</CDataFileMgr__ContentsOfDataFileXml>
"""
ET.fromstring(a8_cxml)
open(os.path.join(a8_dir, 'content.xml'), 'w', encoding='utf-8', newline='\r\n').write(a8_cxml)
build_rpf7_open_uncompressed(a8_dir, a8_rpf)
print("[OK] Cleaned ocnauda8l22h/content.xml")

# 2. Clean xG632019 content.xml
g63_rpf = os.path.join(DLC_ROOT, 'xG632019', 'dlc.rpf')
g63_dir = os.path.join(tmp, 'xG632019')
extract_rpf7_open(g63_rpf, g63_dir)
g63_cxml = """<?xml version="1.0" encoding="UTF-8"?>
<CDataFileMgr__ContentsOfDataFileXml>
  <disabledFiles />
  <includedXmlFiles />
  <includedDataFiles />
  <dataFiles>
    <Item>
      <filename>dlc_XG632019:/data/vehicles.meta</filename>
      <fileType>VEHICLE_METADATA_FILE</fileType>
      <overlay value="false" />
      <disabled value="true" />
      <persistent value="false" />
    </Item>
    <Item>
      <filename>dlc_XG632019:/data/carvariations.meta</filename>
      <fileType>VEHICLE_VARIATION_FILE</fileType>
      <overlay value="false" />
      <disabled value="true" />
      <persistent value="false" />
    </Item>
    <Item>
      <filename>dlc_XG632019:/data/dlctext.meta</filename>
      <fileType>TEXTFILE_METAFILE</fileType>
      <overlay value="false" />
      <disabled value="true" />
      <persistent value="false" />
    </Item>
    <Item>
      <filename>dlc_XG632019:/data/handling.meta</filename>
      <fileType>HANDLING_FILE</fileType>
      <overlay value="false" />
      <disabled value="true" />
      <persistent value="false" />
    </Item>
    <Item>
      <filename>dlc_XG632019:/%PLATFORM%/vehicles.rpf</filename>
      <fileType>RPF_FILE</fileType>
      <overlay value="false" />
      <disabled value="true" />
      <persistent value="true" />
    </Item>
    <Item>
      <filename>dlc_XG632019:/%PLATFORM%/vehiclemods/tuning_mods.rpf</filename>
      <fileType>RPF_FILE</fileType>
      <overlay value="false" />
      <disabled value="true" />
      <persistent value="true" />
    </Item>
  </dataFiles>
  <contentChangeSets>
    <Item>
      <changeSetName>XG632019_AUTOGEN</changeSetName>
      <filesToDisable />
      <filesToEnable>
        <Item>dlc_XG632019:/data/handling.meta</Item>
        <Item>dlc_XG632019:/data/vehicles.meta</Item>
        <Item>dlc_XG632019:/data/carvariations.meta</Item>
        <Item>dlc_XG632019:/data/dlctext.meta</Item>
        <Item>dlc_XG632019:/%PLATFORM%/vehicles.rpf</Item>
        <Item>dlc_XG632019:/%PLATFORM%/vehiclemods/tuning_mods.rpf</Item>
      </filesToEnable>
      <txdToLoad />
      <txdToUnload />
      <residentResources />
      <unregisterResources />
    </Item>
  </contentChangeSets>
  <patchFiles />
</CDataFileMgr__ContentsOfDataFileXml>
"""
ET.fromstring(g63_cxml)
open(os.path.join(g63_dir, 'content.xml'), 'w', encoding='utf-8', newline='\r\n').write(g63_cxml)
build_rpf7_open_uncompressed(g63_dir, g63_rpf)
print("[OK] Cleaned xG632019/content.xml")

shutil.rmtree(tmp, ignore_errors=True)

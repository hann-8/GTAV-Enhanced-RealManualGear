#!/usr/bin/env python3
"""
RPF7 OPEN & Gen9 Verification Toolkit for GTA V Enhanced Add-On Car Modding.

Subcommands:
  check <dlc.rpf>                             Inspect RSC7 Gen9/Gen8 versions, content.xml paths, ModKit IDs, and vehicles.meta.
  install <src_dlc.rpf> <dlc_name> <audio>    Losslessly patch <audioNameHash>, fix unsafe ModKit IDs, and install to mods/update/x64/dlcpacks.
  audit-all                                   Audit all installed dlcpacks, dlclist.xml, gameconfig.xml, and Menyoo AddedVehicleModels.xml.
  joaat <model_name>                          Compute GTA V Jenkins One-at-a-Time hex hash for Menyoo AddedVehicleModels.xml.
"""

import hashlib
import os
import re
import shutil
import struct
import sys
import tempfile
import xml.etree.ElementTree as ET
import zlib

sys.stdout.reconfigure(encoding='utf-8')

GTA_DIR = r'D:\GATVEnhanced\GTAVEnhanced'
DLC_ROOT = os.path.join(GTA_DIR, 'mods', 'update', 'x64', 'dlcpacks')
DLCLIST_PATH = os.path.join(GTA_DIR, 'newmods', 'common', 'data', 'dlclist.xml')
GAMECONFIG_PATH = os.path.join(GTA_DIR, 'newmods', 'common', 'data', 'gameconfig.xml')
MENYOO_AVM_PATH = os.path.join(GTA_DIR, 'menyooStuff', 'AddedVehicleModels.xml')


def joaat(s: str) -> int:
    h = 0
    for c in s.lower().encode('ascii'):
        h = (h + c) & 0xFFFFFFFF
        h = (h + ((h << 10) & 0xFFFFFFFF)) & 0xFFFFFFFF
        h = (h ^ (h >> 6)) & 0xFFFFFFFF
    h = (h + ((h << 3) & 0xFFFFFFFF)) & 0xFFFFFFFF
    h = (h ^ (h >> 11)) & 0xFFFFFFFF
    h = (h + ((h << 15) & 0xFFFFFFFF)) & 0xFFFFFFFF
    return h


def read_rpf7_open_entries(f):
    ver, cnt, nlen, enc = struct.unpack('<4I', f.read(16))
    if ver != 0x52504637 or enc != 0x4E45504F:
        raise ValueError(f'Not an OPEN RPF7 archive (ver={hex(ver)}, enc={hex(enc)})')
    entries = [struct.unpack('<4I', f.read(16)) for _ in range(cnt)]
    names = f.read(nlen)

    def get_name(u0):
        off = u0 & 0xFFFF
        end = names.find(b'\x00', off)
        return names[off:end].decode('ascii', 'ignore')

    return entries, get_name


def extract_rpf7_open(rpf_path: str, out_dir: str):
    os.makedirs(out_dir, exist_ok=True)
    with open(rpf_path, 'rb') as f:
        entries, get_name = read_rpf7_open_entries(f)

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
                with open(p, 'wb') as out_f:
                    out_f.write(raw)

        walk(0, out_dir)


def build_rpf7_open_uncompressed(src_dir: str, out_rpf: str):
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
        assert noff < 0x10000
        if node['is_dir']:
            entries_buf.extend(struct.pack('<4I', noff, 0x7FFFFF00, node['first_child'], node['child_count']))
        else:
            sec = node['offset'] // 512
            assert sec < 0x1000000
            entries_buf.extend(struct.pack('<4I', noff, sec << 8, node['size'], 0))

    os.makedirs(os.path.dirname(os.path.abspath(out_rpf)), exist_ok=True)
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


def inspect_dlc(rpf_path: str):
    info = {
        'rsc7_versions': set(),
        'models': [],
        'audios': [],
        'kit_ids': [],
        'has_default_kit_override': False,
        'missing_files': [],
        'is_sound_pack': False,
        'compressed_nested_rpf': False,
        'errors': [],
    }
    all_paths = {}
    with open(rpf_path, 'rb') as f:
        entries, get_name = read_rpf7_open_entries(f)

        def walk(idx, prefix):
            u0, u1, u2, u3 = entries[idx]
            nm = get_name(u0)
            rel = f'{prefix}/{nm}' if prefix and nm else (nm or prefix)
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

        for rel_l, (comp, off, u2, u3) in all_paths.items():
            if rel_l.endswith('.rpf'):
                if comp > 0:
                    info['compressed_nested_rpf'] = True
                else:
                    f.seek(off)
                    sver, scnt, snlen, senc = struct.unpack('<4I', f.read(16))
                    if sver == 0x52504637 and senc == 0x4E45504F:
                        sents = [struct.unpack('<4I', f.read(16)) for _ in range(scnt)]
                        snms = f.read(snlen)
                        for su0, su1, su2, su3 in sents:
                            if (su1 >> 8) == 0x7FFFFF:
                                continue
                            sn = snms[su0 & 0xFFFF:snms.find(b'\x00', su0 & 0xFFFF)].decode('ascii', 'ignore').lower()
                            if (su1 & 0x80000000) and (sn.endswith('.yft') or sn.endswith('.ytd')):
                                rsc_ver = (((su2 >> 28) & 0xF) << 4) | ((su3 >> 28) & 0xF)
                                info['rsc7_versions'].add((os.path.splitext(sn)[1], rsc_ver))
            elif rel_l.endswith('vehicles.meta'):
                txt = read_text(rel_l)
                info['models'] += re.findall(r'<modelName>\s*([^<\s]+)\s*</modelName>', txt)
                info['audios'] += re.findall(r'<audioNameHash>\s*([^<]*)\s*</audioNameHash>', txt)
            elif rel_l.endswith('carcols.meta'):
                txt = read_text(rel_l)
                kits_blk = '\n'.join(re.findall(r'<Kits>.*?</Kits>', txt, re.S))
                info['kit_ids'] += [int(x) for x in re.findall(r'<id\s+value="(\d+)"', kits_blk)]
                if '<kitName>0_default_modkit</kitName>' in kits_blk:
                    info['has_default_kit_override'] = True

        cxml = read_text('content.xml')
        if 'AUDIO_' in cxml:
            info['is_sound_pack'] = True
        for fn, ft in re.findall(r'<filename>\s*([^<]+)\s*</filename>\s*<fileType>\s*([^<]+)\s*</fileType>', cxml):
            fn_norm = fn.replace('%PLATFORM%', 'x64').replace('\\', '/')
            rel = fn_norm.split(':/', 1)[1] if ':/' in fn_norm else fn_norm
            rel_l = rel.lstrip('/').lower()
            if ft in ('AUDIO_GAMEDATA', 'AUDIO_SOUNDDATA'):
                if not any(p.startswith(rel_l) for p in all_paths):
                    info['missing_files'].append(f'{ft}:{rel}')
            elif ft == 'AUDIO_WAVEPACK':
                if not any(p.startswith(rel_l + '/') for p in all_paths):
                    info['missing_files'].append(f'{ft}:{rel}')
            else:
                if rel_l not in all_paths:
                    info['missing_files'].append(f'{ft}:{rel}')

    return info


def cmd_check(rpf_path: str):
    info = inspect_dlc(rpf_path)
    vers = sorted(info['rsc7_versions'])
    print(f'RPF: {rpf_path}')
    if info['is_sound_pack']:
        print('  Type: Engine Sound Pack')
    else:
        is_gen9 = ('.yft', 171) in info['rsc7_versions'] and ('.yft', 162) not in info['rsc7_versions'] and ('.ytd', 13) not in info['rsc7_versions']
        print(f'  Type: Vehicle | Gen9 Gate: {"PASS" if is_gen9 else "FAIL (GEN8!)"} | RSC7={vers}')
        print(f'  Models: {info["models"]} | AudioHash: {info["audios"]}')
        print(f'  ModKit IDs: {info["kit_ids"]} | Overwrites 0_default_modkit: {info["has_default_kit_override"]}')
    print(f'  Missing content.xml refs: {info["missing_files"]}')
    print(f'  Compressed nested RPF: {info["compressed_nested_rpf"]}')


def cmd_install(src_rpf: str, dlc_name: str, audio_hash: str):
    info = inspect_dlc(src_rpf)
    if not info['is_sound_pack']:
        if ('.yft', 171) not in info['rsc7_versions'] or ('.yft', 162) in info['rsc7_versions'] or ('.ytd', 13) in info['rsc7_versions']:
            raise SystemExit(f'ABORT: {src_rpf} failed Gen9 binary gate! RSC7={sorted(info["rsc7_versions"])}')
        if info['missing_files']:
            raise SystemExit(f'ABORT: {src_rpf} has missing content.xml references: {info["missing_files"]}')

    tmp = tempfile.mkdtemp(prefix='rpf7_inst_')
    try:
        extract_rpf7_open(src_rpf, tmp)
        nested_hashes = {}
        # Find used kit IDs in existing dlcpacks
        used_kits = set()
        if os.path.exists(DLC_ROOT):
            for d in os.listdir(DLC_ROOT):
                p = os.path.join(DLC_ROOT, d, 'dlc.rpf')
                if os.path.exists(p) and d.lower() != dlc_name.lower():
                    try:
                        used_kits.update(inspect_dlc(p)['kit_ids'])
                    except Exception:
                        pass
        next_kit = 886
        while next_kit in used_kits:
            next_kit += 1

        remapped = {}
        for r, _, fs in os.walk(tmp):
            for fn in fs:
                fp = os.path.join(r, fn)
                if fn.lower().endswith('.rpf'):
                    nested_hashes[os.path.relpath(fp, tmp)] = hashlib.sha256(open(fp, 'rb').read()).hexdigest()
                elif fn.lower() == 'vehicles.meta' and audio_hash:
                    t = open(fp, 'r', encoding='utf-8', errors='ignore').read()
                    t, cnt = re.subn(r'<audioNameHash\s*/>|<audioNameHash>[^<]*</audioNameHash>', f'<audioNameHash>{audio_hash}</audioNameHash>', t)
                    assert cnt > 0, f'No <audioNameHash> found in {fp}'
                    open(fp, 'w', encoding='utf-8', newline='\n').write(t)
                elif fn.lower() == 'carcols.meta':
                    t = open(fp, 'r', encoding='utf-8', errors='ignore').read()
                    def _patch_kits(match):
                        nonlocal next_kit
                        kb = match.group(0)
                        for oid in sorted(set(int(x) for x in re.findall(r'<id\s+value="(\d+)"', kb))):
                            if oid >= 1024 or oid in used_kits or (oid == 0 and '<kitName>0_default_modkit</kitName>' in kb):
                                while next_kit in used_kits:
                                    next_kit += 1
                                remapped[oid] = next_kit
                                used_kits.add(next_kit)
                                kb = kb.replace(f'<id value="{oid}"', f'<id value="{next_kit}"')
                                if oid == 0:
                                    kb = kb.replace('<kitName>0_default_modkit</kitName>', f'<kitName>{next_kit}_{dlc_name}_modkit</kitName>')
                                else:
                                    kb = kb.replace(f'{oid}_', f'{next_kit}_')
                        return kb
                    t = re.sub(r'<Kits>.*?</Kits>', _patch_kits, t, flags=re.S)
                    open(fp, 'w', encoding='utf-8', newline='\n').write(t)

        if remapped:
            for r, _, fs in os.walk(tmp):
                for fn in fs:
                    if fn.lower() == 'carvariations.meta':
                        fp = os.path.join(r, fn)
                        t = open(fp, 'r', encoding='utf-8', errors='ignore').read()
                        for oid, nid in remapped.items():
                            if oid == 0:
                                t = t.replace('<Item>0_default_modkit</Item>', f'<Item>{nid}_{dlc_name}_modkit</Item>')
                            else:
                                t = t.replace(f'{oid}_', f'{nid}_')
                        open(fp, 'w', encoding='utf-8', newline='\n').write(t)

        dst_rpf = os.path.join(DLC_ROOT, dlc_name, 'dlc.rpf')
        build_rpf7_open_uncompressed(tmp, dst_rpf)

        # Round-trip verify nested .rpf SHA256
        chk = tempfile.mkdtemp(prefix='rpf7_chk_')
        try:
            extract_rpf7_open(dst_rpf, chk)
            for rel, hsh in nested_hashes.items():
                got = hashlib.sha256(open(os.path.join(chk, rel), 'rb').read()).hexdigest()
                assert got == hsh, f'SHA256 mismatch on nested {rel}'
        finally:
            shutil.rmtree(chk, ignore_errors=True)

        print(f'[INSTALLED OK] {dst_rpf} | audio={audio_hash} | remapped_kits={remapped}')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def cmd_audit_all():
    ok = True
    print('=== 1. Auditing all dlcpacks ===')
    kit_owners = {}
    active_models = set()
    for d in sorted(os.listdir(DLC_ROOT)):
        rpf = os.path.join(DLC_ROOT, d, 'dlc.rpf')
        if not os.path.exists(rpf):
            continue
        info = inspect_dlc(rpf)
        flags = []
        if info['compressed_nested_rpf']:
            flags.append('COMPRESSED_NESTED_RPF')
        if info['missing_files']:
            flags.append(f'MISSING={info["missing_files"]}')
        if info['has_default_kit_override']:
            flags.append('OVERWRITES_0_DEFAULT_MODKIT')
        if not info['is_sound_pack']:
            if ('.yft', 171) not in info['rsc7_versions'] or ('.yft', 162) in info['rsc7_versions'] or ('.ytd', 13) in info['rsc7_versions']:
                flags.append(f'NOT_GEN9={sorted(info["rsc7_versions"])}')
            for kid in set(info['kit_ids']):
                if kid >= 1024:
                    flags.append(f'KIT_OVER_1024={kid}')
                if kid in kit_owners:
                    flags.append(f'KIT_DUP={kid}({kit_owners[kid]})')
                else:
                    kit_owners[kid] = d
            for m in info['models']:
                active_models.add(m.lower())
        status = 'PASS' if not flags else 'FAIL'
        if flags:
            ok = False
        tag = 'SOUND' if info['is_sound_pack'] else f'GEN9 ({",".join(info["models"])} -> {",".join(info["audios"])})'
        print(f'  [{status}] {d:14s} | {tag:40s} | {flags if flags else "clean"}')

    print('\n=== 2. Auditing XML configs ===')
    for path in (DLCLIST_PATH, GAMECONFIG_PATH, MENYOO_AVM_PATH):
        ET.parse(path)
        print(f'  [XML OK] {path}')

    gc_txt = open(GAMECONFIG_PATH, 'r', encoding='utf-8').read()
    m_cap = re.search(r'<MaxExtraVehicleModelInfos\s+value="(\d+)"', gc_txt)
    cap = int(m_cap.group(1)) if m_cap else 0
    has_bvh = 'ModelBvhDataStore' in gc_txt and 'ModelBvhDictionaryStore' in gc_txt
    print(f'  [GC] MaxExtraVehicleModelInfos={cap} | Enhanced BVH pools={has_bvh}')
    if cap < 1500 or not has_bvh:
        ok = False

    print(f'\nOVERALL AUDIT: {"100% PASS" if ok else "ISSUES FOUND"}')
    if not ok:
        sys.exit(1)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(0)
    cmd = sys.argv[1]
    if cmd == 'check' and len(sys.argv) == 3:
        cmd_check(sys.argv[2])
    elif cmd == 'install' and len(sys.argv) == 5:
        cmd_install(sys.argv[2], sys.argv[3], sys.argv[4])
    elif cmd == 'audit-all':
        cmd_audit_all()
    elif cmd == 'joaat' and len(sys.argv) == 3:
        print(f'0x{joaat(sys.argv[2]):08x}')
    else:
        print(__doc__)
        sys.exit(1)

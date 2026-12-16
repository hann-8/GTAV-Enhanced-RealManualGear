import os
import re
import sys
import struct
import zlib

sys.stdout.reconfigure(encoding='utf-8')
DLC_ROOT = r'D:\GATVEnhanced\GTAVEnhanced\mods\update\x64\dlcpacks'

def inspect_car_rpf(dlc_rpf_path):
    res_versions = set()
    handling_names = []
    model_names = []
    txd_names = []
    audio_hashes = []
    vmeta_errs = []

    with open(dlc_rpf_path, 'rb') as f:
        ver, cnt, nlen, enc = struct.unpack('<4I', f.read(16))
        ents = [struct.unpack('<4I', f.read(16)) for _ in range(cnt)]
        nms = f.read(nlen)
        def gn(u0):
            o = u0 & 0xFFFF
            return nms[o:nms.find(b'\x00', o)].decode('ascii', 'ignore')

        for u0, u1, u2, u3 in ents:
            if (u1 >> 8) == 0x7FFFFF:
                continue
            nm = gn(u0).lower()
            comp = ((u0 >> 16) & 0xFFFF) | ((u1 & 0xFF) << 16)
            off = (u1 >> 8) * 512
            if nm.endswith('.rpf'):
                # Read nested RPF7 header to inspect resource entry flags (Gen8 vs Gen9!)
                f.seek(off)
                sub_hdr = f.read(16)
                sver, scnt, snlen, senc = struct.unpack('<4I', sub_hdr)
                if sver == 0x52504637 and senc == 0x4E45504F:
                    sents = [struct.unpack('<4I', f.read(16)) for _ in range(scnt)]
                    snms = f.read(snlen)
                    for su0, su1, su2, su3 in sents:
                        # Resource entry has bit 31 of su1 == 1 (actually offset bit23 == 1 -> su1 & 0x80000000)
                        if (su1 >> 8) == 0x7FFFFF:
                            continue
                        sn = snms[su0 & 0xFFFF:snms.find(b'\x00', su0 & 0xFFFF)].decode('ascii', 'ignore').lower()
                        is_res = bool(su1 & 0x80000000)
                        if is_res and (sn.endswith('.yft') or sn.endswith('.ytd') or sn.endswith('.ydr')):
                            # Resource version is encoded in top bits of su2 (SystemFlags) and su3 (GraphicsFlags)
                            v_hi = (su2 >> 28) & 0xF
                            v_lo = (su3 >> 28) & 0xF
                            rsc_ver = (v_hi << 4) | v_lo
                            ext = os.path.splitext(sn)[1]
                            res_versions.add((ext, rsc_ver))
            elif nm == 'vehicles.meta':
                f.seek(off)
                raw = f.read(comp if comp > 0 else u2)
                if comp > 0:
                    raw = zlib.decompress(raw, -15)
                txt = raw.decode('utf-8', 'ignore')
                model_names += re.findall(r'<modelName>\s*([^<\s]+)\s*</modelName>', txt)
                txd_names += re.findall(r'<txdName>\s*([^<\s]+)\s*</txdName>', txt)
                handling_names += re.findall(r'<handlingId>\s*([^<\s]+)\s*</handlingId>', txt)
                audio_hashes += re.findall(r'<audioNameHash>\s*([^<\s]+)\s*</audioNameHash>', txt)
                # Check for invalid layout references
                layouts = re.findall(r'<layout>\s*([^<\s]+)\s*</layout>', txt)
                for l in layouts:
                    if not l.startswith('LAYOUT_'):
                        vmeta_errs.append(f'weird_layout:{l}')
            elif nm == 'handling.meta':
                f.seek(off)
                raw = f.read(comp if comp > 0 else u2)
                if comp > 0:
                    raw = zlib.decompress(raw, -15)
                txt = raw.decode('utf-8', 'ignore')
                hids = re.findall(r'<handlingName>\s*([^<\s]+)\s*</handlingName>', txt)
                if not hids:
                    vmeta_errs.append('empty_handling')
    return sorted(res_versions), model_names, handling_names, audio_hashes, vmeta_errs

print(f"{'DLC':14s} | {'RSC7 Versions (ext,ver)':36s} | {'Models':16s} | {'Audio':14s} | Issues")
print("-" * 105)
for d in sorted(os.listdir(DLC_ROOT)):
    rpf = os.path.join(DLC_ROOT, d, 'dlc.rpf')
    if not os.path.exists(rpf):
        continue
    vers, mods, hnds, auds, errs = inspect_car_rpf(rpf)
    if mods:
        print(f"{d:14s} | {str(vers):36s} | {','.join(mods):16s} | {','.join(auds):14s} | {errs}")

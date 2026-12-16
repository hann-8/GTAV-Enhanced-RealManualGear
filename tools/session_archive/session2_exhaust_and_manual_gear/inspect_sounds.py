import os, re, sys, zlib, struct
sys.stdout.reconfigure(encoding='utf-8')
DLC_ROOT = r'D:\GATVEnhanced\GTAVEnhanced\mods\update\x64\dlcpacks'
for d in sorted(os.listdir(DLC_ROOT)):
    rpf = os.path.join(DLC_ROOT, d, 'dlc.rpf')
    if not os.path.exists(rpf):
        continue
    with open(rpf, 'rb') as f:
        ver, cnt, nlen, enc = struct.unpack('<4I', f.read(16))
        ents = [struct.unpack('<4I', f.read(16)) for _ in range(cnt)]
        nms = f.read(nlen)
        paths = {}
        def walk(idx, pre):
            u0, u1, u2, u3 = ents[idx]
            nm = nms[u0 & 0xFFFF:nms.find(b'\x00', u0 & 0xFFFF)].decode('ascii', 'ignore')
            rel = f'{pre}/{nm}' if pre and nm else (nm or pre)
            if (u1 >> 8) == 0x7FFFFF:
                for ci in range(u2, u2 + u3):
                    walk(ci, rel)
            else:
                comp = ((u0 >> 16) & 0xFFFF) | ((u1 & 0xFF) << 16)
                paths[rel.lower()] = (comp, (u1 >> 8) * 512, u2, u3)
        walk(0, '')
        def rtxt(p):
            if p not in paths:
                return ''
            comp, off, u2, u3 = paths[p]
            f.seek(off)
            raw = f.read(comp if comp > 0 else u2)
            if comp > 0:
                raw = zlib.decompress(raw, -15)
            return raw.decode('utf-8', 'ignore')
        cxml = rtxt('content.xml')
        if 'AUDIO_' not in cxml:
            continue
        sxml = rtxt('setup2.xml')
        order = re.search(r'<order\s+value="([^"]+)"', sxml)
        nameh = re.search(r'<nameHash>\s*([^<]+)\s*</nameHash>', sxml)
        dats = [p for p in paths if '.dat151.' in p or '.dat54.' in p]
        awcs = [p for p in paths if p.endswith('.awc')]
        # Also inspect dat151 strings for exact audioNameHash
        hashes = set()
        for p in paths:
            if p.endswith('.dat151.rel') or p.endswith('.dat54.rel'):
                comp, off, u2, u3 = paths[p]
                f.seek(off)
                raw = f.read(comp if comp > 0 else u2)
                if comp > 0:
                    raw = zlib.decompress(raw, -15)
                # Extract printable ascii tokens near end (string table)
                toks = re.findall(rb'[a-z0-9_]{4,24}', raw)
                for tk in toks:
                    s = tk.decode('ascii')
                    if s.startswith(('aq', 'ta', 'ea', 's63', 'audi', 'aston', 'lfa', 'lexus', 'coyote', 'hellcat', 'gtr', 'golf', 'vw')):
                        hashes.add(s)
        print(f'{d:18s} | setup={nameh.group(1) if nameh else "?":18s} | order={order.group(1) if order else "?":10s} | awcs={len(awcs)} | dats={[os.path.basename(x) for x in dats]} | cand_hashes={sorted(hashes)[:6]}')

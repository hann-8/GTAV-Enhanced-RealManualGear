import os, re, sys, zlib, struct, shutil, subprocess, urllib.request
sys.stdout.reconfigure(encoding='utf-8')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
SEVENZ = r'C:\Program Files\7-Zip\7z.exe'

# 1. Inspect waldlc vehicles.meta handling + bounding clues + textures
p = r'D:\GATVEnhanced\GTAVEnhanced\mods\update\x64\dlcpacks\waldlc\dlc.rpf'
with open(p, 'rb') as f:
    ver, cnt, nlen, enc = struct.unpack('<4I', f.read(16))
    ents = [struct.unpack('<4I', f.read(16)) for _ in range(cnt)]
    nms = f.read(nlen)
    for u0, u1, u2, u3 in ents:
        if (u1 >> 8) == 0x7FFFFF: continue
        nm = nms[u0 & 0xFFFF:nms.find(b'\x00', u0 & 0xFFFF)].decode('ascii', 'ignore')
        if nm.lower() == 'handling.meta':
            comp = ((u0 >> 16) & 0xFFFF) | ((u1 & 0xFF) << 16)
            f.seek((u1 >> 8) * 512)
            raw = f.read(comp if comp > 0 else u2)
            if comp > 0: raw = zlib.decompress(raw, -15)
            txt = raw.decode('utf-8', 'ignore')
            print('waldlc handling fMass/vecCentreOfMassOffset/vecInertiaMultiplier:')
            for tag in ['handlingName', 'fMass', 'fInitialDriveMaxFlatVel', 'fSuspensionUpperLimit']:
                m = re.search(f'<{tag}[^>]*>', txt)
                if m: print(' ', m.group(0))
        elif nm.lower() == 'vehicles.rpf':
            base_off = (u1 >> 8) * 512
            f.seek(base_off)
            sv, sc, snl, se = struct.unpack('<4I', f.read(16))
            sents = [struct.unpack('<4I', f.read(16)) for _ in range(sc)]
            snms = f.read(snl)
            for su0, su1, su2, su3 in sents:
                if (su1 >> 8) == 0x7FFFFF: continue
                sn = snms[su0 & 0xFFFF:snms.find(b'\x00', su0 & 0xFFFF)].decode('ascii', 'ignore')
                if sn.lower().endswith('.ytd'):
                    # compressed resource payload
                    comp = ((su0 >> 16) & 0xFFFF) | ((su1 & 0xFF) << 16)
                    soff = base_off + (su1 >> 8) * 512
                    f.seek(soff + 16) # skip 16-byte RSC7 header
                    try:
                        dec = zlib.decompress(f.read(comp - 16), -15)
                        toks = sorted(set(x.decode() for x in re.findall(rb'[A-Za-z0-9_]{4,30}', dec[:200000]) if any(k in x.lower() for k in [b'lexus', b'lc', b'lx', b'lfa', b'wald', b'suv', b'badge', b'logo', b'plate', b'dash', b'wheel', b'rim'])))
                        print('waldlc.ytd hint tokens:', toks[:25])
                    except Exception as e:
                        print('waldlc.ytd decode note:', e)

# 2. Fetch full descriptions of manual-transmission-net and manual-transmission-v
for slug in ['manual-transmission-net', 'manual-transmission-v']:
    u = f'https://www.gta5-mods.com/scripts/{slug}'
    h = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=15).read().decode('utf-8', 'ignore')
    m_desc = re.search(r'id="file-description"[^>]*>(.*?)</div>\s*</div>', h, re.S)
    dtxt = re.sub(r'<[^>]+>', ' ', m_desc.group(1)) if m_desc else ''
    dtxt = re.sub(r'\s+', ' ', dtxt).strip()
    print(f'\n=== {slug} FULL DESC ===\n{dtxt[:1500]}')

import sys, os, re, zlib, struct, json
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r'C:\Users\yutha\.gemini\config\skills\gtav-enhanced-car-modding\scripts')
import rpf7_tool

def read_rpf_files(rpf_path, want_names):
    out = {}
    with open(rpf_path, 'rb') as f:
        entries, get_name = rpf7_tool.read_rpf7_open_entries(f)
        def walk(idx, pre):
            u0, u1, u2, u3 = entries[idx]
            nm = get_name(u0)
            rel = f'{pre}/{nm}' if pre and nm else (nm or pre)
            if (u1 >> 8) == 0x7FFFFF:
                for ci in range(u2, u2 + u3): walk(ci, rel)
            else:
                if nm.lower() in want_names:
                    comp = ((u0 >> 16) & 0xFFFF) | ((u1 & 0xFF) << 16)
                    f.seek((u1 >> 8) * 512)
                    raw = f.read(comp if comp > 0 else u2)
                    if comp > 0: raw = zlib.decompress(raw, -15)
                    out[rel] = raw.decode('utf-8', 'ignore')
        walk(0, '')
    return out

m = json.load(open(r'D:\GATVEnhanced\_batch2_cars\manifest.json', encoding='utf-8'))
for r in m:
    for c in r['candidates']:
        if not c.get('is_gen9'): continue
        if c['kit_ids'] or r['key'] == '17_hellcat':
            files = read_rpf_files(c['rpf'], {'carcols.meta', 'vehicles.meta'})
            print(f"=== {r['key']} ({c['dlc_folder']}) ===")
            for k, v in files.items():
                if k.lower().endswith('carcols.meta'):
                    # print <Kits> id/kitName and <Lights> id
                    kits_blk = re.findall(r'<Kits>.*?</Kits>', v, re.S)
                    lights_blk = re.findall(r'<Lights>.*?</Lights>', v, re.S)
                    print('  carcols <Kits> ids:', [re.findall(r'<id\s+value="(\d+)"', b) for b in kits_blk],
                          'kitNames:', [re.findall(r'<kitName>([^<]+)</kitName>', b) for b in kits_blk])
                    print('  carcols <Lights> ids:', [re.findall(r'<id\s+value="(\d+)"', b) for b in lights_blk])
                elif r['key'] == '17_hellcat' and k.lower().endswith('vehicles.meta'):
                    for mname, gname, make in re.findall(r'<modelName>([^<]+)</modelName>.*?<gameName>([^<]+)</gameName>.*?<vehicleMakeName>([^<]*)</vehicleMakeName>', v, re.S):
                        print(f'  hellcat entry: model={mname} gameName={gname} make={make}')

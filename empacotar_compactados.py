import hashlib, io, json, pathlib, shutil, uuid, zipfile
from PIL import Image, ImageDraw

OUT = pathlib.Path(r'C:\Users\lucas\mc-dev\compactados-pacote')
PAC = OUT / 'pacote'
BED = OUT / 'bedrock'
shutil.rmtree(PAC, ignore_errors=True)
shutil.rmtree(BED, ignore_errors=True)

JAR = pathlib.Path(r'C:\Users\lucas\AppData\Roaming\.minecraft\versions\26.4\26.4.jar')

BLOCOS = [
    ('pedregulho',  'cobblestone'),
    ('ardosia',     'cobbled_deepslate'),
    ('pedra',       'stone'),
    ('andesito',    'andesite'),
    ('diorito',     'diorite'),
    ('granito',     'granite'),
    ('tufo',        'tuff'),
    ('terra',       'dirt'),
    ('cascalho',    'gravel'),
    ('areia',       'sand'),
    ('netherrack',  'netherrack'),
]

# Bordas e badges dos niveis 1x..5x (Ferro, Ouro, Diamante, Esmeralda, Netherite)
NIVEIS = [
    (1, (193, 193, 193, 255), (68, 68, 68, 255),    (255, 255, 255, 255)),
    (2, (233, 177, 21, 255),  (130, 93, 22, 255),   (253, 255, 118, 255)),
    (3, (43, 199, 172, 255),  (14, 63, 54, 255),    (168, 255, 240, 255)),
    (4, (23, 221, 98, 255),   (0, 83, 0, 255),      (175, 253, 205, 255)),
    (5, (180, 110, 220, 255), (42, 18, 52, 255),    (240, 205, 255, 255)),
]

# Digitos 3x5 em pixel art nitida
DIGITOS = {
    1: ["010", "110", "010", "010", "111"],
    2: ["111", "001", "111", "100", "111"],
    3: ["111", "001", "111", "001", "111"],
    4: ["101", "101", "111", "001", "001"],
    5: ["111", "100", "111", "001", "111"],
}

def darken(im, factor):
    r, g, b, a = im.split()
    r = r.point(lambda p: int(p * factor))
    g = g.point(lambda p: int(p * factor))
    b = b.point(lambda p: int(p * factor))
    return Image.merge('RGBA', (r, g, b, a))

def make_tex(base_im, lvl, col_mid, col_dark, col_hi):
    # Escurece levemente conforme o nivel sobe (sensacao de densidade)
    im = darken(base_im, 1.0 - (lvl - 1) * 0.09).copy()
    px = im.load()
    # Borda dupla estilizada de compactacao
    for i in range(16):
        px[i, 0] = col_dark; px[i, 15] = col_dark
        px[0, i] = col_dark; px[15, i] = col_dark
    for i in range(1, 15):
        px[i, 1] = col_hi if i < 14 else col_mid
        px[1, i] = col_hi if i < 14 else col_mid
        px[i, 14] = col_mid
        px[14, i] = col_mid
    # Cantos reforcados
    for cx, cy in ((2, 2), (13, 2), (2, 13), (13, 13)):
        px[cx, cy] = col_dark
    # Badge do numero (1..5) no canto inferior direito
    for dy in range(7):
        for dx in range(5):
            px[10 + dx, 8 + dy] = col_dark
    pat = DIGITOS[lvl]
    for dy, row in enumerate(pat):
        for dx, ch in enumerate(row):
            if ch == '1':
                px[11 + dx, 9 + dy] = col_hi
    return im

def txt(p, o):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(o, indent=1, ensure_ascii=False), encoding='utf8', newline='\n')

txt(PAC / 'pack.mcmeta', {
    'pack': {
        'description': 'Blocos Compactados 1x-5x - Potatos',
        'pack_format': 97,
        'supported_formats': [34, 200],
        'min_format': 34,
        'max_format': 200,
    }
})

prev = Image.new('RGBA', (5 * 64, len(BLOCOS) * 64), (22, 58, 55, 255))
bed_tex = {}

with zipfile.ZipFile(JAR) as z:
    for r, (bid, vtex) in enumerate(BLOCOS):
        base = Image.open(io.BytesIO(z.read(f'assets/minecraft/textures/block/{vtex}.png'))).convert('RGBA')
        for c, (lvl, cm, cd, ch) in enumerate(NIVEIS):
            name = f'{bid}_{lvl}x'
            im = make_tex(base, lvl, cm, cd, ch)
            tp = PAC / f'assets/compactados/textures/block/{name}.png'
            tp.parent.mkdir(parents=True, exist_ok=True)
            im.save(tp)
            txt(PAC / f'assets/compactados/models/item/{name}.json', {
                'parent': 'minecraft:block/cube_all',
                'textures': {'all': f'compactados:block/{name}'},
            })
            txt(PAC / f'assets/compactados/items/{name}.json', {
                'model': {'type': 'minecraft:model', 'model': f'compactados:item/{name}'},
            })

            bp = BED / f'textures/items/compactados/{name}.png'
            bp.parent.mkdir(parents=True, exist_ok=True)
            im.save(bp)
            bed_tex[f'compactados_{name}'] = {'textures': f'textures/items/compactados/{name}'}

            prev.alpha_composite(im.resize((64, 64), Image.NEAREST), (c * 64, r * 64))

u1 = str(uuid.uuid5(uuid.NAMESPACE_DNS, 'potatos.compactados.bedrock.header'))
u2 = str(uuid.uuid5(uuid.NAMESPACE_DNS, 'potatos.compactados.bedrock.module'))
txt(BED / 'manifest.json', {
    'format_version': 2,
    'header': {
        'name': 'Compactados Potatos (Bedrock)',
        'description': 'Texturas dos blocos compactados 1x-5x',
        'uuid': u1,
        'version': [1, 0, 0],
        'min_engine_version': [1, 21, 0],
    },
    'modules': [{'type': 'resources', 'uuid': u2, 'version': [1, 0, 0]}],
})
txt(BED / 'textures/item_texture.json', {
    'resource_pack_name': 'compactados_potatos',
    'texture_name': 'atlas.items',
    'texture_data': bed_tex,
})

zip_java = OUT / 'Compactados-java.zip'
with zipfile.ZipFile(zip_java, 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(PAC.rglob('*')):
        if f.is_file():
            z.writestr(zipfile.ZipInfo(f.relative_to(PAC).as_posix(), (2026, 1, 1, 0, 0, 0)), f.read_bytes(), zipfile.ZIP_DEFLATED)

zip_bed = OUT / 'Compactados-celular.mcpack'
with zipfile.ZipFile(zip_bed, 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(BED.rglob('*')):
        if f.is_file():
            z.writestr(zipfile.ZipInfo(f.relative_to(BED).as_posix(), (2026, 1, 1, 0, 0, 0)), f.read_bytes(), zipfile.ZIP_DEFLATED)

sha1 = hashlib.sha1(zip_java.read_bytes()).hexdigest()
prev.save(OUT / 'previa_compactados.png')
print(f'Compactados-java.zip ok | {zip_java.stat().st_size} bytes | sha1={sha1}')
print(f'Compactados-celular.mcpack ok | {zip_bed.stat().st_size} bytes')

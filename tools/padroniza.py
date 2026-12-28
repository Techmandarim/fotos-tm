"""Padroniza fotos de produto da Tech Mandarim para os marketplaces.

Entrada: JSON {sku, imgs:{nome:{b64}}} baixado do portal OVD.
Saída: <repo>/p/<SKU>_<n>.jpg — JPEG baseline, sRGB, 1200x1200, fundo branco,
sem EXIF, ordem: principal, secundarias, detalhes, acessorios, embalagem (max 10).
"""
import base64, io, json, re, sys
from pathlib import Path
from PIL import Image, ImageCms, ImageOps

TAM = 1200
MAX_FOTOS = 10
ORDEM = ['principal', 'secundaria', 'detalhe', 'ambientada', 'acessorios', 'embalagem']


def chave(nome):
    base = re.sub(r'_\d+$', '', nome)
    n = int(re.search(r'_(\d+)$', nome).group(1)) if re.search(r'_(\d+)$', nome) else 0
    return (ORDEM.index(base) if base in ORDEM else len(ORDEM), n)


def padroniza(raw):
    im = Image.open(io.BytesIO(raw))
    im = ImageOps.exif_transpose(im)
    icc = im.info.get('icc_profile')
    if icc:
        try:
            im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)),
                                           ImageCms.createProfile('sRGB'), outputMode='RGB')
        except Exception:
            pass
    if im.mode in ('RGBA', 'LA', 'P'):
        im = im.convert('RGBA')
        fundo = Image.new('RGBA', im.size, (255, 255, 255, 255))
        im = Image.alpha_composite(fundo, im)
    im = im.convert('RGB')
    w, h = im.size
    lado = max(w, h)
    quad = Image.new('RGB', (lado, lado), (255, 255, 255))
    quad.paste(im, ((lado - w) // 2, (lado - h) // 2))
    return quad.resize((TAM, TAM), Image.LANCZOS)


def main(entrada, repo):
    d = json.load(open(entrada))
    sku = d['sku']
    nomes = sorted(d['imgs'], key=chave)[:MAX_FOTOS]
    pasta = Path(repo) / 'p'
    pasta.mkdir(parents=True, exist_ok=True)
    for old in pasta.glob(f'{sku}_*.jpg'):
        old.unlink()
    saida = []
    for i, n in enumerate(nomes, 1):
        im = padroniza(base64.b64decode(d['imgs'][n]['b64']))
        f = pasta / f'{sku}_{i}.jpg'
        im.save(f, 'JPEG', quality=90, optimize=True, progressive=False, subsampling=0)
        saida.append((n, f.name, f.stat().st_size))
    for s in saida:
        print(*s)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])

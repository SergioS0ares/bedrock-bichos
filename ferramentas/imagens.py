"""Monta as imagens do README com o modelo e a pintura de vendor/ (não são prints do jogo).

Uso: python ferramentas/imagens.py   ->  docs/imagens/*.png
Precisa do vendor/ importado (python -m bichos.importar) e do Pillow.
"""
import json
import math
import os
import random

from PIL import Image, ImageDraw

import icones

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RP = os.path.join(RAIZ, "vendor", "RP")
ICONES = os.path.join(RAIZ, "recursos", "RP", "textures", "bichos", "items")
SAIDA = os.path.join(RAIZ, "docs", "imagens")
SUAVE = 2  # desenha maior e reduz, para a borda não ficar serrilhada
INCLINA = math.radians(16)
PECAS = {"bowtie", "cartola", "cartola_filhote"}


def _quadrados(geo, pele, mostra):
    """Cada ponto pintado do modelo como um quadrado no espaço, já com a luz da face."""
    for osso in geo["bones"]:
        if osso["name"] in PECAS - set(mostra):
            continue
        for cubo in osso.get("cubes", []):
            (x, y, z), (w, h, d), (u, v) = cubo["origin"], map(int, cubo["size"]), cubo["uv"]
            # canto na pele, largura, altura, origem, passo para o lado, passo para baixo, luz
            faces = [
                (u + d, v + d, w, h, (x, y + h, z), (1, 0, 0), (0, -1, 0), .95),
                (u + 2 * d + w, v + d, w, h, (x + w, y + h, z + d), (-1, 0, 0), (0, -1, 0), .6),
                (u, v + d, d, h, (x, y + h, z + d), (0, 0, -1), (0, -1, 0), .78),
                (u + d + w, v + d, d, h, (x + w, y + h, z), (0, 0, 1), (0, -1, 0), .78),
                (u + d, v, w, d, (x, y + h, z + d), (1, 0, 0), (0, 0, -1), 1.0),
                (u + d + w, v, w, d, (x, y, z + d), (1, 0, 0), (0, 0, -1), .5),
            ]
            for fu, fv, fw, fh, o, lado, baixo, luz in faces[:1] if d == 0 else faces:
                for i in range(fw):
                    for j in range(fh):
                        cor = pele.getpixel((fu + i, fv + j))
                        if cor[3]:
                            yield [tuple(o[k] + lado[k] * (i + s) + baixo[k] * (j + t) for k in range(3))
                                   for s, t in ((0, 0), (1, 0), (1, 1), (0, 1))], tuple(int(c * luz) for c in cor[:3])


def _bicho(tela, ave, nome_da_pele, chao, tamanho, giro=35, mostra=()):
    with open(os.path.join(RP, "models", "entity", f"{ave}.geo.json"), encoding="utf-8") as f:
        geo = json.load(f)["minecraft:geometry"][0]
    pele = Image.open(os.path.join(RP, "textures", "bichos", "entity", ave, f"{nome_da_pele}.png")).convert("RGBA")
    g, e = math.radians(giro), tamanho * SUAVE
    cx, cy = chao[0] * SUAVE, chao[1] * SUAVE
    sombra = Image.new("RGBA", tela.size, (0, 0, 0, 0))
    ImageDraw.Draw(sombra).ellipse((cx - 6 * e, cy - 2.4 * e, cx + 6 * e, cy + 2.0 * e), fill=(20, 50, 10, 80))
    tela.alpha_composite(sombra)
    partes = []
    for pontos, cor in _quadrados(geo, pele, mostra):
        poligono, fundo = [], 0
        for x, y, z in pontos:
            px, pz = x * math.cos(g) - z * math.sin(g), x * math.sin(g) + z * math.cos(g)
            poligono.append((cx + px * e, cy - (y * math.cos(INCLINA) + pz * math.sin(INCLINA)) * e))
            fundo += pz * math.cos(INCLINA) - y * math.sin(INCLINA)
        partes.append((fundo, poligono, cor))
    lapis = ImageDraw.Draw(tela)
    for _, poligono, cor in sorted(partes, key=lambda p: -p[0]):
        lapis.polygon(poligono, fill=cor, outline=cor)


def _cenario(largura, altura, horizonte):
    sorte = random.Random(7)  # sempre o mesmo cenário
    tela = Image.new("RGBA", (largura * SUAVE, altura * SUAVE), (150, 196, 236, 255))
    lapis = ImageDraw.Draw(tela)

    def ret(x, y, w, h, cor):
        lapis.rectangle((x * SUAVE, y * SUAVE, (x + w) * SUAVE - 1, (y + h) * SUAVE - 1), fill=cor)
    for _ in range(largura // 190):
        x, y = sorte.randrange(0, largura, 20), sorte.randrange(10, max(20, horizonte // 3), 10)
        ret(x, y, 120, 20, (255, 255, 255, 255))
        ret(x + 20, y - 10, 60, 10, (255, 255, 255, 255))
    for x in range(0, largura, 10):
        for y in range(horizonte, altura, 10):
            t = sorte.choice((0, 0, 6, 12, -8))
            ret(x, y, 10, 10, (106 + t, 164 + t, 76 + t, 255))
    return tela


def cena(nome, largura, altura, horizonte, bichos):
    tela = _cenario(largura, altura, horizonte)
    for b in bichos:
        _bicho(tela, **b)
    tela.convert("RGB").resize((largura, altura), Image.LANCZOS).save(os.path.join(SAIDA, nome), optimize=True)


def _ampliar(origem, nome):
    Image.open(origem).resize((96, 96), Image.NEAREST).save(os.path.join(SAIDA, f"{nome}.png"), optimize=True)


def main():
    os.makedirs(SAIDA, exist_ok=True)
    b = lambda ave, pele, x, y, t, giro=35, *mostra: {
        "ave": ave, "nome_da_pele": pele, "chao": (x, y), "tamanho": t, "giro": giro, "mostra": mostra}
    cena("capa.png", 1280, 480, 270, [
        b("ganso", "canadense", 200, 390, 13, -30, "bowtie"),
        b("ganso", "branco", 1080, 390, 13, 40, "bowtie"),
        b("pato", "pato", 540, 420, 17, 25, "bowtie", "cartola"),
        b("pato", "filhote", 800, 430, 10, 35, "cartola_filhote"),
        b("ganso", "filhote", 375, 440, 7, -20),
        b("pato", "filhote", 925, 445, 10, 20)])
    cena("pato.png", 1100, 360, 215, [
        b("pato", "pato", 150, 315, 13), b("pato", "pato", 420, 315, 13, 35, "bowtie"),
        b("pato", "pato", 690, 315, 13, 35, "bowtie", "cartola"),
        b("pato", "filhote", 950, 315, 9, 35, "cartola_filhote")])
    cena("ganso.png", 1100, 360, 215, [
        b("ganso", "canadense", 150, 315, 11), b("ganso", "branco", 420, 315, 11),
        b("ganso", "branco", 690, 315, 11, 35, "bowtie"), b("ganso", "filhote", 950, 315, 7)])
    for nome in ("ovo_de_ouro", "ovo_cozido", "omelete"):
        _ampliar(os.path.join(ICONES, f"{nome}.png"), nome)
    # no jogo estes três usam o ícone do Naturalist; aqui vai um desenho nosso
    for nome, desenho in (("pato_assado", icones.PATO_ASSADO), ("ganso_assado", icones.GANSO_ASSADO),
                          ("franganto", icones.FRANGANTO)):
        caminho = os.path.join(SAIDA, f"{nome}.png")
        icones.desenhar(desenho, caminho)
        _ampliar(caminho, nome)
    print("imagens em", SAIDA)


if __name__ == "__main__":
    main()

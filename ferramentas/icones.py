"""Desenha os ícones 16x16 que são nossos (o Naturalist não tem): ovo cozido e omelete.

Uso: python ferramentas/icones.py   ->  recursos/RP/textures/bichos/items/*.png
Cada letra do desenho é uma cor; "." é transparente.
"""
import os

from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA = os.path.join(RAIZ, "recursos", "RP", "textures", "bichos", "items")

CORES = {
    "c": (74, 60, 46, 255),     # contorno
    "b": (246, 242, 230, 255),  # clara
    "s": (214, 206, 188, 255),  # sombra da clara
    "g": (255, 196, 40, 255),   # gema
    "l": (255, 226, 110, 255),  # brilho da gema
    "o": (232, 138, 20, 255),   # gema escura
    "y": (250, 214, 90, 255),   # omelete
    "t": (222, 170, 60, 255),   # omelete dourada
    "q": (176, 116, 36, 255),   # tostado
    "m": (140, 98, 70, 255),    # cogumelo
    "n": (196, 150, 112, 255),  # cogumelo claro
}

OVO_COZIDO = """
................
................
.....cccccc.....
....cbbbbbbc....
...cbbbbbbbbc...
..cbbbggggbbbc..
..cbbgllggobbc..
..cbbglgggobbc..
..cbbggggoobbc..
..cbbbgoooobbc..
..csbbbbbbbbsc..
...csbbbbbbsc...
....cssssssc....
.....cccccc.....
................
................
"""

OMELETE = """
................
................
................
.......cccc.....
.....ccyyyycc...
....cyyyyyyyyc..
...cyynmyyyyyc..
..cyyymnyyyntc..
..cyyyyyyynmtc..
..cyyynmyyyytc..
.cyyyyyyyyyttc..
.cttyyyyyytttc..
.cqttttttttqc...
..cqqqqqqqqcc...
...ccccccccc....
................
"""


def desenhar(desenho, caminho):
    linhas = [l for l in desenho.strip("\n").split("\n")]
    assert len(linhas) == 16 and all(len(l) == 16 for l in linhas), caminho
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, linha in enumerate(linhas):
        for x, letra in enumerate(linha):
            if letra != ".":
                img.putpixel((x, y), CORES[letra])
    img.save(caminho)


def main():
    os.makedirs(PASTA, exist_ok=True)
    desenhar(OVO_COZIDO, os.path.join(PASTA, "ovo_cozido.png"))
    desenhar(OMELETE, os.path.join(PASTA, "omelete.png"))
    print("ícones em", PASTA)


if __name__ == "__main__":
    main()

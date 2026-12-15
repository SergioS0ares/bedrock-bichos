"""A gravata-borboleta dos domados e a cartola do pato: o molde e a pintura.

O modelo do Naturalist já tem a gravata (osso bowtie), só que sem pintura: ela existe e não
aparece. A cartola é nossa. Quem mostra e esconde as peças é o controle de render
(bichos/conteudo.py); o importador põe a pintura e o molde no que copia para vendor/.

Nos desenhos cada letra é uma cor e "." fica transparente.
"""
import io

from PIL import Image

CORES = {
    "v": (206, 32, 40, 255),    # vermelho
    "r": (236, 70, 72, 255),    # vermelho no claro
    "k": (138, 14, 24, 255),    # nó da gravata
    "p": (30, 30, 36, 255),     # preto da cartola
    "h": (50, 50, 60, 255),     # preto visto de cima
    "l": (84, 84, 98, 255),     # brilho
}

# no modelo a gravata usa o ponto 47,8 da pele: a frente (6x3) e, do lado, o verso
GRAVATA_EM = (47, 8)
GRAVATA = """
rv..vrrv..vr
vvkkvvvvkkvv
vv..vvvv..vv
"""

# canto livre nas duas peles do pato (adulto e filhote)
CARTOLA_EM = (33, 0)
ABA = [6, 1, 5]
COPA = [4, 4, 3]
# primeiro a aba aberta (22x6), embaixo a copa (14x7) com a fita vermelha na última linha
CARTOLA = """
.....hhhhhhpppppp.....
.....hhhhhhpppppp.....
.....hhhhhhpppppp.....
.....hhhhhhpppppp.....
.....hhhhhhpppppp.....
pppppppppppppppppppppp
...hhhhpppp...........
...hhhhpppp...........
...hhhhpppp...........
ppplpppppppppp........
ppplpppppppppp........
ppplpppppppppp........
vvvrvvvvvvvvvv........
"""

# altura do topo da cabeça no modelo do pato: a do filhote é 1 ponto mais baixa
TOPO_DA_CABECA = {"cartola": 16, "cartola_filhote": 15}


class CantoOcupado(Exception):
    pass


def ossos_da_cartola():
    """A cartola do adulto e a do filhote: a mesma peça, cada uma na altura da sua cabeça."""
    x, y = CARTOLA_EM
    return [{
        "name": nome,
        "parent": "head",
        "pivot": [0, topo, -2.5],
        "cubes": [
            {"origin": [-3, topo, -5], "size": ABA, "uv": [x, y]},
            {"origin": [-2, topo + ABA[1], -4], "size": COPA, "uv": [x, y + ABA[1] + ABA[2]]},
        ],
    } for nome, topo in TOPO_DA_CABECA.items()]


def pintar(png, desenho, canto):
    """Devolve o png com o desenho no canto dado. Não pinta por cima do que já tem desenho."""
    img = Image.open(io.BytesIO(png)).convert("RGBA")
    for j, linha in enumerate(desenho.strip("\n").split("\n")):
        for i, letra in enumerate(linha):
            ponto = (canto[0] + i, canto[1] + j)
            if letra == ".":
                continue
            if img.getpixel(ponto)[3]:
                raise CantoOcupado(ponto)
            img.putpixel(ponto, CORES[letra])
    saida = io.BytesIO()
    img.save(saida, "PNG")
    return saida.getvalue()

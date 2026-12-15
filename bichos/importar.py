"""Copia do zip do Naturalist que você tem só o visual e os sons do pato e do ganso, para vendor/.

vendor/ e fontes/ ficam fora do git: os modelos, texturas e sons são do autor do Naturalist.
Uso: python -m bichos.importar [caminho do zip]   (padrão: fontes/naturalist.mcaddon.zip)
"""
import json
import os
import re
import shutil
import sys
import zipfile

from bichos import conteudo, enfeites

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIP_PADRAO = os.path.join(RAIZ, "fontes", "naturalist.mcaddon.zip")
VENDOR_PADRAO = os.path.join(RAIZ, "vendor")

_TEX = "textures/sf/nba"
_NOVO = conteudo.PASTA_TEXTURAS

# caminho dentro do RP do Naturalist -> caminho dentro do nosso RP
ARQUIVOS = {
    "models/entity/duck.geo.json": "models/entity/pato.geo.json",
    "models/entity/goose.geo.json": "models/entity/ganso.geo.json",
    "animations/duck.rp_anim.json": "animations/pato.animation.json",
    "animations/goose.rp_anim.json": "animations/ganso.animation.json",
    "animations/look_at_target.rp_anim.json": "animations/olhar.animation.json",
    "animation_controllers/duck.rp_ac.json": "animation_controllers/pato.ac.json",
    "animation_controllers/goose.rp_ac.json": "animation_controllers/ganso.ac.json",
    f"{_TEX}/entity/duck/duck.png": f"{_NOVO}/entity/pato/pato.png",
    f"{_TEX}/entity/duck/baby.png": f"{_NOVO}/entity/pato/filhote.png",
    f"{_TEX}/entity/goose/canadian.png": f"{_NOVO}/entity/ganso/canadense.png",
    f"{_TEX}/entity/goose/white.png": f"{_NOVO}/entity/ganso/branco.png",
    f"{_TEX}/entity/goose/baby.png": f"{_NOVO}/entity/ganso/filhote.png",
    f"{_TEX}/items/duck.png": f"{_NOVO}/items/pato_cru.png",
    f"{_TEX}/items/cooked_duck.png": f"{_NOVO}/items/pato_assado.png",
    f"{_TEX}/items/duck_egg.png": f"{_NOVO}/items/ovo_de_pato.png",
    f"{_TEX}/items/duck_spawn_egg.png": f"{_NOVO}/items/ovo_gerador_pato.png",
    f"{_TEX}/items/goose_raw.png": f"{_NOVO}/items/ganso_cru.png",
    f"{_TEX}/items/goose_cooked.png": f"{_NOVO}/items/ganso_assado.png",
    f"{_TEX}/items/goose_egg.png": f"{_NOVO}/items/ovo_de_ganso.png",
    f"{_TEX}/items/goose_white_spawn_egg.png": f"{_NOVO}/items/ovo_gerador_ganso.png",
    f"{_TEX}/items/gooseducken.png": f"{_NOVO}/items/franganto.png",
}

# entidade do Naturalist -> a nossa, para os sons de andar, apanhar e morrer
ENTIDADES = {f"sf_nba:{a['original']}": f"bichos:{ave}" for ave, a in conteudo.AVES.items()}


class FaltouArquivo(Exception):
    pass


# onde fica a ponta do bico do ganso no modelo (a raposa do jogo segura o item no locator held_item)
BICO_DO_GANSO = [0, 21, -7]


def _bico_do_ganso(texto):
    """Põe na cabeça do ganso o ponto onde ele segura o item que rouba."""
    geo = json.loads(texto)
    for geometria in geo["minecraft:geometry"]:
        for osso in geometria.get("bones", []):
            if osso["name"] == "head":
                osso.setdefault("locators", {})["held_item"] = BICO_DO_GANSO
                return json.dumps(geo, indent=2, ensure_ascii=False)
    raise FaltouArquivo("o modelo do ganso não tem a cabeça (osso head)")


SENTAR = "q.is_sitting && q.is_on_ground"


def _pato_senta_para_dormir(texto):
    """O pato não tem animação de dormir: dormindo (cochilo à noite), ele senta."""
    if SENTAR not in texto:
        raise FaltouArquivo("o controle de animação do pato não tem o estado de sentar")
    return texto.replace(SENTAR, "(q.is_sitting || q.is_sleeping) && q.is_on_ground")


def _cartola_do_pato(texto):
    """Põe a cartola na cabeça do pato; quem não tem cartola fica com ela escondida."""
    geo = json.loads(texto)
    for geometria in geo["minecraft:geometry"]:
        ossos = geometria.get("bones", [])
        if any(osso["name"] == "head" for osso in ossos):
            ossos.extend(enfeites.ossos_da_cartola())
            return json.dumps(geo, indent=2, ensure_ascii=False)
    raise FaltouArquivo("o modelo do pato não tem a cabeça (osso head)")


# o que se pinta em cada pele; filhote não é domado, então só o do pato ganha pintura (a cartola)
PINTURAS = {
    f"{_NOVO}/entity/pato/pato.png": [(enfeites.GRAVATA, enfeites.GRAVATA_EM),
                                      (enfeites.CARTOLA, enfeites.CARTOLA_EM)],
    f"{_NOVO}/entity/pato/filhote.png": [(enfeites.CARTOLA, enfeites.CARTOLA_EM)],
    f"{_NOVO}/entity/ganso/branco.png": [(enfeites.GRAVATA, enfeites.GRAVATA_EM)],
    f"{_NOVO}/entity/ganso/canadense.png": [(enfeites.GRAVATA, enfeites.GRAVATA_EM)],
}


def _pintar_enfeites(alvo, dados):
    for desenho, canto in PINTURAS.get(alvo, []):
        try:
            dados = enfeites.pintar(dados, desenho, canto)
        except enfeites.CantoOcupado as e:
            raise FaltouArquivo(f"{alvo} já tem desenho no ponto {e}, onde vai o enfeite") from e
    return dados


def _trocar_nomes(texto):
    # a propriedade de nadar tem nome em português nas nossas entidades
    texto = texto.replace("sf_nba:is_swimming", "bichos:nadando")
    return texto.replace("sf/nba", "bichos").replace("sf_nba", "bichos")


def _rp(z):
    """Caminho dentro do RP -> nome no zip (a pasta de cima tem o nome do pack com § e espaços)."""
    rp = {}
    for nome in z.namelist():
        m = re.match(r"^[^/]*RP/(.+)$", nome)
        if m and not nome.endswith("/"):
            rp[m.group(1)] = nome
    return rp


def _ler(z, rp, caminho):
    if caminho not in rp:
        raise FaltouArquivo(f"o zip não tem RP/{caminho}")
    return z.read(rp[caminho])


def _json(z, rp, caminho):
    # alguns JSON do Naturalist vêm com BOM
    return json.loads(_ler(z, rp, caminho).decode("utf-8-sig"))


def _gravar(destino, caminho, dados):
    alvo = os.path.join(destino, "RP", *caminho.split("/"))
    os.makedirs(os.path.dirname(alvo), exist_ok=True)
    with open(alvo, "wb") as f:
        f.write(dados)


def _nomes_de_som(eventos):
    for valor in eventos.values():
        nome = valor.get("sound") if isinstance(valor, dict) else valor
        if nome:
            yield nome


def _importar_sons(z, rp, destino):
    entidades = _json(z, rp, "sounds.json")["entity_sounds"]["entities"]
    sons_das_entidades = {}
    usados = set()
    for antigo, novo in ENTIDADES.items():
        entrada = entidades[antigo]
        usados.update(_nomes_de_som(entrada.get("events", {})))
        sons_das_entidades[novo] = json.loads(_trocar_nomes(json.dumps(entrada)))
    for efeitos in conteudo.EFEITOS_DE_SOM.values():
        usados.update(nome.replace("bichos.", "sf_nba.", 1) for nome in efeitos.values())

    todas = _json(z, rp, "sounds/sound_definitions.json")
    definicoes = {}
    for nome in sorted(usados):
        if nome not in todas["sound_definitions"]:
            raise FaltouArquivo(f"o som {nome} não está no sound_definitions.json")
        definicao = todas["sound_definitions"][nome]
        for som in definicao["sounds"]:
            arquivo = som["name"] if isinstance(som, dict) else som
            _gravar(destino, _trocar_nomes(arquivo) + ".ogg", _ler(z, rp, arquivo + ".ogg"))
        definicoes[_trocar_nomes(nome)] = json.loads(_trocar_nomes(json.dumps(definicao)))

    _gravar(destino, "sounds.json", json.dumps(
        {"entity_sounds": {"entities": sons_das_entidades}}, indent=2, ensure_ascii=False).encode())
    _gravar(destino, "sounds/sound_definitions.json", json.dumps(
        {"format_version": todas.get("format_version", "1.14.0"), "sound_definitions": definicoes},
        indent=2, ensure_ascii=False).encode())


def importar(zip_path, destino):
    if os.path.isdir(destino):
        shutil.rmtree(destino)
    with zipfile.ZipFile(zip_path) as z:
        rp = _rp(z)
        for origem, alvo in ARQUIVOS.items():
            dados = _ler(z, rp, origem)
            if origem.endswith(".json"):
                texto = _trocar_nomes(dados.decode("utf-8-sig"))
                if alvo == "models/entity/ganso.geo.json":
                    texto = _bico_do_ganso(texto)
                elif alvo == "models/entity/pato.geo.json":
                    texto = _cartola_do_pato(texto)
                elif alvo == "animation_controllers/pato.ac.json":
                    texto = _pato_senta_para_dormir(texto)
                dados = texto.encode()
            else:
                dados = _pintar_enfeites(alvo, dados)
            _gravar(destino, alvo, dados)
        _importar_sons(z, rp, destino)


def main(argv):
    origem = argv[1] if len(argv) > 1 else ZIP_PADRAO
    if not os.path.isfile(origem):
        print(f"Não achei o zip do Naturalist em {origem}.")
        return 1
    importar(origem, VENDOR_PADRAO)
    print(f"Importado para {VENDOR_PADRAO}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

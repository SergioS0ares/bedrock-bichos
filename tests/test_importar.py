"""O importador tira do zip do Naturalist só o visual e os sons do pato e do ganso."""
import io
import json
import os
import zipfile

import pytest

from bichos import conteudo, importar

PREFIXO = "§6Naturalist 3.0 §2Resources§r RP/"


def _json(dados):
    return json.dumps(dados).encode()


def _zip_falso(caminho):
    """Um Naturalist em miniatura, com a mesma estrutura de pastas e nomes."""
    arquivos = {}
    for origem in importar.ARQUIVOS:
        if origem.endswith(".png"):
            arquivos[origem] = b"\x89PNG falso " + origem.encode()
        else:
            arquivos[origem] = _json({"x": "geometry.sf_nba.duck", "y": "q.property('sf_nba:is_swimming')",
                                      "z": "textures/sf/nba/entity/duck/duck"})
    arquivos["sounds.json"] = _json({"entity_sounds": {"entities": {
        "sf_nba:duck": {"events": {"ambient": "sf_nba.duck.idle",
                                   "hurt.baby": {"sound": "sf_nba.duckling_gosling.hurt", "pitch": 1.0}}},
        "sf_nba:goose": {"events": {"ambient": "sf_nba.goose.idle"}},
        "sf_nba:bear": {"events": {"ambient": "sf_nba.bear.idle"}},
    }}})
    usados = ["sf_nba.duck.idle", "sf_nba.duckling_gosling.hurt", "sf_nba.goose.idle",
              *(nome.replace("bichos.", "sf_nba.") for efeitos in conteudo.EFEITOS_DE_SOM.values()
                for nome in efeitos.values())]
    definicoes = {nome: {"category": "neutral", "sounds": [
        {"name": f"sounds/sf/nba/mob/{nome}/1", "volume": 1.0}, f"sounds/sf/nba/mob/{nome}/2"]}
        for nome in usados}
    definicoes["sf_nba.bear.idle"] = {"sounds": ["sounds/sf/nba/mob/bear/idle1"]}
    arquivos["sounds/sound_definitions.json"] = _json({"format_version": "1.14.0", "sound_definitions": definicoes})
    for nome in usados:
        arquivos[f"sounds/sf/nba/mob/{nome}/1.ogg"] = b"OggS 1"
        arquivos[f"sounds/sf/nba/mob/{nome}/2.ogg"] = b"OggS 2"
    arquivos["sounds/sf/nba/mob/bear/idle1.ogg"] = b"OggS urso"
    with zipfile.ZipFile(caminho, "w") as z:
        for nome, dados in arquivos.items():
            z.writestr(PREFIXO + nome, dados)
        z.writestr("§6Naturalist 3.0 §2Resources§r BP/entities/duck.behavior.json", b"{}")


@pytest.fixture
def vendor(tmp_path):
    origem = tmp_path / "naturalist.mcaddon.zip"
    _zip_falso(origem)
    destino = tmp_path / "vendor"
    importar.importar(str(origem), str(destino))
    return destino


def _ler(vendor, caminho):
    return (vendor / caminho).read_bytes()


def test_copia_o_modelo_trocando_o_namespace(vendor):
    texto = _ler(vendor, "RP/models/entity/pato.geo.json").decode()
    assert "sf_nba" not in texto and "sf/nba" not in texto
    assert json.loads(texto) == {"x": "geometry.bichos.duck", "y": "q.property('bichos:nadando')",
                                 "z": "textures/bichos/entity/duck/duck"}


def test_renomeia_as_texturas_para_os_caminhos_do_conteudo(vendor):
    assert _ler(vendor, "RP/textures/bichos/entity/ganso/canadense.png").startswith(b"\x89PNG")
    assert b"goose/canadian.png" in _ler(vendor, "RP/textures/bichos/entity/ganso/canadense.png")
    assert b"items/gooseducken.png" in _ler(vendor, "RP/textures/bichos/items/franganto.png")


def test_toda_textura_que_o_conteudo_usa_e_importada(vendor):
    arquivos = conteudo.arquivos()
    caminhos = [t["textures"] for t in arquivos["RP/textures/item_texture.json"]["texture_data"].values()]
    for ave in conteudo.AVES:
        caminhos += arquivos[f"RP/entity/{ave}.json"]["minecraft:client_entity"]["description"]["textures"].values()
        caminhos.append(arquivos[f"RP/entity/ovo_de_{ave}.json"]["minecraft:client_entity"]["description"]["textures"]["default"])
    for caminho in caminhos:
        assert (vendor / "RP" / f"{caminho}.png").is_file(), caminho


def test_sons_so_do_pato_e_do_ganso(vendor):
    sons = json.loads(_ler(vendor, "RP/sounds.json"))["entity_sounds"]["entities"]
    assert sorted(sons) == ["bichos:ganso", "bichos:pato"]
    assert sons["bichos:pato"]["events"]["ambient"] == "bichos.duck.idle"
    assert sons["bichos:pato"]["events"]["hurt.baby"]["sound"] == "bichos.duckling_gosling.hurt"

    definicoes = json.loads(_ler(vendor, "RP/sounds/sound_definitions.json"))["sound_definitions"]
    assert "bichos.bear.idle" not in definicoes and "sf_nba.bear.idle" not in definicoes
    for efeitos in conteudo.EFEITOS_DE_SOM.values():
        for nome in efeitos.values():
            assert nome in definicoes, nome
    assert definicoes["bichos.duck.idle"]["sounds"] == [
        {"name": "sounds/bichos/mob/bichos.duck.idle/1", "volume": 1.0},
        "sounds/bichos/mob/bichos.duck.idle/2"]


def test_copia_so_os_oggs_usados(vendor):
    assert _ler(vendor, "RP/sounds/bichos/mob/bichos.duck.idle/1.ogg") == b"OggS 1"
    assert not (vendor / "RP/sounds/bichos/mob/bear").exists()


def test_nao_importa_comportamento_do_naturalist(vendor):
    assert not (vendor / "BP").exists()


def test_zip_sem_um_arquivo_avisa_qual_falta(tmp_path):
    origem = tmp_path / "quebrado.zip"
    with zipfile.ZipFile(origem, "w") as z:
        z.writestr(PREFIXO + "models/entity/duck.geo.json", b"{}")
    with pytest.raises(importar.FaltouArquivo, match="goose.geo.json"):
        importar.importar(str(origem), str(tmp_path / "vendor"))


def test_importar_de_novo_limpa_o_vendor_antigo(tmp_path, vendor):
    sobra = vendor / "RP" / "sobra.txt"
    sobra.write_text("velho")
    origem = tmp_path / "naturalist.mcaddon.zip"
    importar.importar(str(origem), str(vendor))
    assert not sobra.exists()


ZIP_REAL = os.path.join(os.path.dirname(__file__), "..", "fontes", "naturalist.mcaddon.zip")


@pytest.mark.skipif(not os.path.isfile(ZIP_REAL), reason="o zip do Naturalist não está em fontes/")
def test_com_o_zip_de_verdade(tmp_path):
    importar.importar(ZIP_REAL, str(tmp_path))
    geo = json.loads((tmp_path / "RP/models/entity/pato.geo.json").read_text(encoding="utf-8"))
    ids = [g["description"]["identifier"] for g in geo["minecraft:geometry"]]
    assert ids == ["geometry.bichos.duck"]
    animacoes = {}
    for nome in os.listdir(tmp_path / "RP/animations"):
        animacoes.update(json.loads((tmp_path / "RP/animations" / nome).read_text(encoding="utf-8"))["animations"])
    controles = {}
    for nome in os.listdir(tmp_path / "RP/animation_controllers"):
        dados = json.loads((tmp_path / "RP/animation_controllers" / nome).read_text(encoding="utf-8"))
        controles.update(dados["animation_controllers"])
    for ave in conteudo.AVES:
        for identificador in conteudo.ANIMACOES[ave].values():
            assert identificador in animacoes or identificador in controles, identificador

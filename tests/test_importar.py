"""O importador tira do zip do Naturalist só o visual e os sons do pato e do ganso."""
import io
import json
import os
import zipfile

import pytest
from PIL import Image

from bichos import conteudo, importar

PREFIXO = "§6Naturalist 3.0 §2Resources§r RP/"
RECURSOS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "recursos", "RP")


def _json(dados):
    return json.dumps(dados).encode()


def _pele(*pintados):
    """Uma pele 64x64 transparente, como png, com os pontos dados pintados."""
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    for ponto in pintados:
        img.putpixel(ponto, (90, 60, 30, 255))
    saida = io.BytesIO()
    img.save(saida, "PNG")
    return saida.getvalue()


def _trocar_no_zip(caminho, nome, dados):
    with zipfile.ZipFile(caminho) as z:
        itens = {n: z.read(n) for n in z.namelist()}
    itens[PREFIXO + nome] = dados
    with zipfile.ZipFile(caminho, "w") as z:
        for n, d in itens.items():
            z.writestr(n, d)


def _zip_falso(caminho):
    """Um Naturalist em miniatura, com a mesma estrutura de pastas e nomes."""
    arquivos = {}
    for n, origem in enumerate(importar.ARQUIVOS):
        if "/entity/" in origem and origem.endswith(".png"):
            arquivos[origem] = _pele((0, n))  # cada pele com um ponto num lugar, para saber qual é qual
        elif origem.endswith(".png"):
            arquivos[origem] = b"\x89PNG falso " + origem.encode()
        else:
            arquivos[origem] = _json({"x": "geometry.sf_nba.duck", "y": "q.property('sf_nba:is_swimming')",
                                      "z": "textures/sf/nba/entity/duck/duck"})
    # o controle do pato senta quando q.is_sitting, como no Naturalist
    arquivos["animation_controllers/duck.rp_ac.json"] = _json({
        "entra": "(q.is_sitting && q.is_on_ground)", "sai": "!(q.is_sitting && q.is_on_ground)"})
    # a cabeça do ganso como no modelo do Naturalist: pescoço, bico e o ponto da guia
    arquivos["models/entity/goose.geo.json"] = _json({"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.sf_nba.goose"},
        "bones": [{"name": "body", "pivot": [0, 10, 3]},
                  {"name": "head", "parent": "body", "pivot": [0, 14, -2], "locators": {"lead": [0, 15, -2]}}]}]})
    # o pato: a cabeça do adulto vai até 16 e a do filhote até 15
    arquivos["models/entity/duck.geo.json"] = _json({"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.sf_nba.duck"},
        "bones": [{"name": "body", "pivot": [0, 8, 0]},
                  {"name": "head", "parent": "body", "pivot": [0, 10, -2.5], "cubes": [
                      {"origin": [-2, 10, -4], "size": [4, 6, 3], "uv": [15, 14]}]}]}]})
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
    geo = _ler(vendor, "RP/models/entity/pato.geo.json").decode()
    assert "geometry.bichos.duck" in geo and "sf_nba" not in geo
    texto = _ler(vendor, "RP/animations/pato.animation.json").decode()
    assert "sf_nba" not in texto and "sf/nba" not in texto
    assert json.loads(texto) == {"x": "geometry.bichos.duck", "y": "q.property('bichos:nadando')",
                                 "z": "textures/bichos/entity/duck/duck"}


def test_renomeia_as_texturas_para_os_caminhos_do_conteudo(vendor):
    canadense = list(importar.ARQUIVOS).index("textures/sf/nba/entity/goose/canadian.png")
    assert _pintado(vendor, "ganso/canadense.png", 0, canadense, 1, 1) == [(90, 60, 30, 255)]
    assert b"items/gooseducken.png" in _ler(vendor, "RP/textures/bichos/items/franganto.png")


def test_toda_textura_que_o_conteudo_usa_e_importada(vendor):
    arquivos = conteudo.arquivos()
    caminhos = [t["textures"] for t in arquivos["RP/textures/item_texture.json"]["texture_data"].values()]
    for ave in conteudo.AVES:
        caminhos += arquivos[f"RP/entity/{ave}.json"]["minecraft:client_entity"]["description"]["textures"].values()
        caminhos.append(arquivos[f"RP/entity/ovo_de_{ave}_jogado.json"]["minecraft:client_entity"]["description"]["textures"]["default"])
    for caminho in caminhos:
        if os.path.isfile(os.path.join(RECURSOS, f"{caminho}.png")):
            continue  # ícone nosso, não vem do Naturalist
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
        z.writestr(PREFIXO + "models/entity/duck.geo.json",
                   _json({"minecraft:geometry": [{"bones": [{"name": "head"}]}]}))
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
    nossos = {i for k, v in conteudo.arquivos().items() if k.startswith("RP/animation_controllers/")
              for i in v["animation_controllers"]}
    for ave in conteudo.AVES:
        for identificador in conteudo.ANIMACOES[ave].values():
            if identificador in nossos:
                continue
            assert identificador in animacoes or identificador in controles, identificador


def test_ganso_ganha_um_ponto_no_bico_para_segurar_o_que_rouba(vendor):
    """A raposa do jogo segura o item no locator held_item da cabeça; o modelo do ganso não tinha um."""
    geo = json.loads((vendor / "RP/models/entity/ganso.geo.json").read_text(encoding="utf-8"))
    cabeca = next(b for b in geo["minecraft:geometry"][0]["bones"] if b["name"] == "head")
    assert cabeca["locators"] == {"lead": [0, 15, -2], "held_item": [0, 21, -7]}
    assert geo["minecraft:geometry"][0]["description"]["identifier"] == "geometry.bichos.goose"


def test_falta_a_cabeca_do_ganso(tmp_path):
    origem = tmp_path / "n.zip"
    _zip_falso(origem)
    with zipfile.ZipFile(origem) as z:
        itens = {n: z.read(n) for n in z.namelist()}
    itens[PREFIXO + "models/entity/goose.geo.json"] = _json({"minecraft:geometry": [{"bones": []}]})
    with zipfile.ZipFile(origem, "w") as z:
        for n, d in itens.items():
            z.writestr(n, d)
    with pytest.raises(importar.FaltouArquivo, match="cabeça"):
        importar.importar(str(origem), str(tmp_path / "vendor"))


def test_pato_dormindo_usa_a_animacao_de_sentar(vendor):
    """O pato não tem animação de dormir: dormindo, ele senta."""
    controle = json.loads((vendor / "RP/animation_controllers/pato.ac.json").read_text(encoding="utf-8"))
    assert controle == {"entra": "((q.is_sitting || q.is_sleeping) && q.is_on_ground)",
                        "sai": "!((q.is_sitting || q.is_sleeping) && q.is_on_ground)"}


def test_controle_do_pato_sem_sentar_avisa(tmp_path):
    caminho = tmp_path / "naturalist.zip"
    _zip_falso(caminho)
    with zipfile.ZipFile(caminho) as z:
        itens = {n: z.read(n) for n in z.namelist()}
    itens[PREFIXO + "animation_controllers/duck.rp_ac.json"] = _json({"x": "q.is_on_ground"})
    with zipfile.ZipFile(caminho, "w") as z:
        for nome, dados in itens.items():
            z.writestr(nome, dados)
    with pytest.raises(importar.FaltouArquivo, match="sentar"):
        importar.importar(str(caminho), str(tmp_path / "vendor"))


def _ossos(vendor, ave):
    geo = json.loads((vendor / f"RP/models/entity/{ave}.geo.json").read_text(encoding="utf-8"))
    return {o["name"]: o for o in geo["minecraft:geometry"][0]["bones"]}


def test_pato_ganha_a_cartola_presa_na_cabeca(vendor):
    """Presa na cabeça, ela mexe junto. O filhote tem a cabeça 1 ponto mais baixa."""
    ossos = _ossos(vendor, "pato")
    for nome, topo in (("cartola", 16), ("cartola_filhote", 15)):
        aba, copa = ossos[nome]["cubes"]
        assert ossos[nome]["parent"] == "head"
        assert aba["origin"][1] == topo  # encostada no topo da cabeça
        assert copa["origin"][1] == topo + aba["size"][1]
    assert "cartola" not in _ossos(vendor, "ganso")


def _pintado(vendor, textura, x, y, largura, altura):
    img = Image.open(vendor / "RP/textures/bichos/entity" / textura).convert("RGBA")
    return [img.getpixel((i, j)) for j in range(y, y + altura) for i in range(x, x + largura)]


@pytest.mark.parametrize("textura", ["pato/pato.png", "ganso/branco.png", "ganso/canadense.png"])
def test_gravata_vermelha_pintada_onde_o_modelo_a_tem(vendor, textura):
    """A gravata do modelo usa o ponto 47,8 da pele: frente e verso, 6x3 cada."""
    cores = [c for c in _pintado(vendor, textura, 47, 8, 12, 3) if c[3]]
    assert cores
    assert all(r > 2 * g and r > 2 * b for r, g, b, _ in cores)


@pytest.mark.parametrize("textura", ["pato/pato.png", "pato/filhote.png"])
def test_cartola_pintada_no_adulto_e_no_filhote(vendor, textura):
    ossos = _ossos(vendor, "pato")
    for cubo in ossos["cartola"]["cubes"]:
        (u, v), (w, h, d) = cubo["uv"], cubo["size"]
        lados = _pintado(vendor, textura, u, v + d, 2 * (w + d), h)
        topo = _pintado(vendor, textura, u + d, v, 2 * w, d)
        assert all(c[3] == 255 for c in lados + topo)


def test_pintar_por_cima_de_um_desenho_avisa(tmp_path):
    """Se o Naturalist mudar a pele e usar aquele canto, é melhor parar do que estragar o bicho."""
    caminho = tmp_path / "naturalist.zip"
    _zip_falso(caminho)
    _trocar_no_zip(caminho, "textures/sf/nba/entity/goose/white.png", _pele((48, 9)))
    with pytest.raises(importar.FaltouArquivo, match="branco.png"):
        importar.importar(str(caminho), str(tmp_path / "vendor"))


def test_pato_sem_cabeca_avisa(tmp_path):
    caminho = tmp_path / "naturalist.zip"
    _zip_falso(caminho)
    _trocar_no_zip(caminho, "models/entity/duck.geo.json", _json({"minecraft:geometry": [{"bones": [{"name": "body"}]}]}))
    with pytest.raises(importar.FaltouArquivo, match="cabeça"):
        importar.importar(str(caminho), str(tmp_path / "vendor"))

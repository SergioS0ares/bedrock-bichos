"""O build junta o nosso conteúdo com o vendor/, confere as referências e empacota o .mcaddon."""
import datetime
import json
import zipfile

import pytest

import build
from bichos import conteudo
from tests.test_importar import _zip_falso
from bichos import importar


@pytest.fixture
def vendor(tmp_path):
    origem = tmp_path / "naturalist.zip"
    _zip_falso(origem)
    destino = tmp_path / "vendor"
    importar.importar(str(origem), str(destino))
    # o zip falso tem JSON de mentira: troca pelos mínimos que a conferência lê
    rp = destino / "RP"
    for ave, a in conteudo.AVES.items():
        (rp / f"models/entity/{ave}.geo.json").write_text(json.dumps({"minecraft:geometry": [
            {"description": {"identifier": f"geometry.bichos.{a['original']}"},
             "bones": [{"name": n} for n in ("head", "bowtie", "cartola", "cartola_filhote")]}]}))
        (rp / f"animations/{ave}.animation.json").write_text(json.dumps({"animations": {
            i: {} for i in conteudo.ANIMACOES[ave].values() if i.startswith("animation.")}}))
        (rp / f"animation_controllers/{ave}.ac.json").write_text(json.dumps({"animation_controllers": {
            i: {} for i in conteudo.ANIMACOES[ave].values() if i.startswith("controller.")}}))
    return destino


def test_versao_cabe_em_16_bits():
    versao = build.versao_do_build(datetime.datetime(2026, 12, 31, 23, 59, 59))
    assert versao == [2612, 3123, 5959]
    assert all(0 <= v <= 65535 for v in versao)


def test_manifests_com_ids_fixos_e_bp_depende_do_rp(tmp_path, vendor):
    build.montar(str(tmp_path / "dist"), str(vendor), [2612, 1501, 1200])
    bp = json.loads((tmp_path / "dist/BP/manifest.json").read_text())
    rp = json.loads((tmp_path / "dist/RP/manifest.json").read_text())
    assert bp["header"]["uuid"] == build.UUIDS["bp"]
    assert rp["header"]["uuid"] == build.UUIDS["rp"]
    assert bp["header"]["version"] == rp["header"]["version"] == [2612, 1501, 1200]
    assert bp["dependencies"] == [{"uuid": build.UUIDS["rp"], "version": [2612, 1501, 1200]}]
    assert bp["modules"][0]["type"] == "data" and rp["modules"][0]["type"] == "resources"
    assert (tmp_path / "dist/BP/pack_icon.png").is_file() and (tmp_path / "dist/RP/pack_icon.png").is_file()


def test_monta_o_conteudo_e_o_vendor(tmp_path, vendor):
    dist = tmp_path / "dist"
    build.montar(str(dist), str(vendor), [1, 0, 0])
    assert json.loads((dist / "BP/entities/pato.json").read_text())["minecraft:entity"]["description"]["identifier"] == "bichos:pato"
    assert (dist / "RP/texts/pt_BR.lang").read_text(encoding="utf-8").startswith("entity.bichos:pato.name=Pato")
    assert json.loads((dist / "RP/texts/languages.json").read_text()) == ["pt_BR", "en_US"]
    assert (dist / "RP/textures/bichos/items/franganto.png").is_file()
    assert (dist / "RP/sounds/sound_definitions.json").is_file()


def test_conferencia_passa_com_tudo_no_lugar(tmp_path, vendor):
    dist = tmp_path / "dist"
    build.montar(str(dist), str(vendor), [1, 0, 0])
    assert build.problemas(str(dist)) == []


def test_conferencia_acha_textura_que_falta(tmp_path, vendor):
    (vendor / "RP/textures/bichos/entity/ganso/branco.png").unlink()
    dist = tmp_path / "dist"
    build.montar(str(dist), str(vendor), [1, 0, 0])
    assert build.problemas(str(dist)) == ["textura textures/bichos/entity/ganso/branco não existe (RP/entity/ganso.json)"]


def test_conferencia_acha_peca_que_o_modelo_nao_tem(tmp_path, vendor):
    """vendor/ antigo, importado antes da cartola existir: sem o aviso ela só não apareceria."""
    (vendor / "RP/models/entity/pato.geo.json").write_text(json.dumps({"minecraft:geometry": [
        {"description": {"identifier": "geometry.bichos.duck"}, "bones": [{"name": "bowtie"}, {"name": "cartola"}]}]}))
    dist = tmp_path / "dist"
    build.montar(str(dist), str(vendor), [1, 0, 0])
    assert build.problemas(str(dist)) == ["peça cartola_filhote não existe no modelo (RP/entity/pato.json)"]


def test_conferencia_acha_animacao_e_som_que_faltam(tmp_path, vendor):
    (vendor / "RP/animations/pato.animation.json").write_text(json.dumps({"animations": {}}))
    definicoes = json.loads((vendor / "RP/sounds/sound_definitions.json").read_text())
    del definicoes["sound_definitions"]["bichos.goose.attack"]
    (vendor / "RP/sounds/sound_definitions.json").write_text(json.dumps(definicoes))
    dist = tmp_path / "dist"
    build.montar(str(dist), str(vendor), [1, 0, 0])
    achados = build.problemas(str(dist))
    assert "animação animation.bichos.duck.idle não existe (RP/entity/pato.json)" in achados
    assert "som bichos.goose.attack não existe (RP/entity/ganso.json)" in achados


def test_conferencia_acha_propriedade_que_a_entidade_nao_tem(tmp_path, vendor):
    (vendor / "RP/animation_controllers/pato.ac.json").write_text(json.dumps({"animation_controllers": {
        "controller.animation.bichos.duck.main": {"x": "q.property('bichos:is_swimming')"},
        "controller.animation.bichos.duck.flap": {"x": "q.property('bichos:nadando')"}}}))
    dist = tmp_path / "dist"
    build.montar(str(dist), str(vendor), [1, 0, 0])
    assert build.problemas(str(dist)) == [
        "propriedade bichos:is_swimming não existe em nenhuma entidade (RP/animation_controllers/pato.ac.json)"]


def test_conferencia_acha_variavel_que_a_entidade_nao_inicia(tmp_path, vendor):
    """Variável nunca iniciada vale 0: com v.anim_speed_multiplier = 0 o ganso anda parado."""
    (vendor / "RP/animations/ganso.animation.json").write_text(json.dumps({"animations": {
        i: ({"anim_time_update": "q.anim_time + v.anim_speed_multiplier * v.walk_lower_boundary"}
            if i.endswith(".walk") else {})
        for i in conteudo.ANIMACOES["ganso"].values() if i.startswith("animation.")}}))
    dist = tmp_path / "dist"
    build.montar(str(dist), str(vendor), [1, 0, 0])
    entidade = json.loads((dist / "RP/entity/ganso.json").read_text())
    scripts = entidade["minecraft:client_entity"]["description"]["scripts"]
    scripts["initialize"] = [s for s in scripts["initialize"] if "anim_speed_multiplier" not in s]
    (dist / "RP/entity/ganso.json").write_text(json.dumps(entidade))
    assert build.problemas(str(dist)) == [
        "variável v.anim_speed_multiplier não é iniciada (RP/entity/ganso.json)"]


def test_vendor_de_verdade_usa_so_propriedades_que_existem(tmp_path):
    from tests.test_importar import ZIP_REAL
    import os
    if not os.path.isfile(ZIP_REAL):
        pytest.skip("o zip do Naturalist não está em fontes/")
    vendor = tmp_path / "vendor"
    importar.importar(ZIP_REAL, str(vendor))
    dist = tmp_path / "dist"
    build.montar(str(dist), str(vendor), [1, 0, 0])
    assert build.problemas(str(dist)) == []


def test_montar_de_novo_apaga_o_dist_antigo(tmp_path, vendor):
    dist = tmp_path / "dist"
    build.montar(str(dist), str(vendor), [1, 0, 0])
    (dist / "BP/velho.json").write_text("{}")
    build.montar(str(dist), str(vendor), [1, 0, 1])
    assert not (dist / "BP/velho.json").exists()


def test_empacota_bp_e_rp(tmp_path, vendor):
    dist = tmp_path / "dist"
    build.montar(str(dist), str(vendor), [1, 0, 0])
    saida = tmp_path / "Bichos.mcaddon"
    build.empacotar(str(dist), str(saida))
    nomes = zipfile.ZipFile(saida).namelist()
    assert "BP/manifest.json" in nomes and "RP/manifest.json" in nomes
    assert "BP/recipes/franganto.json" in nomes
    assert all(n.startswith(("BP/", "RP/")) and "\\" not in n for n in nomes)


def test_texturas_que_nos_desenhamos_entram_no_addon(tmp_path, vendor):
    """Ovo cozido e omelete não existem no Naturalist: os ícones são nossos e ficam em recursos/."""
    dist = tmp_path / "dist"
    build.montar(str(dist), str(vendor), [1, 0, 0])
    for icone in ("ovo_cozido", "omelete", "ovo_de_ouro"):
        png = dist / f"RP/textures/bichos/items/{icone}.png"
        assert png.read_bytes().startswith(b"\x89PNG"), icone

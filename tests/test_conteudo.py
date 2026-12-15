"""O que o addon gera para o ganso e o pato: nascimento, ovo, cruzamento, drops, comida e receitas."""
import json
import re

import pytest

from bichos import conteudo as c

AVES = ["pato", "ganso"]


@pytest.fixture(scope="module")
def arquivos():
    return c.arquivos()


def _grupo(entidade, nome):
    return entidade["minecraft:entity"]["component_groups"][nome]


# --- Nascimento no mundo -------------------------------------------------

@pytest.mark.parametrize("ave", AVES)
def test_nasce_igual_a_galinha(arquivos, ave):
    regra = arquivos[f"BP/spawn_rules/{ave}.json"]["minecraft:spawn_rules"]
    assert regra["description"] == {"identifier": f"bichos:{ave}", "population_control": "animal"}
    assert len(regra["conditions"]) == 1, "uma regra só: várias regras se somam e o bicho nasce demais"
    cond = regra["conditions"][0]
    assert cond["minecraft:weight"] == {"default": 10}
    assert cond["minecraft:herd"] == {"min_size": 2, "max_size": 4}
    assert cond["minecraft:spawns_on_block_filter"] == "minecraft:grass"
    assert cond["minecraft:brightness_filter"] == {"min": 7, "max": 15, "adjust_for_weather": False}
    assert "minecraft:spawns_on_surface" in cond


def test_biomas_de_cada_um(arquivos):
    def tags(ave):
        filtro = arquivos[f"BP/spawn_rules/{ave}.json"]["minecraft:spawn_rules"]["conditions"][0]["minecraft:biome_filter"]
        return [t["value"] for t in filtro["any_of"]]

    assert tags("pato") == ["plains", "forest", "river"]
    assert tags("ganso") == ["plains", "river"]


# --- Ovo -------------------------------------------------------------------

@pytest.mark.parametrize("ave", AVES)
def test_adulto_bota_ovo_como_a_galinha(arquivos, ave):
    entidade = arquivos[f"BP/entities/{ave}.json"]
    botar = _grupo(entidade, "bichos:adulto")["minecraft:spawn_entity"]["entities"]
    assert botar["spawn_item"] == f"bichos:ovo_de_{ave}"
    assert (botar["min_wait_time"], botar["max_wait_time"]) == (300, 600)
    assert botar["spawn_sound"] == "plop"
    assert botar["filters"] == {"test": "rider_count", "subject": "self", "operator": "==", "value": 0}


@pytest.mark.parametrize("ave", AVES)
def test_ovo_quebrado_nasce_filhote_como_o_da_galinha(arquivos, ave):
    ovo = arquivos[f"BP/entities/ovo_de_{ave}.json"]["minecraft:entity"]
    assert ovo["description"]["identifier"] == f"bichos:ovo_de_{ave}"
    chance = ovo["components"]["minecraft:projectile"]["on_hit"]["spawn_chance"]
    assert chance == {
        "first_spawn_chance": 8,
        "second_spawn_chance": 32,
        "first_spawn_count": 1,
        "second_spawn_count": 4,
        "spawn_definition": f"bichos:{ave}<minecraft:entity_born>",
        "spawn_baby": True,
    }


@pytest.mark.parametrize("ave", AVES)
def test_ovo_pode_ser_jogado_e_lancado_pelo_dispensador(arquivos, ave):
    item = arquivos[f"BP/items/ovo_de_{ave}.json"]["minecraft:item"]
    comp = item["components"]
    # projectile é o que o dispensador usa para lançar o item; throwable é o que a mão usa
    assert comp["minecraft:projectile"]["projectile_entity"] == f"bichos:ovo_de_{ave}"
    assert "minecraft:throwable" in comp
    assert comp["minecraft:max_stack_size"] == 16


# --- Cruzamento e filhote --------------------------------------------------

@pytest.mark.parametrize("ave", AVES)
def test_cruzar_nasce_filhote_e_nao_ovo(arquivos, ave):
    cruzar = _grupo(arquivos[f"BP/entities/{ave}.json"], "bichos:adulto")["minecraft:breedable"]
    assert cruzar["breeds_with"] == {
        "mate_type": f"bichos:{ave}",
        "baby_type": f"bichos:{ave}",
        "breed_event": {"event": "minecraft:entity_born", "target": "baby"},
    }
    assert "wheat_seeds" in cruzar["breed_items"]


@pytest.mark.parametrize("ave", AVES)
def test_filhote_cresce(arquivos, ave):
    entidade = arquivos[f"BP/entities/{ave}.json"]["minecraft:entity"]
    filhote = entidade["component_groups"]["bichos:filhote"]
    assert filhote["minecraft:ageable"]["duration"] == 1200
    assert filhote["minecraft:ageable"]["grow_up"] == {"event": "minecraft:ageable_grow_up", "target": "self"}
    assert "minecraft:is_baby" in filhote
    nasceu = entidade["events"]["minecraft:entity_born"]
    assert nasceu["add"]["component_groups"] == ["bichos:filhote"]
    cresceu = entidade["events"]["minecraft:ageable_grow_up"]
    assert cresceu["add"]["component_groups"] == ["bichos:adulto"]
    assert cresceu["remove"]["component_groups"] == ["bichos:filhote"]


@pytest.mark.parametrize("ave", AVES)
def test_sabe_quando_esta_nadando(arquivos, ave):
    """A animação de nadar lê bichos:nadando; o sensor liga na água e desliga no chão."""
    entidade = arquivos[f"BP/entities/{ave}.json"]["minecraft:entity"]
    assert entidade["description"]["properties"]["bichos:nadando"] == {
        "type": "bool", "default": False, "client_sync": True}
    eventos = [t["event"] for t in entidade["components"]["minecraft:environment_sensor"]["triggers"]]
    assert eventos == ["bichos:entrou_na_agua", "bichos:saiu_da_agua"]


# --- Drop -----------------------------------------------------------------

@pytest.mark.parametrize("ave", AVES)
def test_drop_pena_normal_e_carne_que_assa_no_fogo(arquivos, ave):
    pools = arquivos[f"BP/loot_tables/entities/{ave}.json"]["pools"]
    pena, carne = (p["entries"][0] for p in pools)
    assert pena["name"] == "minecraft:feather"
    assert carne["name"] == f"bichos:{ave}_cru"
    assar = next(f for f in carne["functions"] if f["function"] == "furnace_smelt")
    assert assar["conditions"] == [
        {"condition": "entity_properties", "entity": "this", "properties": {"on_fire": True}}]
    loot = _grupo(arquivos[f"BP/entities/{ave}.json"], "bichos:adulto")["minecraft:loot"]
    assert loot == {"table": f"loot_tables/entities/{ave}.json"}


@pytest.mark.parametrize("ave", AVES)
def test_carne_crua_assa_em_tudo_que_assa_frango(arquivos, ave):
    receita = arquivos[f"BP/recipes/{ave}_assado.json"]["minecraft:recipe_furnace"]
    assert receita["input"] == f"bichos:{ave}_cru"
    assert receita["output"] == f"bichos:{ave}_assado"
    assert receita["tags"] == ["furnace", "smoker", "campfire", "soul_campfire"]


# --- Comida e Franganto --------------------------------------------------

@pytest.mark.parametrize("item, fome, saturacao", [
    ("pato_cru", 2, 0.3),
    ("pato_assado", 6, 0.6),
    ("ganso_cru", 3, 0.3),
    ("ganso_assado", 8, 0.8),
    ("franganto", 16, 1.2),
])
def test_comida(arquivos, item, fome, saturacao):
    comp = arquivos[f"BP/items/{item}.json"]["minecraft:item"]["components"]
    assert comp["minecraft:food"] == {"nutrition": fome, "saturation_modifier": saturacao}
    assert comp["minecraft:use_animation"] == "eat"
    assert "minecraft:is_meat" in comp["minecraft:tags"]["tags"]


def test_franganto_junta_os_tres_assados(arquivos):
    receita = arquivos["BP/recipes/franganto.json"]["minecraft:recipe_shapeless"]
    assert receita["tags"] == ["crafting_table"]
    assert sorted(i["item"] for i in receita["ingredients"]) == [
        "bichos:ganso_assado", "bichos:pato_assado", "minecraft:cooked_chicken"]
    assert receita["result"] == {"item": "bichos:franganto", "count": 1}
    assert receita["unlock"], "receita 1.20+ sem unlock é rejeitada pelo jogo"


# --- Ganso bravo ---------------------------------------------------------

def test_ganso_fica_bravo_so_quando_apanha(arquivos):
    ganso = arquivos["BP/entities/ganso.json"]["minecraft:entity"]
    assert "minecraft:behavior.hurt_by_target" in ganso["components"]
    bravo = ganso["component_groups"]["bichos:bravo"]
    assert bravo["minecraft:angry"]["broadcast_anger_on_being_attacked"] is True
    assert "minecraft:behavior.delayed_attack" in bravo
    assert ganso["components"]["minecraft:attack"] == {"damage": 1}
    assert "minecraft:behavior.nearest_attackable_target" not in ganso["components"]


def test_pato_foge_e_nao_ataca(arquivos):
    pato = arquivos["BP/entities/pato.json"]["minecraft:entity"]
    assert "minecraft:behavior.panic" in pato["components"]
    assert "minecraft:attack" not in pato["components"]


# --- Visual (RP) ---------------------------------------------------------

@pytest.mark.parametrize("ave", AVES)
def test_entidade_do_cliente_usa_o_modelo_importado(arquivos, ave):
    cliente = arquivos[f"RP/entity/{ave}.json"]["minecraft:client_entity"]["description"]
    assert cliente["identifier"] == f"bichos:{ave}"
    assert cliente["geometry"] == {"default": f"geometry.bichos.{c.AVES[ave]['original']}"}
    assert cliente["render_controllers"] == [f"controller.render.bichos.{ave}"]
    assert cliente["spawn_egg"] == {"texture": f"bichos_ovo_gerador_{ave}"}


def test_ganso_tem_duas_cores_e_pato_uma(arquivos):
    ganso = arquivos["BP/entities/ganso.json"]["minecraft:entity"]
    assert ganso["description"]["properties"]["bichos:cor"] == {
        "type": "int", "range": [0, 1], "default": 0, "client_sync": True}
    pato = arquivos["BP/entities/pato.json"]["minecraft:entity"]
    assert "bichos:cor" not in pato["description"]["properties"]


def test_cada_textura_de_item_existe_no_atlas(arquivos):
    atlas = arquivos["RP/textures/item_texture.json"]["texture_data"]
    for caminho, dados in arquivos.items():
        if caminho.startswith("BP/items/"):
            icone = dados["minecraft:item"]["components"]["minecraft:icon"]["textures"]["default"]
            assert icone in atlas, caminho


GRUPOS_DO_JOGO = {  # do item_catalog do 26.70; grupo que não existe some do inventário criativo
    "minecraft:itemGroup.name.rawFood", "minecraft:itemGroup.name.cookedFood", "minecraft:itemGroup.name.miscFood"}


def test_grupos_do_inventario_existem_no_jogo(arquivos):
    for caminho, dados in arquivos.items():
        if caminho.startswith("BP/items/"):
            grupo = dados["minecraft:item"]["description"]["menu_category"].get("group")
            assert grupo is None or grupo in GRUPOS_DO_JOGO, (caminho, grupo)


def test_item_mostra_o_nome_direto(arquivos):
    """No 26.70 um item da vitrola mostrou a chave crua do .lang; o nome direto não falha."""
    comp = arquivos["BP/items/franganto.json"]["minecraft:item"]["components"]
    assert comp["minecraft:display_name"] == {"value": "Franganto"}
    comp = arquivos["BP/items/ovo_de_pato.json"]["minecraft:item"]["components"]
    assert comp["minecraft:display_name"] == {"value": "Ovo de pato"}


# --- Nomes -----------------------------------------------------------------

def test_nomes_em_portugues(arquivos):
    lang = arquivos["RP/texts/pt_BR.lang"]
    for linha in [
        "entity.bichos:pato.name=Pato",
        "entity.bichos:ganso.name=Ganso",
        "item.spawn_egg.entity.bichos:pato.name=Ovo gerador de pato",
        "item.bichos:pato_assado.name=Pato assado",
        "item.bichos:ganso_cru.name=Ganso cru",
        "item.bichos:ovo_de_ganso.name=Ovo de ganso",
        "item.bichos:franganto.name=Franganto",
    ]:
        assert linha in lang.splitlines()


def test_tudo_no_namespace_bichos(arquivos):
    texto = json.dumps({k: v for k, v in arquivos.items() if k.endswith(".json")})
    assert "sf_nba" not in texto
    ids = re.findall(r'"identifier": "([^"]+)"', texto)
    assert ids and all(i.startswith("bichos:") for i in ids), ids


def test_lang_igual_nos_dois_idiomas(arquivos):
    chaves = lambda t: [l.split("=")[0] for l in t.splitlines() if "=" in l]
    assert chaves(arquivos["RP/texts/pt_BR.lang"]) == chaves(arquivos["RP/texts/en_US.lang"])
    assert arquivos["RP/texts/languages.json"] == ["pt_BR", "en_US"]

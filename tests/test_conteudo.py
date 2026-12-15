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


def _botar(entidade, item):
    """A entrada do spawn_entity do adulto que solta esse item."""
    entradas = _grupo(entidade, "bichos:adulto")["minecraft:spawn_entity"]["entities"]
    return next(e for e in entradas if e["spawn_item"] == item)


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
    botar = _botar(entidade, f"bichos:ovo_de_{ave}")
    assert (botar["min_wait_time"], botar["max_wait_time"]) == (300, 600)
    assert botar["spawn_sound"] == "plop"
    assert botar["filters"] == {"test": "rider_count", "subject": "self", "operator": "==", "value": 0}


@pytest.mark.parametrize("ave", AVES)
def test_ovo_quebrado_nasce_filhote_como_o_da_galinha(arquivos, ave):
    ovo = arquivos[f"BP/entities/ovo_de_{ave}_jogado.json"]["minecraft:entity"]
    assert ovo["description"]["identifier"] == f"bichos:ovo_de_{ave}_jogado"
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
def test_ovo_jogado_age_como_projetil_e_nao_como_bicho(arquivos, ave):
    """Sem runtime_identifier o jogo trata o ovo como um bicho: ele tem vida, apanha e faz
    barulho de dano. O da bola de neve tira a caixa de colisão e nasce na cabeça de quem joga;
    o do ovo de galinha (minecraft:egg) quebra entidades novas."""
    ovo = arquivos[f"BP/entities/ovo_de_{ave}_jogado.json"]["minecraft:entity"]
    assert ovo["description"]["runtime_identifier"] == "minecraft:snowball"


def test_sensor_de_dano_usa_texto_como_o_jogo_pede(arquivos):
    """No 26.70 deals_damage é "yes", "no" ou "no_but_side_effects_apply"; com true/false o jogo
    recusa o gatilho inteiro e o bicho volta a levar dano de queda."""
    gatilhos = []
    for nome, arquivo in arquivos.items():
        if nome.startswith("BP/entities/"):
            sensor = arquivo["minecraft:entity"]["components"].get("minecraft:damage_sensor")
            if sensor:
                t = sensor["triggers"]
                gatilhos += t if isinstance(t, list) else [t]
    assert gatilhos
    for g in gatilhos:
        assert g["deals_damage"] in ("yes", "no", "no_but_side_effects_apply"), g


@pytest.mark.parametrize("ave", AVES)
def test_ovo_pode_ser_jogado_e_lancado_pelo_dispensador(arquivos, ave):
    item = arquivos[f"BP/items/ovo_de_{ave}.json"]["minecraft:item"]
    comp = item["components"]
    # projectile é o que o dispensador usa para lançar o item; throwable é o que a mão usa
    assert comp["minecraft:projectile"]["projectile_entity"] == f"bichos:ovo_de_{ave}_jogado"
    assert "minecraft:throwable" in comp
    assert comp["minecraft:max_stack_size"] == 16


def test_nenhuma_entidade_tem_o_nome_de_um_item(arquivos):
    """Item e entidade com o mesmo nome confundem o jogo: o ovo virava um bicho parado no chão
    que apanhava e não chocava."""
    entidades = {v["minecraft:entity"]["description"]["identifier"]
                 for k, v in arquivos.items() if k.startswith("BP/entities/")}
    itens = {v["minecraft:item"]["description"]["identifier"]
             for k, v in arquivos.items() if k.startswith("BP/items/")}
    assert entidades and itens
    assert not entidades & itens


@pytest.mark.parametrize("ave", AVES)
def test_some_do_mundo_igual_a_galinha(arquivos, ave):
    """O filtro da galinha: só some quem não tem nome nem coleira, no escuro, parado há tempo
    e longe de todo jogador. Antes sumia só pela distância."""
    entidade = arquivos[f"BP/entities/{ave}.json"]["minecraft:entity"]
    assert entidade["components"]["minecraft:despawn"] == {"filters": [{"all_of": [
        {"test": "is_persistent", "value": False},
        {"test": "light_level", "operator": "<", "value": 8},
        {"test": "inactivity_timer", "subject": "self", "value": 600},
        {"test": "random_chance", "value": 50},
        {"test": "distance_to_nearest_player", "operator": ">", "value": 54},
    ]}]}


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
    assert cresceu["add"]["component_groups"][0] == "bichos:adulto"
    assert cresceu["remove"]["component_groups"] == ["bichos:filhote"]


@pytest.mark.parametrize("ave", AVES)
def test_sabe_quando_esta_nadando(arquivos, ave):
    """A animação de nadar lê bichos:nadando; o sensor liga na água e desliga no chão."""
    entidade = arquivos[f"BP/entities/{ave}.json"]["minecraft:entity"]
    assert entidade["description"]["properties"]["bichos:nadando"] == {
        "type": "bool", "default": False, "client_sync": True}
    eventos = [t["event"] for t in entidade["components"]["minecraft:environment_sensor"]["triggers"]]
    assert eventos[:2] == ["bichos:entrou_na_agua", "bichos:saiu_da_agua"]


@pytest.mark.parametrize("ave", AVES)
def test_so_sai_da_agua_quando_pisa_fora_dela(arquivos, ave):
    """Na beira, o bicho fica na água e no chão ao mesmo tempo: se sair da água fosse só pisar
    no chão, o sensor ligava e desligava a cada tick."""
    sensor = arquivos[f"BP/entities/{ave}.json"]["minecraft:entity"]["components"]["minecraft:environment_sensor"]
    sair = next(t for t in sensor["triggers"] if t["event"] == "bichos:saiu_da_agua")
    assert {"test": "in_water", "value": False} in sair["filters"]["all_of"]
    assert {"test": "on_ground"} in sair["filters"]["all_of"]


@pytest.mark.parametrize("ave", AVES)
def test_boia_como_a_galinha_e_nao_afoga(arquivos, ave):
    """Boia pulando como a galinha (behavior.float), sem o buoyant de barco; e respira na água,
    senão o filhote com a cabeça na água se afogava soltando bolha e gemendo."""
    entidade = arquivos[f"BP/entities/{ave}.json"]["minecraft:entity"]
    assert "bichos:na_agua" not in entidade["component_groups"]
    assert "minecraft:buoyant" not in json.dumps(entidade)
    assert entidade["components"]["minecraft:behavior.float"] == {"priority": 0}
    assert entidade["components"]["minecraft:breathable"]["breathes_water"] is True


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
    guarda = ganso["component_groups"]["bichos:adulto"]["minecraft:behavior.nearest_attackable_target"]
    assert "player" not in json.dumps(guarda), "o ganso nunca vai atrás do jogador sem apanhar antes"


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


# --- Ganso de guarda ---------------------------------------------------------

def _familias_alvo(ganso):
    guarda = ganso["component_groups"]["bichos:adulto"]["minecraft:behavior.nearest_attackable_target"]
    return guarda, [f["value"] for t in guarda["entity_types"] for f in t["filters"]["any_of"]]


def test_ganso_adulto_vai_atras_de_monstro_que_chega_perto(arquivos):
    ganso = arquivos["BP/entities/ganso.json"]["minecraft:entity"]
    guarda, familias = _familias_alvo(ganso)
    assert familias == ["zombie", "skeleton", "spider", "illager", "fox"]
    assert guarda["must_see"] is True
    assert guarda["within_radius"] == 10
    # ao ver o monstro fica bravo, e o bravo chama os gansos de perto
    assert ganso["components"]["minecraft:on_target_acquired"]["event"] == "bichos:ficou_bravo"


def test_ganso_nao_mexe_com_monstro_perigoso_para_a_fazenda(arquivos):
    _, familias = _familias_alvo(arquivos["BP/entities/ganso.json"]["minecraft:entity"])
    for perigoso in ("creeper", "enderman", "zombie_pigman", "monster"):
        assert perigoso not in familias


def test_ganso_grasna_quando_ve_o_alvo(arquivos):
    cliente = arquivos["RP/entity/ganso.json"]["minecraft:client_entity"]["description"]
    controle = cliente["animations"]["alarme_controller"]
    assert controle == "controller.animation.bichos.ganso.alarme"
    assert "alarme_controller" in cliente["scripts"]["animate"]
    estados = arquivos["RP/animation_controllers/ganso_alarme.ac.json"]["animation_controllers"][controle]["states"]
    assert estados["quieto"]["transitions"] == [{"alerta": "q.has_target"}]
    assert estados["alerta"]["sound_effects"] == [{"effect": "angry"}]
    assert estados["alerta"]["transitions"] == [{"quieto": "!q.has_target"}]


def test_pato_nao_vira_guarda(arquivos):
    pato = arquivos["BP/entities/pato.json"]["minecraft:entity"]
    assert "minecraft:behavior.nearest_attackable_target" not in json.dumps(pato)


# --- Filhotes atrás da mãe ---------------------------------------------------

@pytest.mark.parametrize("ave", AVES)
def test_filhote_segue_a_mae_antes_de_qualquer_outra_coisa(arquivos, ave):
    entidade = arquivos[f"BP/entities/{ave}.json"]["minecraft:entity"]
    seguir = entidade["component_groups"]["bichos:filhote"]["minecraft:behavior.follow_parent"]
    passear = entidade["components"]["minecraft:behavior.random_stroll"]["priority"]
    semente = entidade["components"]["minecraft:behavior.tempt"]["priority"]
    assert seguir["priority"] < min(passear, semente)
    assert seguir["speed_multiplier"] == 1.25


# --- Ovos nas receitas do jogo -----------------------------------------------

@pytest.mark.parametrize("ave", AVES)
def test_ovo_faz_bolo_igual_ao_de_galinha(arquivos, ave):
    receita = arquivos[f"BP/recipes/bolo_com_ovo_de_{ave}.json"]["minecraft:recipe_shaped"]
    assert receita["description"]["identifier"] == f"bichos:bolo_com_ovo_de_{ave}"
    assert receita["pattern"] == ["AAA", "BEB", "CCC"]
    assert receita["key"] == {
        "A": {"item": "minecraft:bucket", "data": 1},
        "B": {"item": "minecraft:sugar"},
        "C": {"item": "minecraft:wheat"},
        "E": {"item": f"bichos:ovo_de_{ave}"},
    }
    # o bolo devolve os 3 baldes vazios, como no jogo
    assert receita["result"] == [{"item": "minecraft:cake"}, {"item": "minecraft:bucket", "count": 3, "data": 0}]
    assert receita["unlock"]


@pytest.mark.parametrize("ave", AVES)
def test_ovo_faz_torta_de_abobora(arquivos, ave):
    receita = arquivos[f"BP/recipes/torta_com_ovo_de_{ave}.json"]["minecraft:recipe_shapeless"]
    assert sorted(i["item"] for i in receita["ingredients"]) == [
        f"bichos:ovo_de_{ave}", "minecraft:pumpkin", "minecraft:sugar"]
    assert receita["result"] == {"item": "minecraft:pumpkin_pie"}
    assert receita["unlock"]


# --- Ganso ladrão --------------------------------------------------------------

def test_ganso_fica_travesso_de_vez_em_quando(arquivos):
    """Calmo e travesso se revezam, cada um com o seu relógio: dois relógios juntos no mesmo bicho brigam."""
    ganso = arquivos["BP/entities/ganso.json"]["minecraft:entity"]
    relogio = ganso["component_groups"]["bichos:calmo"]["minecraft:timer"]
    assert relogio["looping"] is False
    assert relogio["time"] == [180, 420]
    assert relogio["time_down_event"] == {"event": "bichos:ficou_travesso", "target": "self"}
    assert ganso["events"]["bichos:ficou_travesso"] == {
        "add": {"component_groups": ["bichos:travesso"]}, "remove": {"component_groups": ["bichos:calmo"]}}
    assert ganso["events"]["bichos:sossegou"] == {
        "add": {"component_groups": ["bichos:calmo"]}, "remove": {"component_groups": ["bichos:travesso"]}}
    # o adulto começa calmo, tanto o que nasce no mundo quanto o filhote que cresce
    assert "bichos:calmo" in ganso["events"]["bichos:nasce_adulto"]["add"]["component_groups"]
    assert "bichos:calmo" in ganso["events"]["minecraft:ageable_grow_up"]["add"]["component_groups"]
    assert "minecraft:timer" not in ganso["component_groups"]["bichos:adulto"]


def test_ganso_travesso_pega_item_e_foge_do_jogador(arquivos):
    travesso = arquivos["BP/entities/ganso.json"]["minecraft:entity"]["component_groups"]["bichos:travesso"]
    assert travesso["minecraft:behavior.pickup_items"]["max_dist"] == 6
    fugir = travesso["minecraft:behavior.avoid_mob_type"]["entity_types"]
    assert fugir[0]["filters"] == {"test": "is_family", "subject": "other", "value": "player"}
    assert travesso["minecraft:timer"] == {
        "looping": False, "time": 25, "time_down_event": {"event": "bichos:sossegou", "target": "self"}}


def test_ganso_troca_o_que_roubou_por_semente_e_solta_ao_morrer(arquivos):
    comp = arquivos["BP/entities/ganso.json"]["minecraft:entity"]["components"]
    dividir = comp["minecraft:shareables"]
    assert dividir["all_items"] is True and dividir["all_items_max_amount"] == 1
    # semente tem prioridade 0 (a maior): jogada perto dele, ele larga o que roubou para pegar
    assert {i["item"] for i in dividir["items"] if i["priority"] == 0} == {f"minecraft:{s}" for s in c.SEMENTES}
    assert comp["minecraft:equipment"]["slot_drop_chance"] == [{"slot": "slot.weapon.mainhand", "drop_chance": 1.0}]


def test_pato_nao_rouba(arquivos):
    assert "pickup_items" not in json.dumps(arquivos["BP/entities/pato.json"])


# --- Ovo cozido e omelete ------------------------------------------------------

@pytest.mark.parametrize("ovo", ["minecraft:egg", "bichos:ovo_de_pato", "bichos:ovo_de_ganso"])
def test_qualquer_ovo_cozinha(arquivos, ovo):
    receitas = [r["minecraft:recipe_furnace"] for k, r in arquivos.items()
                if k.startswith("BP/recipes/") and "minecraft:recipe_furnace" in r]
    receita = next(r for r in receitas if r["input"] == ovo)
    assert receita["output"] == "bichos:ovo_cozido"
    assert receita["tags"] == ["furnace", "smoker", "campfire", "soul_campfire"]


@pytest.mark.parametrize("item, fome, saturacao", [("ovo_cozido", 3, 0.6), ("omelete", 8, 0.8)])
def test_comida_de_ovo(arquivos, item, fome, saturacao):
    comp = arquivos[f"BP/items/{item}.json"]["minecraft:item"]["components"]
    assert comp["minecraft:food"] == {"nutrition": fome, "saturation_modifier": saturacao}
    assert comp["minecraft:use_animation"] == "eat"
    assert "minecraft:is_meat" not in comp["minecraft:tags"]["tags"]


def test_omelete_leva_dois_ovos_cozidos_e_cogumelo(arquivos):
    receita = arquivos["BP/recipes/omelete.json"]["minecraft:recipe_shapeless"]
    assert sorted((i["item"], i.get("count", 1)) for i in receita["ingredients"]) == [
        ("bichos:ovo_cozido", 2), ("minecraft:brown_mushroom", 1)]
    assert receita["result"] == {"item": "bichos:omelete", "count": 1}


def test_nomes_dos_pratos_de_ovo(arquivos):
    lang = arquivos["RP/texts/pt_BR.lang"].splitlines()
    assert "item.bichos:ovo_cozido.name=Ovo cozido" in lang
    assert "item.bichos:omelete.name=Omelete" in lang


# --- Pato pescador -------------------------------------------------------------

def test_pato_na_agua_pesca_peixe_de_vez_em_quando(arquivos):
    pato = arquivos["BP/entities/pato.json"]
    peixe = _botar(pato, "minecraft:cod")
    assert (peixe["min_wait_time"], peixe["max_wait_time"]) == (240, 480)
    assert peixe["spawn_sound"] == "splash"
    assert {"test": "bool_property", "domain": "bichos:nadando", "value": True} in peixe["filters"]["all_of"]


def test_ganso_nao_pesca(arquivos):
    entradas = _grupo(arquivos["BP/entities/ganso.json"], "bichos:adulto")["minecraft:spawn_entity"]["entities"]
    assert [e["spawn_item"] for e in entradas] == ["bichos:ovo_de_ganso", "bichos:ovo_de_ouro"]


def test_pato_e_ganso_nao_sao_da_mesma_familia(arquivos):
    """O filhote de pato ia atrás do ganso: a família bichos_ave, dos dois, fazia o ganso
    passar por mãe. Só "mob" fica em comum, como vaca e ovelha."""
    familia = {ave: set(arquivos[f"BP/entities/{ave}.json"]["minecraft:entity"]["components"]
                        ["minecraft:type_family"]["family"]) for ave in AVES}
    assert familia["pato"] & familia["ganso"] == {"mob"}


@pytest.mark.parametrize("ave", AVES)
def test_plana_quando_cai(arquivos, ave):
    """Como a galinha: caindo, ganha queda lenta sem as bolinhas do efeito; ao pousar, perde."""
    entidade = arquivos[f"BP/entities/{ave}.json"]["minecraft:entity"]
    assert entidade["description"]["properties"]["bichos:planando"] == {
        "type": "bool", "default": False, "client_sync": False}
    sensor = {t["event"]: t["filters"]["all_of"]
              for t in entidade["components"]["minecraft:environment_sensor"]["triggers"]}
    cair = sensor["bichos:comecou_a_cair"]
    assert {"test": "vertical_speed", "operator": "<", "value": -2.0} in cair
    assert {"test": "in_water", "value": False} in cair
    assert {"test": "bool_property", "domain": "bichos:planando", "value": False} in cair
    pousar = sensor["bichos:pousou"]
    assert {"test": "bool_property", "domain": "bichos:planando", "value": True} in pousar

    grupos = entidade["component_groups"]
    assert grupos["bichos:planando"]["minecraft:spell_effects"] == {"add_effects": [{
        "effect": "slow_falling", "duration": 30, "visible": False, "display_on_screen_animation": False}]}
    assert grupos["bichos:pousado"]["minecraft:spell_effects"] == {"remove_effects": ["slow_falling"]}

    eventos = entidade["events"]
    assert eventos["bichos:comecou_a_cair"] == {
        "add": {"component_groups": ["bichos:planando"]},
        "remove": {"component_groups": ["bichos:pousado"]},
        "set_property": {"bichos:planando": True}}
    assert eventos["bichos:pousou"] == {
        "add": {"component_groups": ["bichos:pousado"]},
        "remove": {"component_groups": ["bichos:planando"]},
        "set_property": {"bichos:planando": False}}


# --- Dormir à noite ---------------------------------------------------------

@pytest.mark.parametrize("ave", AVES)
def test_dorme_a_noite(arquivos, ave):
    """À noite entra um cochilo como o da raposa; o sensor só dispara quando vira o dia ou a noite."""
    entidade = arquivos[f"BP/entities/{ave}.json"]["minecraft:entity"]
    assert entidade["description"]["properties"]["bichos:noite"] == {
        "type": "bool", "default": False, "client_sync": False}
    sensor = {t["event"]: t["filters"]["all_of"]
              for t in entidade["components"]["minecraft:environment_sensor"]["triggers"]}
    assert sensor["bichos:anoiteceu"] == [
        {"test": "is_daytime", "value": False},
        {"test": "bool_property", "domain": "bichos:noite", "value": False}]
    assert sensor["bichos:amanheceu"] == [
        {"test": "is_daytime", "value": True},
        {"test": "bool_property", "domain": "bichos:noite", "value": True}]
    cochilo = entidade["component_groups"]["bichos:dormindo"]["minecraft:behavior.nap"]
    assert {"test": "on_ground", "value": True} in cochilo["can_nap_filters"]["all_of"]
    assert {"test": "in_water", "value": False} in cochilo["can_nap_filters"]["all_of"]
    acordar_nao = cochilo["wake_mob_exceptions"]["any_of"]
    for outro in ("pato", "ganso"):
        assert {"test": "is_family", "subject": "other", "value": outro} in acordar_nao
    assert {"test": "is_sneaking", "subject": "other", "value": True} in acordar_nao
    eventos = entidade["events"]
    assert eventos["bichos:anoiteceu"] == {
        "add": {"component_groups": ["bichos:dormindo"]}, "set_property": {"bichos:noite": True}}
    assert eventos["bichos:amanheceu"] == {
        "remove": {"component_groups": ["bichos:dormindo"]}, "set_property": {"bichos:noite": False}}


# --- Ganso dos ovos de ouro -------------------------------------------------

def test_ganso_bota_ovo_de_ouro_muito_de_vez_em_quando(arquivos):
    ouro = _botar(arquivos["BP/entities/ganso.json"], "bichos:ovo_de_ouro")
    assert (ouro["min_wait_time"], ouro["max_wait_time"]) == (3600, 7200)
    assert ouro["spawn_sound"] == "plop"


def test_pato_nao_bota_ovo_de_ouro(arquivos):
    assert "ovo_de_ouro" not in json.dumps(arquivos["BP/entities/pato.json"])


def test_ovo_de_ouro_vira_barra_de_ouro(arquivos):
    item = arquivos["BP/items/ovo_de_ouro.json"]["minecraft:item"]
    assert item["components"]["minecraft:display_name"]["value"] == "Ovo de ouro"
    assert "minecraft:projectile" not in item["components"]  # não é de jogar
    receita = arquivos["BP/recipes/ovo_de_ouro_na_fornalha.json"]["minecraft:recipe_furnace"]
    assert receita["input"] == "bichos:ovo_de_ouro"
    assert receita["output"] == "minecraft:gold_ingot"
    assert set(receita["tags"]) >= {"furnace", "blast_furnace"}
    assert "item.bichos:ovo_de_ouro.name=Golden Egg" in arquivos["RP/texts/en_US.lang"]


# --- Ganso de estimação -----------------------------------------------------

@pytest.mark.parametrize("ave", AVES)
def test_adulto_e_domado_com_pao(arquivos, ave):
    """Pão e não semente: semente já serve para cruzar e para atrair."""
    bicho = arquivos[f"BP/entities/{ave}.json"]["minecraft:entity"]
    domar = bicho["component_groups"]["bichos:selvagem"]["minecraft:tameable"]
    assert domar == {"probability": 0.33, "tame_items": ["bread"],
                     "tame_event": {"event": "bichos:foi_domado", "target": "self"}}
    assert "bichos:selvagem" in bicho["events"]["bichos:nasce_adulto"]["add"]["component_groups"]
    assert "bichos:selvagem" in bicho["events"]["minecraft:ageable_grow_up"]["add"]["component_groups"]


def test_ganso_domado_segue_e_defende_o_dono(arquivos):
    ganso = arquivos["BP/entities/ganso.json"]["minecraft:entity"]
    domado = ganso["component_groups"]["bichos:domado"]
    for componente in ("minecraft:is_tamed", "minecraft:persistent", "minecraft:sittable",
                       "minecraft:behavior.stay_while_sitting", "minecraft:behavior.follow_owner",
                       "minecraft:behavior.owner_hurt_by_target", "minecraft:behavior.owner_hurt_target"):
        assert componente in domado, componente
    # domado não fica mais travesso: não foge do dono nem rouba
    assert ganso["events"]["bichos:foi_domado"] == {
        "add": {"component_groups": ["bichos:domado"]},
        "remove": {"component_groups": ["bichos:selvagem", "bichos:calmo", "bichos:travesso"]}}


def test_pato_domado_segue_e_senta_mas_nao_briga(arquivos):
    """O pato não tem bicada de ataque: defender o dono fica só com o ganso."""
    pato = arquivos["BP/entities/pato.json"]["minecraft:entity"]
    domado = pato["component_groups"]["bichos:domado"]
    assert set(domado) == {"minecraft:is_tamed", "minecraft:persistent", "minecraft:sittable",
                           "minecraft:behavior.stay_while_sitting", "minecraft:behavior.follow_owner"}
    assert pato["events"]["bichos:foi_domado"] == {
        "add": {"component_groups": ["bichos:domado"]},
        "remove": {"component_groups": ["bichos:selvagem"]}}


# --- Gravata e cartola ------------------------------------------------------

def _pecas(arquivos, ave):
    controle = arquivos[f"RP/render_controllers/{ave}.json"]["render_controllers"][f"controller.render.bichos.{ave}"]
    return controle["part_visibility"]


def test_gravata_so_aparece_em_quem_foi_domado(arquivos):
    """q.has_owner é o que o lobo do jogo usa para mostrar a coleira."""
    assert _pecas(arquivos, "ganso") == [{"*": True}, {"bowtie": "q.has_owner"}]
    assert {"bowtie": "q.has_owner"} in _pecas(arquivos, "pato")


def test_cartola_do_pato_tem_uma_para_cada_tamanho_de_cabeca(arquivos):
    """A cabeça do filhote é um pouco mais baixa que a do adulto."""
    assert _pecas(arquivos, "pato") == [
        {"*": True}, {"bowtie": "q.has_owner"},
        {"cartola": "q.property('bichos:cartola') && !q.is_baby"},
        {"cartola_filhote": "q.property('bichos:cartola') && q.is_baby"}]


def test_um_em_cada_dez_patos_nasce_de_cartola(arquivos):
    pato = arquivos["BP/entities/pato.json"]["minecraft:entity"]
    assert pato["description"]["properties"]["bichos:cartola"] == {
        "type": "bool", "default": False, "client_sync": True}
    eventos = pato["events"]
    assert eventos["bichos:sortear_cartola"] == {"randomize": [
        {"weight": 1, "trigger": "bichos:ganhou_cartola"},
        {"weight": 9, "set_property": {"bichos:cartola": False}}]}
    assert eventos["bichos:ganhou_cartola"] == {"set_property": {"bichos:cartola": True}}
    # no mundo, e também de ovo ou de cruzamento
    assert {"trigger": "bichos:sortear_cartola"} in eventos["minecraft:entity_spawned"]["sequence"]
    assert eventos["minecraft:entity_born"]["trigger"] == "bichos:sortear_cartola"


def test_ganso_nao_usa_cartola(arquivos):
    assert "cartola" not in json.dumps([arquivos["BP/entities/ganso.json"], arquivos["RP/render_controllers/ganso.json"]])


# --- Pato assustado voa -----------------------------------------------------

def test_pato_que_apanha_da_uma_voadinha(arquivos):
    """Levitação curta e invisível; na descida, o planar segura a queda."""
    pato = arquivos["BP/entities/pato.json"]["minecraft:entity"]
    gatilhos = pato["components"]["minecraft:damage_sensor"]["triggers"]
    assert gatilhos[0] == {"cause": "fall", "deals_damage": "no"}
    for causa in ("entity_attack", "projectile"):
        assert {"cause": causa, "deals_damage": "yes",
                "on_damage": {"event": "bichos:assustou", "target": "self"}} in gatilhos
    assert pato["component_groups"]["bichos:voando"]["minecraft:spell_effects"] == {"add_effects": [{
        "effect": "levitation", "duration": 1, "amplifier": 3, "visible": False,
        "display_on_screen_animation": False}]}
    # tira e põe de novo: o spell_effects só age quando o grupo entra
    assert pato["events"]["bichos:assustou"] == {"sequence": [
        {"remove": {"component_groups": ["bichos:voando"]}},
        {"add": {"component_groups": ["bichos:voando"]}}]}


def test_ganso_nao_voa_quando_apanha(arquivos):
    assert "bichos:voando" not in arquivos["BP/entities/ganso.json"]["minecraft:entity"]["component_groups"]

"""Tudo o que é nosso no addon: comportamento, itens, receitas, drops, nascimento e o lado visual.

Os modelos, animações, texturas e sons vêm do Naturalist (bichos/importar.py, em vendor/).
Aqui só se referencia o que o importador grava, com os nomes que ele dá.
"""

SEMENTES = ["wheat_seeds", "beetroot_seeds", "melon_seeds", "pumpkin_seeds", "pitcher_pod", "torchflower_seeds"]

# "original" é o nome do bicho no Naturalist: o importador mantém geometry.bichos.<original>,
# animation.bichos.<original>.* e controller.animation.bichos.<original>.*
AVES = {
    "pato": {
        "original": "duck",
        "nome": "Pato",
        "nome_en": "Duck",
        "vida": 4,
        "caixa": {"width": 0.5, "height": 0.7},
        "biomas": ["plains", "forest", "river"],
        "cores": ["pato"],
        "cru": (2, 0.3),
        "assado": (6, 0.6),
    },
    "ganso": {
        "original": "goose",
        "nome": "Ganso",
        "nome_en": "Goose",
        "vida": 8,
        "caixa": {"width": 0.55, "height": 1.0},
        "biomas": ["plains", "river"],
        "cores": ["canadense", "branco"],
        "cru": (3, 0.3),
        "assado": (8, 0.8),
    },
}

FRANGANTO = (16, 1.2)  # a saturação da cenoura dourada, a mais alta do jogo
OVO_COZIDO = (3, 0.6)
OMELETE = (8, 0.8)

# monstros que o ganso adulto enfrenta; creeper, enderman e piglin zumbi ficam de fora
# porque mexer com eles estraga a fazenda
GUARDA_CONTRA = ["zombie", "skeleton", "spider", "illager", "fox"]  # fox: a raposa caça galinha

PASTA_TEXTURAS = "textures/bichos"
FORMATO_ITEM = "1.21.90"
FORMATO_ENTIDADE = "1.21.70"


# --- Comportamento (BP) ----------------------------------------------------

def _componentes_comuns(ave, a):
    return {
        "minecraft:type_family": {"family": [ave, "mob"]},
        "minecraft:health": {"value": a["vida"], "max": a["vida"]},
        "minecraft:collision_box": a["caixa"],
        "minecraft:movement": {"value": 0.25},
        "minecraft:movement.basic": {},
        "minecraft:jump.static": {},
        "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_damage_blocks": True},
        "minecraft:can_climb": {},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
        # respira na água: o filhote boiando com a cabeça na água se afogava (bolha e gemido)
        "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True},
        "minecraft:nameable": {},
        "minecraft:leashable": {"soft_distance": 4.0, "hard_distance": 6.0, "max_distance": 10.0},
        "minecraft:balloonable": {"mass": 0.5},
        # o mesmo da galinha: só some sem nome nem coleira, no escuro, parado e longe de todos
        "minecraft:despawn": {"filters": [{"all_of": [
            {"test": "is_persistent", "value": False},
            {"test": "light_level", "operator": "<", "value": 8},
            {"test": "inactivity_timer", "subject": "self", "value": 600},
            {"test": "random_chance", "value": 50},
            {"test": "distance_to_nearest_player", "operator": ">", "value": 54},
        ]}]},
        "minecraft:conditional_bandwidth_optimization": {},
        "minecraft:is_hidden_when_invisible": {},
        "minecraft:game_event_movement_tracking": {"emit_flap": True},
        # ave não se machuca caindo, como a galinha
        "minecraft:damage_sensor": {"triggers": {"cause": "fall", "deals_damage": "no"}},
        "minecraft:hurt_on_condition": {"damage_conditions": [{
            "filters": {"test": "in_lava", "subject": "self", "operator": "==", "value": True},
            "cause": "lava", "damage_per_tick": 4}]},
        "minecraft:environment_sensor": {"triggers": [
            {"filters": {"all_of": [
                {"test": "in_water"},
                {"test": "bool_property", "domain": "bichos:nadando", "value": False}]},
             "event": "bichos:entrou_na_agua"},
            # na beira está na água e no chão ao mesmo tempo: só sai pisando fora da água
            {"filters": {"all_of": [
                {"test": "in_water", "value": False},
                {"test": "on_ground"},
                {"test": "bool_property", "domain": "bichos:nadando", "value": True}]},
             "event": "bichos:saiu_da_agua"},
            # planar como a galinha: caindo, ganha queda lenta; o jogo não dá isso a bicho de addon
            {"filters": {"all_of": [
                {"test": "vertical_speed", "operator": "<", "value": -2.0},
                {"test": "in_water", "value": False},
                {"test": "bool_property", "domain": "bichos:planando", "value": False}]},
             "event": "bichos:comecou_a_cair"},
            {"filters": {"all_of": [
                {"test": "bool_property", "domain": "bichos:planando", "value": True},
                {"any_of": [{"test": "on_ground"}, {"test": "in_water"}]}]},
             "event": "bichos:pousou"},
            # dormir à noite: a propriedade bichos:noite faz disparar só quando vira o dia ou a noite
            {"filters": {"all_of": [
                {"test": "is_daytime", "value": False},
                {"test": "bool_property", "domain": "bichos:noite", "value": False}]},
             "event": "bichos:anoiteceu"},
            {"filters": {"all_of": [
                {"test": "is_daytime", "value": True},
                {"test": "bool_property", "domain": "bichos:noite", "value": True}]},
             "event": "bichos:amanheceu"},
        ]},
        "minecraft:behavior.float": {"priority": 0},
        "minecraft:behavior.tempt": {"priority": 4, "speed_multiplier": 1.0, "items": SEMENTES},
        "minecraft:behavior.random_stroll": {"priority": 6, "speed_multiplier": 1.0},
        "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 6, "look_time": {"min": 1, "max": 2}},
        "minecraft:behavior.random_look_around": {"priority": 8},
    }


def _o_que_o_adulto_solta(ave):
    sem_ninguem_montado = {"test": "rider_count", "subject": "self", "operator": "==", "value": 0}
    entradas = [{
        "min_wait_time": 300,
        "max_wait_time": 600,
        "spawn_sound": "plop",
        "spawn_item": f"bichos:ovo_de_{ave}",
        "filters": sem_ninguem_montado,
    }]
    if ave == "pato":
        # pato pescador: nadando, de vez em quando mergulha e traz um peixe
        entradas.append({
            "min_wait_time": 240,
            "max_wait_time": 480,
            "spawn_sound": "splash",
            "spawn_item": "minecraft:cod",
            "filters": {"all_of": [
                sem_ninguem_montado,
                {"test": "bool_property", "domain": "bichos:nadando", "value": True}]},
        })
    if ave == "ganso":
        # o ganso dos ovos de ouro: uma vez a cada uma ou duas horas de jogo
        entradas.append({
            "min_wait_time": 3600,
            "max_wait_time": 7200,
            "spawn_sound": "plop",
            "spawn_item": "bichos:ovo_de_ouro",
            "filters": sem_ninguem_montado,
        })
    return entradas


def _grupos(ave):
    return {
        # o spell_effects age só quando o grupo entra, por isso um grupo para pôr e outro para tirar
        "bichos:planando": {"minecraft:spell_effects": {"add_effects": [{
            "effect": "slow_falling", "duration": 30, "visible": False, "display_on_screen_animation": False}]}},
        "bichos:pousado": {"minecraft:spell_effects": {"remove_effects": ["slow_falling"]}},
        # o cochilo da raposa, à noite; o ganso tem animação de dormir e o pato senta
        "bichos:dormindo": {"minecraft:behavior.nap": {
            "priority": 5, "cooldown_min": 2.0, "cooldown_max": 7.0,
            "mob_detect_dist": 6.0, "mob_detect_height": 3.0,
            "can_nap_filters": {"all_of": [
                {"test": "on_ground", "value": True},
                {"test": "in_water", "value": False}]},
            "wake_mob_exceptions": {"any_of": [
                {"test": "is_family", "subject": "other", "value": "pato"},
                {"test": "is_family", "subject": "other", "value": "ganso"},
                {"test": "is_sneaking", "subject": "other", "value": True}]},
        }},
        "bichos:filhote": {
            "minecraft:is_baby": {},
            "minecraft:scale": {"value": 0.5},
            "minecraft:ageable": {
                "duration": 1200,
                "feed_items": SEMENTES,
                "grow_up": {"event": "minecraft:ageable_grow_up", "target": "self"},
            },
            # gruda na mãe: segue ela antes de ir atrás de semente ou passear, na terra e na água
            "minecraft:behavior.follow_parent": {"priority": 3, "speed_multiplier": 1.25},
        },
        "bichos:adulto": {
            "minecraft:experience_reward": {
                "on_bred": "Math.Random(1,7)",
                "on_death": "query.last_hit_by_player ? Math.Random(1,3) : 0",
            },
            "minecraft:loot": {"table": f"loot_tables/entities/{ave}.json"},
            "minecraft:behavior.breed": {"priority": 3},
            "minecraft:breedable": {
                "require_tame": False,
                "breed_items": SEMENTES,
                "breeds_with": {
                    "mate_type": f"bichos:{ave}",
                    "baby_type": f"bichos:{ave}",
                    "breed_event": {"event": "minecraft:entity_born", "target": "baby"},
                },
            },
            "minecraft:spawn_entity": {"entities": _o_que_o_adulto_solta(ave)},
        },
    }


def _eventos(ave, a):
    nasce_adulto = {"add": {"component_groups": ["bichos:adulto"]}}
    eventos = {
        "minecraft:entity_spawned": {"randomize": [
            {"weight": 95, "trigger": "bichos:nasce_adulto"},
            {"weight": 5, "add": {"component_groups": ["bichos:filhote"]}},
        ]},
        "bichos:nasce_adulto": nasce_adulto,
        "minecraft:entity_born": {"add": {"component_groups": ["bichos:filhote"]}},
        "minecraft:ageable_grow_up": {
            "add": {"component_groups": ["bichos:adulto"]},
            "remove": {"component_groups": ["bichos:filhote"]},
        },
        # boiar fica com o behavior.float, como a galinha; isto só troca a animação
        "bichos:entrou_na_agua": {"set_property": {"bichos:nadando": True}},
        "bichos:saiu_da_agua": {"set_property": {"bichos:nadando": False}},
        "bichos:comecou_a_cair": {
            "add": {"component_groups": ["bichos:planando"]},
            "remove": {"component_groups": ["bichos:pousado"]},
            "set_property": {"bichos:planando": True}},
        "bichos:pousou": {
            "add": {"component_groups": ["bichos:pousado"]},
            "remove": {"component_groups": ["bichos:planando"]},
            "set_property": {"bichos:planando": False}},
        "bichos:anoiteceu": {"add": {"component_groups": ["bichos:dormindo"]}, "set_property": {"bichos:noite": True}},
        "bichos:amanheceu": {"remove": {"component_groups": ["bichos:dormindo"]}, "set_property": {"bichos:noite": False}},
    }
    if len(a["cores"]) > 1:
        _sortear_ao_nascer(eventos, "bichos:sortear_cor", [
            {"weight": 1, "set_property": {"bichos:cor": i}} for i in range(len(a["cores"]))])
    return eventos


def _ganso_de_guarda(grupos):
    """O ganso adulto vê um monstro perto e vai para cima; o bravo chama os gansos de perto."""
    grupos["bichos:adulto"]["minecraft:behavior.nearest_attackable_target"] = {
        "priority": 3,
        "must_see": True,
        "within_radius": 10,
        "reselect_targets": True,
        "entity_types": [{
            "filters": {"any_of": [
                {"test": "is_family", "subject": "other", "value": f} for f in GUARDA_CONTRA]},
            "max_dist": 10,
        }],
    }


def _ganso_ladrao(componentes, grupos):
    """De vez em quando o ganso fica travesso por uns segundos: pega o que achar no chão e
    foge do jogador. Jogando semente perto, ele larga o que roubou para pegar a semente."""
    componentes["minecraft:shareables"] = {
        "all_items": True,
        "all_items_max_amount": 1,
        "items": [{"item": f"minecraft:{s}", "max_amount": 1, "priority": 0} for s in SEMENTES],
    }
    # o que ele segura cai quando morre, como a raposa
    componentes["minecraft:equipment"] = {
        "slot_drop_chance": [{"slot": "slot.weapon.mainhand", "drop_chance": 1.0}]}
    grupos["bichos:calmo"] = {
        "minecraft:timer": {
            "looping": False, "time": [180, 420], "randomInterval": True,
            "time_down_event": {"event": "bichos:ficou_travesso", "target": "self"}},
    }
    grupos["bichos:travesso"] = {
        "minecraft:behavior.pickup_items": {
            "priority": 2, "max_dist": 6, "goal_radius": 2, "speed_multiplier": 1.2},
        "minecraft:behavior.avoid_mob_type": {
            "priority": 3,
            "entity_types": [{
                "filters": {"test": "is_family", "subject": "other", "value": "player"},
                "max_dist": 8, "walk_speed_multiplier": 1.3, "sprint_speed_multiplier": 1.6}],
        },
        "minecraft:timer": {
            "looping": False, "time": 25,
            "time_down_event": {"event": "bichos:sossegou", "target": "self"}},
    }


def _de_estimacao(grupos, eventos, defende, larga=()):
    """Domado com pão (semente já serve para cruzar e atrair): segue o dono e senta quando
    mandam. Quem defende também bica quem bate no dono ou em quem o dono bate.
    `larga` são os grupos que saem ao domar, além do de selvagem."""
    grupos["bichos:selvagem"] = {"minecraft:tameable": {
        "probability": 0.33, "tame_items": ["bread"],
        "tame_event": {"event": "bichos:foi_domado", "target": "self"}}}
    grupos["bichos:domado"] = {
        "minecraft:is_tamed": {},
        "minecraft:persistent": {},
        "minecraft:sittable": {},
        "minecraft:behavior.stay_while_sitting": {"priority": 2},
        "minecraft:behavior.follow_owner": {
            "priority": 4, "speed_multiplier": 1.2, "start_distance": 10, "stop_distance": 2,
            "post_teleport_distance": 1},
    }
    if defende:
        grupos["bichos:domado"]["minecraft:behavior.owner_hurt_by_target"] = {"priority": 1}
        grupos["bichos:domado"]["minecraft:behavior.owner_hurt_target"] = {"priority": 2}
    eventos["bichos:foi_domado"] = {
        "add": {"component_groups": ["bichos:domado"]},
        "remove": {"component_groups": ["bichos:selvagem", *larga]}}
    eventos["bichos:nasce_adulto"]["add"]["component_groups"].append("bichos:selvagem")
    eventos["minecraft:ageable_grow_up"]["add"]["component_groups"].append("bichos:selvagem")


def _sortear_ao_nascer(eventos, nome, sorteio):
    """Sorteia quando nasce no mundo, e também o filhote de ovo ou de cruzamento."""
    eventos[nome] = {"randomize": sorteio}
    eventos["minecraft:entity_spawned"] = {
        "sequence": [eventos["minecraft:entity_spawned"], {"trigger": nome}]}
    eventos["minecraft:entity_born"]["trigger"] = nome


def _pato_de_cartola(propriedades, eventos):
    """1 em cada 10 patos nasce de cartola e fica com ela para sempre."""
    propriedades["bichos:cartola"] = {"type": "bool", "default": False, "client_sync": True}
    eventos["bichos:ganhou_cartola"] = {"set_property": {"bichos:cartola": True}}
    _sortear_ao_nascer(eventos, "bichos:sortear_cartola", [
        {"weight": 1, "trigger": "bichos:ganhou_cartola"},
        {"weight": 9, "set_property": {"bichos:cartola": False}}])


def _pato_assustado(componentes, grupos, eventos):
    """Apanhou: sobe um pouco com levitação curta e invisível, e o planar segura a descida."""
    componentes["minecraft:damage_sensor"] = {"triggers": [
        componentes["minecraft:damage_sensor"]["triggers"],
        *({"cause": causa, "deals_damage": "yes", "on_damage": {"event": "bichos:assustou", "target": "self"}}
          for causa in ("entity_attack", "projectile")),
    ]}
    grupos["bichos:voando"] = {"minecraft:spell_effects": {"add_effects": [{
        "effect": "levitation", "duration": 1, "amplifier": 3, "visible": False,
        "display_on_screen_animation": False}]}}
    # tira e põe de novo: o spell_effects só age quando o grupo entra
    eventos["bichos:assustou"] = {"sequence": [
        {"remove": {"component_groups": ["bichos:voando"]}},
        {"add": {"component_groups": ["bichos:voando"]}}]}


def entidade(ave):
    a = AVES[ave]
    propriedades = {"bichos:nadando": {"type": "bool", "default": False, "client_sync": True},
                    "bichos:planando": {"type": "bool", "default": False, "client_sync": False},
                    "bichos:noite": {"type": "bool", "default": False, "client_sync": False}}
    if len(a["cores"]) > 1:
        propriedades["bichos:cor"] = {
            "type": "int", "range": [0, len(a["cores"]) - 1], "default": 0, "client_sync": True}
    componentes = _componentes_comuns(ave, a)
    grupos = _grupos(ave)
    if ave == "ganso":
        # Ganso manso que, se apanhar, fica bravo e bica; os gansos perto também ficam bravos.
        componentes["minecraft:attack"] = {"damage": 1}
        componentes["minecraft:behavior.hurt_by_target"] = {"priority": 1}
        componentes["minecraft:on_target_acquired"] = {"event": "bichos:ficou_bravo", "target": "self"}
        _ganso_de_guarda(grupos)
        _ganso_ladrao(componentes, grupos)
        grupos["bichos:bravo"] = {
            "minecraft:angry": {
                "duration": 20, "duration_delta": 12,
                "broadcast_anger": True, "broadcast_anger_on_being_attacked": True,
                "broadcast_range": 6, "broadcast_targets": ["ganso"],
                "calm_event": {"event": "bichos:acalmou", "target": "self"},
            },
            "minecraft:behavior.delayed_attack": {
                "priority": 2, "attack_duration": 0.53, "hit_delay_pct": 0.7,
                "reach_multiplier": 1.5, "speed_multiplier": 1.6, "track_target": False,
                "require_complete_path": True,
            },
            "minecraft:on_target_escape": {"event": "bichos:acalmou", "target": "self"},
        }
        eventos = _eventos(ave, a)
        eventos["bichos:ficou_bravo"] = {"add": {"component_groups": ["bichos:bravo"]}}
        eventos["bichos:acalmou"] = {"remove": {"component_groups": ["bichos:bravo"]}}
        eventos["bichos:ficou_travesso"] = {
            "add": {"component_groups": ["bichos:travesso"]}, "remove": {"component_groups": ["bichos:calmo"]}}
        eventos["bichos:sossegou"] = {
            "add": {"component_groups": ["bichos:calmo"]}, "remove": {"component_groups": ["bichos:travesso"]}}
        eventos["bichos:nasce_adulto"]["add"]["component_groups"].append("bichos:calmo")
        eventos["minecraft:ageable_grow_up"]["add"]["component_groups"].append("bichos:calmo")
        _de_estimacao(grupos, eventos, defende=True, larga=["bichos:calmo", "bichos:travesso"])
    else:
        componentes["minecraft:behavior.panic"] = {"priority": 1, "speed_multiplier": 1.5}
        eventos = _eventos(ave, a)
        _pato_assustado(componentes, grupos, eventos)
        _de_estimacao(grupos, eventos, defende=False)
        _pato_de_cartola(propriedades, eventos)
    return {
        "format_version": FORMATO_ENTIDADE,
        "minecraft:entity": {
            "description": {
                "identifier": f"bichos:{ave}",
                "is_spawnable": True,
                "is_summonable": True,
                "properties": propriedades,
            },
            "component_groups": grupos,
            "components": componentes,
            "events": eventos,
        },
    }


def entidade_do_ovo(ave):
    return {
        "format_version": FORMATO_ENTIDADE,
        "minecraft:entity": {
            # nome diferente do item: com o mesmo nome o jogo confundia os dois
            # sem runtime_identifier o jogo trata o ovo como bicho (tem vida, apanha, faz barulho de dano);
            # o da bola de neve tira a colisão e faz nascer na cabeça de quem joga
            "description": {"identifier": f"bichos:ovo_de_{ave}_jogado", "runtime_identifier": "minecraft:snowball",
                            "is_spawnable": False, "is_summonable": True},
            "components": {
                "minecraft:collision_box": {"width": 0.25, "height": 0.25},
                "minecraft:projectile": {
                    "on_hit": {
                        "impact_damage": {"damage": 0, "knockback": True, "destroy_on_hit": True},
                        # as mesmas chances do ovo de galinha
                        "spawn_chance": {
                            "first_spawn_chance": 8,
                            "second_spawn_chance": 32,
                            "first_spawn_count": 1,
                            "second_spawn_count": 4,
                            "spawn_definition": f"bichos:{ave}<minecraft:entity_born>",
                            "spawn_baby": True,
                        },
                        "remove_on_hit": {},
                        "particle_on_hit": {"particle_type": "iconcrack", "num_particles": 6,
                                            "on_entity_hit": True, "on_other_hit": True},
                    },
                    "power": 1.5,
                    "gravity": 0.03,
                    "angle_offset": 0.0,
                },
                "minecraft:physics": {},
                "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
            },
        },
    }


def regra_de_nascimento(ave):
    a = AVES[ave]
    return {
        "format_version": "1.8.0",
        "minecraft:spawn_rules": {
            "description": {"identifier": f"bichos:{ave}", "population_control": "animal"},
            # Uma condição só, como a galinha: no Naturalist eram 6 por bicho, uma por bioma,
            # com peso 22 cada, e elas se somavam (algumas até se repetiam) — por isso nascia demais.
            "conditions": [{
                "minecraft:spawns_on_surface": {},
                "minecraft:spawns_on_block_filter": "minecraft:grass",
                "minecraft:brightness_filter": {"min": 7, "max": 15, "adjust_for_weather": False},
                "minecraft:weight": {"default": 10},
                "minecraft:herd": {"min_size": 2, "max_size": 4},
                "minecraft:biome_filter": {"any_of": [
                    {"test": "has_biome_tag", "operator": "==", "value": b} for b in a["biomas"]]},
            }],
        },
    }


def loot(ave):
    return {"pools": [
        {"rolls": 1, "entries": [{
            "type": "item", "name": "minecraft:feather", "weight": 1,
            "functions": [
                {"function": "set_count", "count": {"min": 0, "max": 2}},
                {"function": "looting_enchant", "count": {"min": 0, "max": 1}},
            ]}]},
        {"rolls": 1, "entries": [{
            "type": "item", "name": f"bichos:{ave}_cru", "weight": 1,
            "functions": [
                # morreu pegando fogo: a carne já sai assada
                {"function": "furnace_smelt", "conditions": [
                    {"condition": "entity_properties", "entity": "this", "properties": {"on_fire": True}}]},
                {"function": "looting_enchant", "count": {"min": 0, "max": 1}},
            ]}]},
    ]}


# --- Itens e receitas ------------------------------------------------------

def _item(chave, nome, componentes, categoria):
    base = {
        "minecraft:display_name": {"value": nome},
        "minecraft:icon": {"textures": {"default": f"bichos_{chave}"}},
    }
    return {
        "format_version": FORMATO_ITEM,
        "minecraft:item": {
            "description": {"identifier": f"bichos:{chave}", "menu_category": categoria},
            "components": {**base, **componentes},
        },
    }


def _comida(fome, saturacao, assado, carne=True):
    tags = ["minecraft:is_food"] + (["minecraft:is_meat"] if carne else []) + \
        (["minecraft:is_cooked"] if assado else [])
    return {
        "minecraft:food": {"nutrition": fome, "saturation_modifier": saturacao},
        "minecraft:use_animation": "eat",
        "minecraft:use_modifiers": {"use_duration": 1.6},
        "minecraft:tags": {"tags": tags},
    }


COMIDA = {"category": "equipment", "group": "minecraft:itemGroup.name.cookedFood"}
COMIDA_CRUA = {"category": "nature", "group": "minecraft:itemGroup.name.rawFood"}
OVOS = {"category": "items"}  # o jogo não tem grupo de ovos (o do item_catalog é só o de ovo gerador)


def itens():
    saida = {}
    for ave, a in AVES.items():
        minusculo = a["nome"].lower()
        saida[f"{ave}_cru"] = _item(f"{ave}_cru", f"{a['nome']} cru", _comida(*a["cru"], False), COMIDA_CRUA)
        saida[f"{ave}_assado"] = _item(f"{ave}_assado", f"{a['nome']} assado", _comida(*a["assado"], True), COMIDA)
        saida[f"ovo_de_{ave}"] = _item(f"ovo_de_{ave}", f"Ovo de {minusculo}", {
            "minecraft:max_stack_size": 16,
            "minecraft:throwable": {"do_swing_animation": True, "launch_power_scale": 1.0, "max_launch_power": 1.0},
            # projectile também é o que deixa o dispensador lançar o ovo
            "minecraft:projectile": {"projectile_entity": f"bichos:ovo_de_{ave}_jogado", "minimum_critical_power": 1.25},
        }, OVOS)
    saida["ovo_de_ouro"] = _item("ovo_de_ouro", "Ovo de ouro", {"minecraft:max_stack_size": 16}, OVOS)
    saida["franganto"] = _item("franganto", "Franganto", _comida(*FRANGANTO, True), COMIDA)
    saida["ovo_cozido"] = _item("ovo_cozido", "Ovo cozido", _comida(*OVO_COZIDO, True, carne=False), COMIDA)
    saida["omelete"] = _item("omelete", "Omelete", _comida(*OMELETE, True, carne=False), COMIDA)
    return saida


FOGO = ["furnace", "smoker", "campfire", "soul_campfire"]


def _no_fogo(chave, entrada, saida):
    return {
        "format_version": "1.12",
        "minecraft:recipe_furnace": {
            "description": {"identifier": f"bichos:{chave}"},
            "tags": FOGO,
            "input": entrada,
            "output": saida,
        },
    }


def _receitas_com_ovo(ave):
    """O bolo e a torta do jogo só aceitam ovo de galinha: estas são as mesmas com o nosso ovo."""
    ovo = f"bichos:ovo_de_{ave}"
    bolo = {
        "format_version": "1.21.0",
        "minecraft:recipe_shaped": {
            "description": {"identifier": f"bichos:bolo_com_ovo_de_{ave}"},
            "tags": ["crafting_table"],
            "unlock": {"context": "AlwaysUnlocked"},
            "pattern": ["AAA", "BEB", "CCC"],
            "key": {
                "A": {"item": "minecraft:bucket", "data": 1},
                "B": {"item": "minecraft:sugar"},
                "C": {"item": "minecraft:wheat"},
                "E": {"item": ovo},
            },
            "result": [{"item": "minecraft:cake"}, {"item": "minecraft:bucket", "count": 3, "data": 0}],
        },
    }
    torta = {
        "format_version": "1.21.0",
        "minecraft:recipe_shapeless": {
            "description": {"identifier": f"bichos:torta_com_ovo_de_{ave}"},
            "tags": ["crafting_table"],
            "unlock": {"context": "AlwaysUnlocked"},
            "ingredients": [{"item": "minecraft:pumpkin"}, {"item": "minecraft:sugar"}, {"item": ovo}],
            "result": {"item": "minecraft:pumpkin_pie"},
        },
    }
    return bolo, torta


def receitas():
    saida = {}
    for ave in AVES:
        saida[f"{ave}_assado"] = _no_fogo(f"{ave}_assado", f"bichos:{ave}_cru", f"bichos:{ave}_assado")
        saida[f"bolo_com_ovo_de_{ave}"], saida[f"torta_com_ovo_de_{ave}"] = _receitas_com_ovo(ave)
        saida[f"ovo_cozido_de_{ave}"] = _no_fogo(f"ovo_cozido_de_{ave}", f"bichos:ovo_de_{ave}", "bichos:ovo_cozido")
    saida["ovo_de_ouro_na_fornalha"] = {
        "format_version": "1.12",
        "minecraft:recipe_furnace": {
            "description": {"identifier": "bichos:ovo_de_ouro_na_fornalha"},
            "tags": ["furnace", "blast_furnace"],
            "input": "bichos:ovo_de_ouro",
            # a fornalha só devolve um item: a barra vale as 9 pepitas
            "output": "minecraft:gold_ingot",
        },
    }
    saida["ovo_cozido_de_galinha"] = _no_fogo("ovo_cozido_de_galinha", "minecraft:egg", "bichos:ovo_cozido")
    saida["omelete"] = {
        "format_version": "1.21.0",
        "minecraft:recipe_shapeless": {
            "description": {"identifier": "bichos:omelete"},
            "tags": ["crafting_table"],
            "unlock": {"context": "AlwaysUnlocked"},
            "ingredients": [{"item": "bichos:ovo_cozido", "count": 2}, {"item": "minecraft:brown_mushroom"}],
            "result": {"item": "bichos:omelete", "count": 1},
        },
    }
    saida["franganto"] = {
        "format_version": "1.21.0",
        "minecraft:recipe_shapeless": {
            "description": {"identifier": "bichos:franganto"},
            "tags": ["crafting_table"],
            "unlock": {"context": "AlwaysUnlocked"},
            "ingredients": [
                {"item": "minecraft:cooked_chicken"},
                {"item": "bichos:pato_assado"},
                {"item": "bichos:ganso_assado"},
            ],
            "result": {"item": "bichos:franganto", "count": 1},
        },
    }
    return saida


# --- Visual (RP) -----------------------------------------------------------

def _texturas_da_ave(ave, a):
    texturas = {cor: f"{PASTA_TEXTURAS}/entity/{ave}/{cor}" for cor in a["cores"]}
    texturas["filhote"] = f"{PASTA_TEXTURAS}/entity/{ave}/filhote"
    return texturas


EFEITOS_DE_SOM = {
    "pato": {
        "swim": "bichos.duck.swim",
        "wing": "bichos.duck.wing",
        "step": "bichos.step.waterbird",
        "step_-6dB": "bichos.step.waterbird_-6dB",
        "step_-12dB": "bichos.step.waterbird_-12dB",
    },
    "ganso": {
        # a animação de nadar do ganso toca "swim"; o Naturalist esqueceu de dar um som a ela
        "swim": "bichos.duck.swim",
        "peck": "bichos.bird.peck",
        "angry": "bichos.goose.angry",
        "attack": "bichos.goose.attack",
        "step": "bichos.step.waterbird",
        "step_-6dB": "bichos.step.waterbird_-6dB",
        "step_-12dB": "bichos.step.waterbird_-12dB",
    },
}

# animações do Naturalist que cada bicho usa (nome curto -> identificador importado)
ANIMACOES = {
    "pato": {
        "main_controller": "controller.animation.bichos.duck.main",
        "flap_controller": "controller.animation.bichos.duck.flap",
        "look_at_target": "animation.bichos.look_at_target",
        "idle": "animation.bichos.duck.idle",
        "walk": "animation.bichos.duck.walk",
        "swim": "animation.bichos.duck.swim",
        "flap": "animation.bichos.duck.flap",
        "hurt": "animation.bichos.duck.hurt",
        "sit": "animation.bichos.duck.sit",
    },
    "ganso": {
        "general_controller": "controller.animation.bichos.goose.general_control",
        "attack_controller": "controller.animation.bichos.goose.attack_control",
        "look_at_target": "animation.bichos.look_at_target",
        "idle": "animation.bichos.goose.idle",
        "walk": "animation.bichos.goose.walk",
        "peck": "animation.bichos.goose.peck",
        "sleep": "animation.bichos.goose.sleep",
        "swim": "animation.bichos.goose.swim",
        "run": "animation.bichos.goose.run",
        "sit": "animation.bichos.goose.sit",
        "alarme_controller": "controller.animation.bichos.ganso.alarme",
    },
}

SCRIPTS = {
    "pato": {
        "initialize": ["v.wet = 0;"],
        "pre_animation": ["v.wet = q.is_shaking_wetness;"],
        "animate": ["main_controller", "flap_controller"],
    },
    "ganso": {
        # as faixas de velocidade que o controle do ganso usa para andar e correr
        "initialize": ["v.walk_lower_boundary = 0.005;", "v.walk_upper_boundary = 0.45;",
                       "v.running_lower_boundary = 0.558;",
                       # o ritmo da animação de andar acompanha a velocidade
                       "v.anim_speed_multiplier = 5.53125;", "v.anim_speed_movement_max = 0.55;"],
        "animate": ["general_controller", "attack_controller", "alarme_controller"],
    },
}


def controle_do_alarme():
    """O ganso grasna alto quando escolhe um alvo: um monstro que chegou perto ou quem bateu nele."""
    return {
        "format_version": "1.10.0",
        "animation_controllers": {"controller.animation.bichos.ganso.alarme": {
            "initial_state": "quieto",
            "states": {
                "quieto": {"transitions": [{"alerta": "q.has_target"}]},
                "alerta": {"sound_effects": [{"effect": "angry"}], "transitions": [{"quieto": "!q.has_target"}]},
            },
        }},
    }


def entidade_do_cliente(ave):
    a = AVES[ave]
    return {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": f"bichos:{ave}",
                "materials": {"default": "entity_alphatest"},
                "textures": _texturas_da_ave(ave, a),
                "geometry": {"default": f"geometry.bichos.{a['original']}"},
                "animations": ANIMACOES[ave],
                "scripts": SCRIPTS[ave],
                "render_controllers": [f"controller.render.bichos.{ave}"],
                "spawn_egg": {"texture": f"bichos_ovo_gerador_{ave}"},
                "sound_effects": EFEITOS_DE_SOM[ave],
            },
        },
    }


def controle_de_render(ave):
    a = AVES[ave]
    if len(a["cores"]) > 1:
        adulto = "Array.cores[q.property('bichos:cor')]"
        arrays = {"textures": {"Array.cores": [f"Texture.{c}" for c in a["cores"]]}}
    else:
        adulto = f"Texture.{a['cores'][0]}"
        arrays = {}
    controle = {
        "geometry": "Geometry.default",
        "materials": [{"*": "Material.default"}],
        "textures": [f"q.is_baby ? Texture.filhote : {adulto}"],
    }
    # a gravata já vem no modelo; q.has_owner é o que o lobo do jogo usa para mostrar a coleira
    pecas = [{"*": True}, {"bowtie": "q.has_owner"}]
    if ave == "pato":
        pecas += [{"cartola": "q.property('bichos:cartola') && !q.is_baby"},
                  {"cartola_filhote": "q.property('bichos:cartola') && q.is_baby"}]
    controle["part_visibility"] = pecas
    if arrays:
        controle = {"arrays": arrays, **controle}
    return {"format_version": "1.8.0", "render_controllers": {f"controller.render.bichos.{ave}": controle}}


def entidade_do_cliente_do_ovo(ave):
    return {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": f"bichos:ovo_de_{ave}_jogado",
                "materials": {"default": "egg"},
                "textures": {"default": f"{PASTA_TEXTURAS}/items/ovo_de_{ave}"},
                "geometry": {"default": "geometry.item_sprite"},
                "render_controllers": ["controller.render.item_sprite"],
                "animations": {"flying": "animation.actor.billboard"},
                "scripts": {"animate": ["flying"]},
            },
        },
    }


ICONES = [f"{ave}_{x}" for ave in AVES for x in ("cru", "assado")] + \
         [f"ovo_de_{ave}" for ave in AVES] + [f"ovo_gerador_{ave}" for ave in AVES] + ["franganto", "ovo_cozido", "omelete", "ovo_de_ouro"]


def atlas_de_itens():
    return {
        "resource_pack_name": "bichos",
        "texture_name": "atlas.items",
        "texture_data": {f"bichos_{i}": {"textures": f"{PASTA_TEXTURAS}/items/{i}"} for i in ICONES},
    }


def _nomes(idioma):
    pt = idioma == "pt_BR"
    linhas = []
    for ave, a in AVES.items():
        nome = a["nome"] if pt else a["nome_en"]
        linhas.append(f"entity.bichos:{ave}.name={nome}")
        linhas.append(f"item.spawn_egg.entity.bichos:{ave}.name="
                      + (f"Ovo gerador de {nome.lower()}" if pt else f"{nome} Spawn Egg"))
    for chave, item in itens().items():
        nome = item["minecraft:item"]["components"]["minecraft:display_name"]["value"]
        linhas.append(f"item.bichos:{chave}.name={nome if pt else _ingles(chave)}")
    return "\n".join(linhas) + "\n"


def _ingles(chave):
    traducao = {
        "pato_cru": "Raw Duck", "pato_assado": "Cooked Duck", "ovo_de_pato": "Duck Egg",
        "ganso_cru": "Raw Goose", "ganso_assado": "Cooked Goose", "ovo_de_ganso": "Goose Egg",
        "franganto": "Franganto", "ovo_cozido": "Boiled Egg", "omelete": "Omelette",
        "ovo_de_ouro": "Golden Egg",
    }
    return traducao[chave]


def arquivos():
    """Caminho dentro do addon (BP/... ou RP/...) -> conteúdo (dict/list vira JSON, str é texto)."""
    saida = {}
    for ave in AVES:
        saida[f"BP/entities/{ave}.json"] = entidade(ave)
        saida[f"BP/entities/ovo_de_{ave}_jogado.json"] = entidade_do_ovo(ave)
        saida[f"BP/spawn_rules/{ave}.json"] = regra_de_nascimento(ave)
        saida[f"BP/loot_tables/entities/{ave}.json"] = loot(ave)
        saida[f"RP/entity/{ave}.json"] = entidade_do_cliente(ave)
        saida[f"RP/entity/ovo_de_{ave}_jogado.json"] = entidade_do_cliente_do_ovo(ave)
        saida[f"RP/render_controllers/{ave}.json"] = controle_de_render(ave)
    for chave, item in itens().items():
        saida[f"BP/items/{chave}.json"] = item
    for chave, receita in receitas().items():
        saida[f"BP/recipes/{chave}.json"] = receita
    saida["RP/animation_controllers/ganso_alarme.ac.json"] = controle_do_alarme()
    saida["RP/textures/item_texture.json"] = atlas_de_itens()
    saida["RP/texts/pt_BR.lang"] = _nomes("pt_BR")
    saida["RP/texts/en_US.lang"] = _nomes("en_US")
    saida["RP/texts/languages.json"] = ["pt_BR", "en_US"]
    return saida

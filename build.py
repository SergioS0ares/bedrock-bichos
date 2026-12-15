"""Gera o addon: python build.py  ->  Bichos.mcaddon

1. Se vendor/ não existe, importa o visual e os sons do zip do Naturalist em fontes/.
2. Monta dist/BP e dist/RP com o nosso conteúdo (bichos/conteudo.py), os nossos ícones
   (recursos/) e o vendor/.
3. Confere que toda textura, modelo, animação e som citado existe.
4. Empacota tudo em Bichos.mcaddon.
"""
import datetime
import glob
import json
import os
import re
import shutil
import sys
import zipfile

from bichos import conteudo, importar

RAIZ = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(RAIZ, "dist")
SAIDA = os.path.join(RAIZ, "Bichos.mcaddon")
# o que é nosso e não é JSON gerado (os ícones do ovo cozido e da omelete); vai para o git
RECURSOS = os.path.join(RAIZ, "recursos")

# IDs fixos: o mundo reconhece cada build como atualização do mesmo pack.
UUIDS = {
    "bp": "46c67f13-f5c2-4a20-b302-4db482f94779",
    "bp_dados": "6508f193-43a4-4807-8141-cfa99ec7373a",
    "rp": "66632544-5e88-42ee-addf-3277df9d93c6",
    "rp_recursos": "576d79d8-634a-4de1-93de-3b2a3fd8a643",
}
MIN_ENGINE = [1, 21, 90]
ICONE_DO_PACK = f"RP/{conteudo.PASTA_TEXTURAS}/items/ovo_gerador_pato.png"


def versao_do_build(agora):
    """[AAMM, DDHH, MMSS]: sempre crescente, e cada parte cabe em 16 bits (até 65535),
    senão o jogo diz "Nome de pacote desconhecido" ao importar."""
    return [int(agora.strftime("%y%m")), int(agora.strftime("%d%H")), int(agora.strftime("%M%S"))]


def _gravar(caminho, dados):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    if isinstance(dados, str):
        with open(caminho, "w", encoding="utf-8", newline="\n") as f:
            f.write(dados)
    else:
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(dados, f, indent=2, ensure_ascii=False)


def _manifests(versao):
    bp = {
        "format_version": 2,
        "header": {"name": "Bichos BP", "description": "Ganso e pato", "uuid": UUIDS["bp"],
                   "version": versao, "min_engine_version": MIN_ENGINE},
        "modules": [{"type": "data", "uuid": UUIDS["bp_dados"], "version": versao}],
        "dependencies": [{"uuid": UUIDS["rp"], "version": versao}],
    }
    rp = {
        "format_version": 2,
        "header": {"name": "Bichos RP", "description": "Ganso e pato", "uuid": UUIDS["rp"],
                   "version": versao, "min_engine_version": MIN_ENGINE},
        "modules": [{"type": "resources", "uuid": UUIDS["rp_recursos"], "version": versao}],
    }
    return bp, rp


def montar(dist, vendor, versao):
    if os.path.isdir(dist):
        shutil.rmtree(dist)
    shutil.copytree(os.path.join(vendor, "RP"), os.path.join(dist, "RP"))
    shutil.copytree(os.path.join(RECURSOS, "RP"), os.path.join(dist, "RP"), dirs_exist_ok=True)
    for caminho, dados in conteudo.arquivos().items():
        _gravar(os.path.join(dist, *caminho.split("/")), dados)
    bp, rp = _manifests(versao)
    _gravar(os.path.join(dist, "BP", "manifest.json"), bp)
    _gravar(os.path.join(dist, "RP", "manifest.json"), rp)
    icone = os.path.join(dist, *ICONE_DO_PACK.split("/"))
    for pack in ("BP", "RP"):
        shutil.copyfile(icone, os.path.join(dist, pack, "pack_icon.png"))


def _ler_json(caminho):
    with open(caminho, encoding="utf-8-sig") as f:
        return json.load(f)


def _juntar(dist, padrao, chave):
    tudo = {}
    for caminho in glob.glob(os.path.join(dist, "RP", padrao), recursive=True):
        dados = _ler_json(caminho).get(chave, {})
        if isinstance(dados, list):  # geometrias vêm em lista
            dados = {g["description"]["identifier"]: g for g in dados}
        tudo.update(dados)
    return tudo


def problemas(dist):
    """Tudo o que o RP cita e não existe, como frases. Lista vazia = pode empacotar."""
    def existe_png(textura):
        return os.path.isfile(os.path.join(dist, "RP", *textura.split("/")) + ".png")

    geometrias = _juntar(dist, "models/**/*.json", "minecraft:geometry")
    animacoes = _juntar(dist, "animations/**/*.json", "animations")
    animacoes.update(_juntar(dist, "animation_controllers/**/*.json", "animation_controllers"))
    controles = _juntar(dist, "render_controllers/**/*.json", "render_controllers")
    sons = _juntar(dist, "sounds/sound_definitions.json", "sound_definitions")
    atlas = _ler_json(os.path.join(dist, "RP", "textures", "item_texture.json"))["texture_data"]

    achados = []
    for caminho in sorted(glob.glob(os.path.join(dist, "RP", "entity", "*.json"))):
        nome = "RP/entity/" + os.path.basename(caminho)
        d = _ler_json(caminho)["minecraft:client_entity"]["description"]
        achados += [f"textura {t} não existe ({nome})" for t in d.get("textures", {}).values() if not existe_png(t)]
        achados += [f"geometria {g} não existe ({nome})" for g in d.get("geometry", {}).values()
                    if g.startswith("geometry.bichos") and g not in geometrias]
        achados += [f"animação {a} não existe ({nome})" for a in d.get("animations", {}).values()
                    if ".bichos." in a and a not in animacoes]
        achados += [f"controle de render {r} não existe ({nome})" for r in d.get("render_controllers", [])
                    if ".bichos." in r and r not in controles]
        ossos = {o["name"] for g in d.get("geometry", {}).values() for o in geometrias.get(g, {}).get("bones", [])}
        pecas = [p for r in d.get("render_controllers", []) for v in controles.get(r, {}).get("part_visibility", [])
                 for p in v if p != "*"]
        achados += [f"peça {p} não existe no modelo ({nome})" for p in pecas if p not in ossos]
        achados += [f"som {s} não existe ({nome})" for s in d.get("sound_effects", {}).values() if s not in sons]
        # variável lida nas animações e nunca atribuída vale 0 (o ganso andaria parado)
        texto = json.dumps([d.get("scripts", {})] + [animacoes.get(a, {}) for a in d.get("animations", {}).values()])
        atribuidas = set(re.findall(r"v(?:ariable)?\.(\w+)\s*=(?!=)", texto))
        lidas = set(re.findall(r"v(?:ariable)?\.(\w+)", texto))
        achados += [f"variável v.{v} não é iniciada ({nome})" for v in sorted(lidas - atribuidas)]
        ovo = d.get("spawn_egg", {}).get("texture")
        if ovo and ovo not in atlas:
            achados.append(f"ícone {ovo} não existe ({nome})")
    achados += [f"textura {t['textures']} não existe (RP/textures/item_texture.json)"
                for t in atlas.values() if not existe_png(t["textures"])]
    propriedades = set()
    for caminho in glob.glob(os.path.join(dist, "BP", "entities", "*.json")):
        propriedades.update(_ler_json(caminho)["minecraft:entity"]["description"].get("properties", {}))
    for caminho in sorted(glob.glob(os.path.join(dist, "RP", "**", "*.json"), recursive=True)):
        nome = os.path.relpath(caminho, dist).replace(os.sep, "/")
        with open(caminho, encoding="utf-8-sig") as f:
            usadas = sorted(set(re.findall(r"q(?:uery)?\.property\('([^']+)'\)", f.read())))
        achados += [f"propriedade {p} não existe em nenhuma entidade ({nome})" for p in usadas if p not in propriedades]
    for definicao in sons.values():
        for som in definicao["sounds"]:
            arquivo = som["name"] if isinstance(som, dict) else som
            if not os.path.isfile(os.path.join(dist, "RP", *arquivo.split("/")) + ".ogg"):
                achados.append(f"arquivo de som {arquivo} não existe")
    return achados


def empacotar(dist, saida):
    with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED) as z:
        for pasta, _, arquivos in os.walk(dist):
            for nome in sorted(arquivos):
                caminho = os.path.join(pasta, nome)
                z.write(caminho, os.path.relpath(caminho, dist).replace(os.sep, "/"))


def main():
    if not os.path.isdir(importar.VENDOR_PADRAO):
        if not os.path.isfile(importar.ZIP_PADRAO):
            print(f"Ponha o zip do Naturalist em {importar.ZIP_PADRAO} (ou rode python -m bichos.importar <zip>).")
            return 1
        importar.importar(importar.ZIP_PADRAO, importar.VENDOR_PADRAO)
    montar(DIST, importar.VENDOR_PADRAO, versao_do_build(datetime.datetime.now()))
    achados = problemas(DIST)
    if achados:
        print("O addon tem referências quebradas:")
        for a in achados:
            print(" -", a)
        return 1
    empacotar(DIST, SAIDA)
    print(f"SUCESSO: {SAIDA}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

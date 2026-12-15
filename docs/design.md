# Ganso e pato: design

Data: 2026-12-15. Aprovado pelo dono na conversa.

## Por quê

O dono quer o ganso e o pato do Naturalist 3.0 sem o resto do mod, que é bichado e fazia esses bichos nascerem demais, dando lag.

## O que o addon faz

- **Nascimento igual ao da galinha:** peso 10, grupos de 2 a 4, numa regra só por bicho, em `population_control: animal`, só na grama e com luz de 7 a 15.
  - O pato nasce em biomas com tag `plains`, `forest` ou `river`.
  - O ganso nasce em `plains` ou `river`.
  - **Causa do lag no Naturalist:** cada bicho tinha 6 regras de peso 22, uma por bioma, e elas se somavam. Algumas se repetiam (a floresta de bétulas tem as tags `forest` e `birch_forest`). Os grupos iam até 5.
- **Ovos:** o adulto bota um ovo a cada 300 a 600 s, como a galinha, e não bota com alguém montado nele.
  - O ovo jogado ou lançado pelo dispensador tem 1/8 de chance de nascer um filhote e 1/32 de nascerem 4, igual ao ovo de galinha.
  - O item do ovo tem `minecraft:throwable` e `minecraft:projectile`, e é isso que deixa o dispensador lançá-lo.
- **Cruzamento** com sementes: nasce um filhote, que cresce em 1200 s. No Naturalist, o ganso "nascia" um ovo.
- **Drop:** cada bicho solta 0 a 2 penas normais (`minecraft:feather`) e 1 carne crua. Quando morre pegando fogo, a carne já sai assada (`furnace_smelt` com `on_fire`).
- **Comida:**

  | Item | Fome | Saturação |
  |---|---|---|
  | Pato cru | 2 | 0,3 |
  | Pato assado | 6 | 0,6 |
  | Ganso cru | 3 | 0,3 |
  | Ganso assado | 8 | 0,8 |
  | Franganto | 16 | 1,2 |

  A carne crua assa na fornalha, no defumador, na fogueira e na fogueira de alma.
- **Franganto:** frango assado, pato assado e ganso assado, sem forma, na mesa de trabalho. Sua saturação é a mesma da cenoura dourada.
- **Ganso:** apanhou, fica bravo e bica (dano 1), e os gansos perto também ficam bravos. Fora isso ele é manso.
- **Fica de fora do Naturalist:** domar, tingir e as peles especiais.

## Decisões

- **Repositório público, com o código todo nosso:**
  - Os modelos, animações, texturas e sons vêm do zip do Naturalist que o dono tem. O `bichos/importar.py` copia esses arquivos para `vendor/`, e essa pasta nunca vai para o git.
  - O `fontes/`, onde fica o zip, também fica fora do git.
  - Assim o repositório pode ser público sem redistribuir o trabalho do autor do mod.
- **Namespace `bichos:`**, porque outros bichos podem entrar depois. Os nomes dos jogadores são em português: `bichos:pato`, `bichos:ganso_assado`, `bichos:franganto`.
- **Pena:** a pena normal do jogo.
- **Sem scripts:** só JSON, para não depender da versão do `@minecraft/server`.
- **Mesma estrutura do projeto da vitrola:** o build em Python gera os JSON, testes com pytest, e a versão do pack é `[AAMM, DDHH, MMSS]` (cada parte cabe em 16 bits).

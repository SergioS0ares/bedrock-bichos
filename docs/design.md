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

## Melhorias (2026-12-15)

- **Ganso de guarda:** `nearest_attackable_target` no grupo `bichos:adulto`, famílias zombie, skeleton, spider e illager, a até 10 blocos e só se vir o monstro. Ao escolher o alvo, o `on_target_acquired` já existente deixa o ganso bravo e o bravo chama os gansos de perto. Um controle de animação nosso (`controller.animation.bichos.ganso.alarme`) toca o grasnado `angry` quando o ganso passa a ter alvo. Creeper, enderman e piglin zumbi ficam de fora.
- **Ganso ladrão:** os grupos `bichos:calmo` e `bichos:travesso` se revezam, cada um com o seu `minecraft:timer` (calmo: 180 a 420 s; travesso: 25 s). Dois timers no mesmo bicho brigam, por isso nunca ficam juntos. Travesso tem `pickup_items` (até 6 blocos) e `avoid_mob_type` do jogador. `shareables` dá prioridade 0 às sementes, e é isso que faz o ganso largar o item roubado para pegar a semente. `equipment` faz o item cair quando ele morre. O importador põe um locator `held_item` na cabeça do modelo, como o da raposa, para o item aparecer no bico.
- **Filhotes atrás da mãe:** `follow_parent` com prioridade 3 e velocidade 1,25, acima de semente e passeio. Uma fila indiana de verdade não existe no jogo sem scripts.
- **Pato pescador:** segunda entrada no `spawn_entity` do pato adulto: `minecraft:cod` a cada 240 a 480 s, só com `bichos:nadando` ligado.
- **Ovos na cozinha:** as receitas de bolo e torta do jogo só aceitam `minecraft:egg`, então há cópias com o ovo de pato e com o de ganso. Qualquer ovo vira ovo cozido (3; 0,6) no fogo. A omelete (8; 0,8) leva 2 ovos cozidos e 1 cogumelo marrom.

## Correções do primeiro teste no jogo (2026-12-15)

- **Ovo parado no chão:** o item e a entidade do ovo jogado tinham o mesmo nome (`bichos:ovo_de_pato`), e o ovo virava um bicho parado que apanhava e não chocava. A entidade passou a ser `bichos:ovo_de_<ave>_jogado`, e um teste garante que nenhuma entidade tem o nome de um item.
- **Bolhas na água:** o grupo `bichos:na_agua` usava o `minecraft:buoyant`, que no jogo só o barco usa, sem gravidade. O filhote boiava com a cabeça dentro da água e se afogava, soltando bolha e gemendo. O grupo saiu: o bicho boia com o `behavior.float`, como a galinha, e respira na água. O sensor também piscava na beira, onde o bicho está na água e no chão ao mesmo tempo. Agora ele só sai da água pisando fora dela.
- **Despawn:** era `despawn_from_distance`, que some com o bicho só pela distância. Agora é o filtro da galinha.
- **Patinho atrás do ganso:** os dois tinham a família `bichos_ave`, que nada usava. A suspeita é que o `follow_parent` aceita um adulto da mesma família como mãe, e a documentação não diz como ele escolhe. A família saiu: agora os dois só têm `mob` em comum, como a vaca e a ovelha.
- **Planar:** a queda lenta da galinha vem embutida no jogo, e bicho de addon não tem esse recurso. O jeito foi montar com um `environment_sensor`. Com `vertical_speed < -2` fora da água, entra o grupo `bichos:planando`, com o `spell_effects` de `slow_falling` invisível. Ao tocar o chão ou a água, entra o `bichos:pousado`, que tira o efeito. São dois grupos porque o `spell_effects` só age quando o grupo entra. A propriedade `bichos:planando` faz o sensor disparar só na troca de estado, e não a cada tick.

## Mais ideias (2026-12-15)

- **Dormir à noite:** o mesmo sensor, com a propriedade `bichos:noite` como trava, põe à noite e tira de dia o grupo `bichos:dormindo`. O grupo tem o `behavior.nap` da raposa, só no chão e fora da água. Pato, ganso e jogador agachado não acordam ninguém. O ganso usa a animação `sleep` do Naturalist, que já respondia a `q.is_sleeping`. O pato não tem animação de dormir, então o importador faz o estado de sentar do controle dele aceitar `q.is_sleeping` também.
- **Ganso contra a raposa:** `fox` entrou no `GUARDA_CONTRA`.
- **Ovo de ouro:** terceira entrada no `spawn_entity` do ganso adulto, de 3600 a 7200 s. A fornalha só devolve um item por receita, por isso o ovo vira uma barra de ouro (9 pepitas) e não pepitas. O ícone é nosso, de `ferramentas/icones.py`.
- **Ganso de estimação:** o grupo `bichos:selvagem` tem o `tameable` (pão, chance de 0,33, como o osso do lobo; era trigo até o dono escolher pão). Não é semente porque a semente já serve para cruzar e para atrair, e o mesmo item em dois usos brigaria. O grupo `bichos:domado` é o do lobo: `is_tamed`, `follow_owner`, `owner_hurt_by_target`, `owner_hurt_target`, `sittable` e `stay_while_sitting`, mais o `persistent`. Ao domar, saem os grupos `bichos:calmo` e `bichos:travesso`: o ganso domado não rouba nem foge do dono.
- **Pato assustado:** o `damage_sensor` do pato dispara `bichos:assustou` com dano de ataque ou de projétil. O evento tira e põe de novo o grupo `bichos:voando`, que tem levitação de 1 s, nível 4 e invisível. Na descida, o planar segura a queda.

## Decisões

- **Repositório público, com o código todo nosso:**
  - Os modelos, animações, texturas e sons vêm do zip do Naturalist que o dono tem. O `bichos/importar.py` copia esses arquivos para `vendor/`, e essa pasta nunca vai para o git.
  - O `fontes/`, onde fica o zip, também fica fora do git.
  - Assim o repositório pode ser público sem redistribuir o trabalho do autor do mod.
- **Namespace `bichos:`**, porque outros bichos podem entrar depois. Os nomes dos jogadores são em português: `bichos:pato`, `bichos:ganso_assado`, `bichos:franganto`.
- **Pena:** a pena normal do jogo.
- **Sem scripts:** só JSON, para não depender da versão do `@minecraft/server`.
- **Mesma estrutura do projeto da vitrola:** o build em Python gera os JSON, testes com pytest, e a versão do pack é `[AAMM, DDHH, MMSS]` (cada parte cabe em 16 bits).

## Correções do segundo teste no jogo (2026-12-15)

- **Ovo jogado ainda fazia barulho de dano.** Trocar o nome não bastou: sem `runtime_identifier`, o jogo
  trata a entidade do ovo como um bicho, com vida, e ela apanha. Agora o ovo usa
  `"runtime_identifier": "minecraft:snowball"`, que tira a caixa de colisão e faz o ovo nascer na cabeça
  de quem joga. O `minecraft:egg` não serve, porque quebra entidades novas (wiki.bedrock.dev).
- **O sensor de dano era recusado.** O registro de conteúdo do 26.70 acusou `deals_damage` com
  true/false ("Allowed types: 'string'"). O gatilho inteiro caía, e com ele a queda sem dano e a voadinha
  do pato. Agora o valor é `"no"`/`"yes"`, igual ao da galinha vanilla.

## Gravata e cartola (2026-12-15)

Pedido do dono: gravata vermelha no ganso e no pato domados, cartola em alguns patos, e domar os dois com pão.

- **Domar com pão, os dois.** O pato domado segue e senta, mas não defende: ele não tem bicada de ataque.
- **Gravata:** o modelo do Naturalist já tem o osso `bowtie`, sem pintura. O importador pinta o canto 47,8 das
  peles adultas e o controle de render mostra o osso só com `q.has_owner`, o que o lobo do jogo usa na coleira.
  - Descartado: uma pele extra para cada cor de domado. Dobraria as texturas para o mesmo resultado.
- **Cartola:** dois ossos nossos presos na cabeça, `cartola` (adulto) e `cartola_filhote`, porque a cabeça do
  filhote é 1 ponto mais baixa. A propriedade `bichos:cartola` é sorteada ao nascer (1 em 10).
  - Descartados: cartola como item de vestir e cartola só para domado. O dono preferiu a sorte de nascença.
- **Proteções:** o importador para se a pele já tiver desenho no canto dos enfeites, e o build para se o modelo
  em `vendor/` não tiver uma peça que o controle de render cita (importação antiga).

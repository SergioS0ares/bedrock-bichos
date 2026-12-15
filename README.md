# Bichos

Addon para Minecraft Bedrock que traz o **ganso** e o **pato**, com o **Franganto**.

## O que tem

- **Nascem e somem como a galinha:** grupos de 2 a 4, dividindo o limite de animais com as galinhas, sem encher o mundo.
  - Só somem como a galinha some: sem nome nem coleira, no escuro, parados há um tempo e longe de todo jogador.
  - O pato aparece em planície, floresta e rio.
  - O ganso aparece em planície e rio.
- **Botam ovo** a cada 5 a 10 minutos. O ovo cai como item, igual ao de galinha.
  - O ovo jogado, ou lançado pelo **dispensador**, pode nascer um filhote (1 chance em 8, igual ao ovo de galinha).
- **Cruzam** com sementes e nasce um filhote.
- **Planam como a galinha:** caindo de um lugar alto, descem devagar e não se machucam.
- **Dormem à noite:** o ganso dorme e o pato senta. Acordam se chegar outro bicho ou um jogador andando; agachado, você passa sem acordar.
- **Pato assustado voa:** quando apanha, o pato dá uma voadinha curta e desce planando.
- **Drops:** soltam pena e carne crua. Se morrem pegando fogo, a carne já sai assada.
- **Carne crua:** assa na fornalha, no defumador e na fogueira.
- **Franganto:** junte frango assado, pato assado e ganso assado na mesa de trabalho. Ele enche 8 coxinhas da fome, com a saturação da cenoura dourada.
- **O ganso** é manso, mas se apanhar fica bravo e bica. Os gansos perto também ficam bravos.
- **Ganso de guarda:** o ganso adulto que vê um zumbi, esqueleto, aranha, saqueador ou raposa (que caça galinha) a até 10 blocos grasna alto e vai para cima, e chama os gansos de perto. Ele deixa em paz creeper, enderman e piglin zumbi, que estragariam a fazenda.
- **Ganso ladrão:** a cada 3 a 7 minutos o ganso fica travesso por 25 segundos. Nesse tempo ele pega o que achar no chão e foge de você. Para recuperar, jogue uma semente perto dele: ele larga o que roubou para pegar a semente. Se morrer, solta o que estava segurando.
- **Ganso dos ovos de ouro:** muito de vez em quando (uma vez a cada uma ou duas horas de jogo) o ganso bota um ovo de ouro. Na fornalha, ele vira uma barra de ouro.
- **Ganso de estimação:** dê pão a um ganso adulto até ele aceitar (corações). Ele passa a seguir você, bica quem te ataca e quem você ataca, e senta quando você manda. Domado, ele não rouba mais nem foge de você, e não some do mundo.
- **Pato de estimação:** também se doma com pão. Ele segue você e senta quando você manda, mas não briga.
- **Gravata-borboleta vermelha:** todo pato e ganso domado usa uma.
- **Pato de cartola:** 1 em cada 10 patos nasce de cartola, no mundo, de ovo ou de cruzamento, e fica com ela para sempre.
- **Filhotes atrás da mãe:** os filhotes seguem a mãe antes de qualquer outra coisa, na terra e na água.
- **Pato pescador:** nadando, o pato de vez em quando (a cada 4 a 8 minutos) traz um bacalhau cru.
- **Ovos na cozinha:**
  - Ovo de pato e de ganso servem no bolo e na torta de abóbora, como o de galinha.
  - Qualquer ovo (galinha, pato ou ganso) vira **ovo cozido** na fornalha, no defumador ou na fogueira.
  - Dois ovos cozidos e um cogumelo marrom na mesa de trabalho fazem uma **omelete**.

| Item | Fome | Saturação |
|---|---|---|
| Pato cru / assado | 2 / 6 | 0,3 / 0,6 |
| Ganso cru / assado | 3 / 8 | 0,3 / 0,8 |
| Franganto | 16 | 1,2 |
| Ovo cozido | 3 | 0,6 |
| Omelete | 8 | 0,8 |

## De onde vem cada coisa

- **Nosso:** o comportamento, os itens, as receitas, os drops, o nascimento e os nomes, em [bichos/conteudo.py](bichos/conteudo.py).
  - Os ícones do ovo cozido, da omelete e do ovo de ouro também são nossos: ficam em [recursos/](recursos/) e são desenhados por [ferramentas/icones.py](ferramentas/icones.py).
  - A cartola e a pintura da gravata também são nossas, em [bichos/enfeites.py](bichos/enfeites.py). O importador as põe no modelo e nas texturas copiadas.
- **Do Naturalist 3.0:** o modelo, as animações, as texturas e os sons do pato e do ganso.
  - Eles **não ficam no repositório**: o [bichos/importar.py](bichos/importar.py) copia esses arquivos do zip que você tem para `vendor/`, e o `.gitignore` deixa `fontes/` e `vendor/` de fora.

## Gerar o addon

1. Ponha o zip do Naturalist em `fontes/naturalist.mcaddon.zip`.
2. Instale o Pillow, que pinta os enfeites: `python -m pip install pillow`.
3. Rode `python build.py`.

Sai o `Bichos.mcaddon`. O build importa o `vendor/` se ele não existir. Antes de empacotar, ele confere que existe toda textura, modelo, animação, som, propriedade e variável que o addon cita.

Se o zip do Naturalist ou o [bichos/enfeites.py](bichos/enfeites.py) mudar, rode `python -m bichos.importar` de novo.

## Testes

```
python -m pytest
```

## Conferir no jogo

1. Num mundo novo, ande por planícies e rios. Devem aparecer grupos pequenos de patos e gansos, sem exagero.
2. Espere um pato adulto botar ovo. Jogue o ovo e veja se às vezes nasce um patinho.
3. Ponha ovos de ganso num dispensador, ative com um botão e veja se ele lança os ovos.
4. Dê sementes a dois patos: deve nascer um filhote.
5. Mate um pato com espada de fogo: deve sair pato assado e pena.
6. Asse ganso cru na fornalha. Junte frango assado, pato assado e ganso assado na mesa de trabalho: deve sair o Franganto.
7. Bata num ganso: ele e os gansos perto devem vir bicar você.
8. Na água, os dois devem boiar e nadar com a animação de nado, sem soltar bolhas nem gemer de dano.
9. À noite, perto de gansos adultos, deixe um zumbi chegar: os gansos devem grasnar e ir bicar o zumbi.
10. Largue alguns itens no chão perto de um ganso e espere ele ficar travesso: ele deve pegar um e fugir. Veja se o item aparece no bico. Jogue uma semente perto: ele deve largar o item.
11. Faça um pato ter filhotes e ande com a mãe pela água: os filhotes devem ir atrás.
12. Deixe patos num lago por uns 10 minutos: deve aparecer bacalhau cru na água.
13. Faça um bolo e uma torta de abóbora com ovo de pato. Asse um ovo de galinha e um de ganso, e faça a omelete.
14. Jogue um ovo de pato no chão: ele deve quebrar na hora, como o de galinha, e não ficar parado no chão.
15. Ande para longe (mais de 60 blocos) e volte de dia: os patos e gansos devem continuar lá, como as galinhas.
16. Empurre um pato e um ganso de um penhasco: os dois devem descer devagar, sem as bolinhas de efeito, e chegar sem dano.
17. Deixe patinhos perto de gansos e de uma pata: os patinhos devem ir atrás da pata, nunca do ganso.
18. À noite, olhe de longe: os gansos devem dormir e os patos sentar. Chegue agachado e depois andando: andando, eles acordam.
19. Leve uma raposa (ovo gerador) para perto dos gansos: eles devem ir para cima dela.
20. Use `/give @s bichos:ovo_de_ouro` e ponha o ovo de ouro na fornalha: deve sair uma barra de ouro.
21. Dê pão a um ganso até aparecerem corações. Ele deve ganhar a gravata vermelha. Ande: ele deve seguir você. Bata num zumbi: o ganso deve ajudar. Toque nele com a mão vazia: ele deve sentar.
22. Bata num pato: ele deve subir um pouco no ar e descer devagar.
23. Dê pão a um pato novo: ele deve ganhar a gravata, seguir você e sentar com um toque da mão vazia.
24. Use ovos geradores de pato até sair um de cartola. Para não depender da sorte: `/event entity @e[type=bichos:pato,r=10] bichos:ganhou_cartola`. Veja se a cartola acompanha a cabeça, no adulto e no filhote.

Se algo não aparecer, copie o log de conteúdo do jogo (Configurações > Criador > Log de conteúdo).

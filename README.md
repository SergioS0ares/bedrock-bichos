# Bichos

Addon para Minecraft Bedrock que traz o **ganso** e o **pato**, com o **Franganto**.

## O que tem

- **Nascem como a galinha:** grupos de 2 a 4, sem encher o mundo.
  - O pato aparece em planície, floresta e rio.
  - O ganso aparece em planície e rio.
- **Botam ovo** a cada 5 a 10 minutos.
  - O ovo jogado, ou lançado pelo **dispensador**, pode nascer um filhote (1 chance em 8, igual ao ovo de galinha).
- **Cruzam** com sementes e nasce um filhote.
- **Drops:** soltam pena e carne crua. Se morrem pegando fogo, a carne já sai assada.
- **Carne crua:** assa na fornalha, no defumador e na fogueira.
- **Franganto:** junte frango assado, pato assado e ganso assado na mesa de trabalho. Ele enche 8 coxinhas da fome, com a saturação da cenoura dourada.
- **O ganso** é manso, mas se apanhar fica bravo e bica. Os gansos perto também ficam bravos.

| Item | Fome | Saturação |
|---|---|---|
| Pato cru / assado | 2 / 6 | 0,3 / 0,6 |
| Ganso cru / assado | 3 / 8 | 0,3 / 0,8 |
| Franganto | 16 | 1,2 |

## De onde vem cada coisa

- **Nosso:** o comportamento, os itens, as receitas, os drops, o nascimento e os nomes, em [bichos/conteudo.py](bichos/conteudo.py).
- **Do Naturalist 3.0:** o modelo, as animações, as texturas e os sons do pato e do ganso.
  - Eles **não ficam no repositório**: o [bichos/importar.py](bichos/importar.py) copia esses arquivos do zip que você tem para `vendor/`, e o `.gitignore` deixa `fontes/` e `vendor/` de fora.

## Gerar o addon

1. Ponha o zip do Naturalist em `fontes/naturalist.mcaddon.zip`.
2. Rode `python build.py`.

Sai o `Bichos.mcaddon`. O build importa o `vendor/` se ele não existir. Antes de empacotar, ele confere que existe toda textura, modelo, animação, som, propriedade e variável que o addon cita.

Se o zip do Naturalist mudar, rode `python -m bichos.importar` de novo.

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
8. Na água, os dois devem boiar e nadar com a animação de nado.

Se algo não aparecer, copie o log de conteúdo do jogo (Configurações > Criador > Log de conteúdo).

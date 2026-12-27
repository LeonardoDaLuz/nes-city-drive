# NES City Drive

Uma cidade em 3D, com trânsito, rodando em um **NES** (CPU 6502 a 1,79 MHz, mapper MMC5). Você anda a pé em terceira pessoa, entra no carro, dirige pelos quarteirões e sai de novo.

[![Vídeo do jogo](docs/nes-city-drive.gif)](docs/nes-city-drive.mp4)

▶ **[Vídeo completo, com som (MP4, 28 s)](docs/nes-city-drive.mp4)**. A ROM pronta é [`nes-city-drive.nes`](nes-city-drive.nes).

- Cidade de 3×3 cruzamentos, com 36 terrenos de prédios
- 10 carros no trânsito, que fazem curvas, reservam o cruzamento e não batem entre si
- Tela inteira (256×240), sem barra de status nem moldura
- Cerca de 9 a 10 quadros por segundo (de 6 a 12, conforme o lugar)

| Botão no NES | Tecla no ares* | A pé | Dirigindo |
|---|---|---|---|
| Direcional | Setas | anda e gira | acelera, freia, dá ré e vira |
| A | X | entra no carro, se estiver perto | acelera |
| B | Z | com o direcional, anda de lado sem girar a câmera | freia, dá ré |
| Start | Enter | entra no carro, se estiver perto | sai do carro |

<sub>* Com a configuração deste repositório (`make run`).</sub>

## A ideia

O NES não tem memória de imagem para desenhar pixel por pixel. A tela é uma grade de 32×30 **tiles** (blocos de 8×8 pixels), e a CPU só diz qual tile vai em cada posição. Desenhar 61.440 pixels por quadro com um 6502 está fora de questão.

Então o jogo não desenha nada. **Um programa no PC desenha antes os pedaços da cidade, em vários ângulos e distâncias, e guarda tudo na ROM.** Durante o jogo, a CPU só descobre quais 960 tiles prontos formam a imagem daquele ponto de vista.

O problema passa a ser outro: as combinações são centenas de milhões e a ROM guarda 65.536 tiles. O resto deste texto é sobre como fazer caber, e como escolher rápido.

## 1. Um raio por coluna de tiles

O mapa é uma grade de 32×32 células de 3,5 m. Para cada uma das 32 colunas de tiles, a CPU lança um raio até bater em um prédio (o *raycasting* do Wolfenstein 3D, mas com 32 raios em vez de um por pixel).

![Raios no mapa e a coluna que cada um decide na tela](docs/img/01-raios.png)

De cada raio saem quatro números pequenos:

| Número | Passos | O que muda na imagem |
|---|---|---|
| Altura da parede (distância) | 128, em escala logarítmica | tamanho |
| Inclinação (ângulo da parede) | 24 (12 para cada lado) | quanto as linhas horizontais sobem ou descem |
| Compressão horizontal | 32 | quanto da fachada cabe em 8 pixels |
| Posição na fachada | 256 | que parte da janela ou da parede aparece |

A escala logarítmica aproveita melhor os passos: de longe, um pixel a mais na altura faz diferença; de perto, não faz.

## 2. A mesma fachada em vários ângulos e distâncias

Cada quadro abaixo foi montado só com tiles que estão na ROM. Para a direita a parede chega mais perto; para baixo ela vai ficando de lado:

![A mesma fachada em 6 distâncias e 4 ângulos](docs/img/02-fachadas.png)

De perto, dá para ver o que muda em **um** tile. Este é o bloco de 8×8 que cobre a base da mesma janela, em 10 distâncias e 9 ângulos:

![Um mesmo tile em 10 distâncias e 9 ângulos](docs/img/03-um-tile.png)

As 90 situações usam 72 tiles diferentes: quando duas ficam parecidas, elas dividem o mesmo desenho. É essa economia que faz a cidade caber no cartucho.

## 3. Separar vertical e horizontal

Uma tabela direta para a parte de cima dos prédios teria:

```
128 alturas × 24 inclinações × 15 linhas × 2 tipos de prédio  =     92.160 casos verticais
 32 compressões × 256 posições                                =      8.192 casos horizontais
 92.160 × 8.192                                               ≈  755 milhões de tiles
```

A saída é notar que uma fachada é quase toda feita de linhas horizontais e verticais. As linhas horizontais (peitoril, toldo, telhado) dependem só dos números verticais. As verticais (lado da janela, quina) dependem só dos horizontais. Então cada tile é o cruzamento de dois códigos:

![Código V vezes código U dá o tile](docs/img/04-v-vezes-u.png)

- **Código V:** em cada pixel do tile, qual faixa do prédio passa ali (parede, janela, peitoril, toldo...). Já vem inclinado.
- **Código U:** em cada coluna de pixels, se é parede, moldura, vidro ou quina.
- **Tile:** se V diz "faixa da janela" e U diz "vidro", o pixel é vidro.

Na ROM ficam duas tabelas pequenas, que dão V e U, e uma tabela `[V][U] → número do tile`. O código V vale para um tile e o U vale para a coluna inteira, então ele é calculado uma vez só por raio.

## 4. O dicionário de tiles

Ainda sobram combinações demais. O gerador em Python ([`tools/genrua.py`](tools/genrua.py)) reduz em duas etapas de **quantização vetorial** (k-means, a mesma ideia de reduzir as cores de uma foto, mas com blocos de 8×8 no lugar de cores):

1. **Junta os códigos parecidos.** Os 92.160 casos verticais viram 96 códigos para cada uma das 8 faixas de inclinação. Os 8.192 horizontais viram 114, mais 14 para cortar a quina do prédio contra o céu com precisão de pixel.
2. **Junta os tiles parecidos.** Todos os pares V×U são desenhados e agrupados.

| Parte da tela | Pares de códigos | Tiles na ROM |
|---|---|---|
| Fachada, acima do horizonte | 98.304 | 16.100 |
| Vitrine, abaixo do horizonte | 65.536 | 9.900 |
| Chão | 73.728 | 4.180 |

Dois cuidados fazem diferença no resultado:

- **Peso pelo uso.** O gerador sorteia 2.600 posições na cidade e conta o que aparece na tela. O que aparece muito ganha mais tiles; o que é raro aceita um parecido.
- **Comparação borrada.** A distância entre dois tiles é medida depois de borrar um pouco. Uma linha deslocada em 1 pixel conta como quase igual, que é como o olho vê.

Os dois livros de tiles inteiros:

![Os 32 mil tiles de cenário da ROM](docs/img/05-dicionario.png)

E um pedaço ampliado:

![Alguns tiles ampliados](docs/img/06-dicionario-zoom.png)

### Quanto se perde

À esquerda, a mesma cena com um raio por pixel e sem nenhum arredondamento, feita no PC. No meio, o que o NES mostra:

![Imagem exata, imagem da ROM e diferença](docs/img/07-exato-x-rom.png)

Em 60 posições sorteadas, **13,6% dos pixels** saem diferentes, em média (pior caso: 18,1%). Quase tudo é borda deslocada em um ou dois pixels. O preço visível é o serrilhado nas linhas do chão e nas janelas ao longe.

## 5. O chão

No chão, a mesma separação funciona com as duas direções do mapa. As ruas só correm em dois eixos, então cada tile é o cruzamento de "onde estou em x" com "onde estou em y":

![Código de um eixo, código do outro e o tile final](docs/img/08-chao.png)

Andar um tile para o lado na tela é somar um passo fixo na coordenada do mapa. O laço do chão, então, é só isto, por tile e por eixo: soma, lê a tabela, guarda o código. Depois outro laço junta os dois códigos e grava o tile. Onde há parede na frente, o chão nem é calculado.

## 6. O que o MMC5 faz

O MMC5 é o chip de cartucho mais completo do NES (o do Castlevania III americano). Três recursos dele são indispensáveis aqui:

- **Um tile entre 16.384 em cada posição.** O NES normal só enxerga 256 tiles de fundo por vez. Na ExRAM do MMC5, cada posição da tela ganha 6 bits a mais para o número do tile.
- **Uma paleta por tile.** O normal é uma paleta para cada bloco de 2×2 tiles.
- **Interrupção em qualquer linha.** No meio da tela, na linha 119, o jogo troca o livro de tiles. Assim a metade de cima e a de baixo têm 16.384 tiles **cada uma**.

![A troca de livro no meio da tela e a paleta de cada tile](docs/img/09-livros-e-paletas.png)

O multiplicador de 8×8 bits do MMC5 também ajuda nas contas dos raios.

## 7. Carros e personagem

Os carros e o personagem são sprites, também desenhados antes no PC a partir de modelos 3D simples ([`tools/objetos.py`](tools/objetos.py)). Só metade dos ângulos é guardada; a outra metade é espelho.

![O carro em 9 ângulos e 7 das 12 distâncias](docs/img/10-carro.png)

![O personagem em 5 ângulos e 7 poses](docs/img/11-personagem.png)

O NES mostra **no máximo 8 sprites por linha**, ou 64 pixels de largura, e um carro de perto já passa disso. Três truques contornam o limite:

**O carro dirigido é quase todo fundo.** Ele fica sempre no mesmo lugar da tela, então o miolo são tiles de fundo, e os sprites fazem só as bordas e as lanternas:

![Miolo em tiles, bordas em sprites, e o carro montado](docs/img/13-carro-dirigido.png)

**Os outros carros ganham uma cópia no fundo.** Quando uma linha passa de 8 sprites, o jogo alterna quais aparecem, e eles piscam. Para disfarçar, ele põe atrás uma cópia do carro feita com tiles de fundo prontos. Quando o sprite some por um instante, a cópia continua lá:

![Pixels que piscam, sem e com a cópia no fundo](docs/img/12-sprites-sem-pisca.png)

**A câmera é alta (2,4 m).** Vistos de cima, carros a distâncias diferentes caem em linhas diferentes da tela e disputam menos sprites.

## 8. Ganhar tempo no 6502

- **Laços desenrolados.** Os laços do chão e das paredes são escritos por extenso, sem contador. O código entra no meio deles por uma tabela de saltos, no ponto certo para a quantidade de tiles daquela linha.
- **Laços do chão na RAM do cartucho.** Eles rodam na PRG-RAM e deixam os três bancos de ROM livres para as tabelas que consultam.
- **O byte da tabela já é o endereço.** Os códigos são gravados com o bit 7 ligado. O valor lido vira direto a parte alta do próximo endereço (`$80`–`$FF`), sem somar nada.
- **Logaritmo no lugar de divisão.** Altura e compressão são guardadas em escala logarítmica, então multiplicar e dividir vira somar e subtrair.
- **Cópia atrás do feixe.** Os 960 bytes de tiles vão para uma segunda tela escondida, em 4 intervalos verticais. A ExRAM só existe uma vez, e trocá-la com a imagem no ar mostraria lixo. Por isso uma interrupção na linha 159 copia cada fileira logo **depois** de a TV ter passado por ela. A cópia leva cerca de 2,65 linhas por fileira, a TV leva 8, e mesmo assim a cópia não a alcança porque saiu bem atrás.

Para onde vai o tempo, medido em 30 segundos parado a pé e 30 segundos acelerando em linha reta ([`tools/testes/perfil.c`](tools/testes/perfil.c)):

| Etapa | A pé | Dirigindo |
|---|---|---|
| Chão | 28,1% | 38,4% |
| Sprites | 15,8% | 8,7% |
| Raios | 14,0% | 9,1% |
| Paredes | 13,2% | 5,2% |
| Envio para a tela (NMI e IRQ) | 10,0% | 11,2% |
| Projeção | 7,4% | 1,8% |
| Trânsito, movimento e física | 6,4% | 7,5% |
| Espera e resto | 5,1% | 18,2% |
| **Quadros por segundo** | **8,3** | **9,9** |

Os números mudam com o lugar e com o que está à vista.

## Montar

Você precisa de Python 3 com NumPy e Pillow, GCC e o `ca65`/`ld65` do [cc65](https://github.com/cc65/cc65).

```sh
make                                  # gera os tiles (~30 s em 16 núcleos) e monta a ROM
make CC65=/caminho/do/cc65/bin/       # se o ca65 não estiver no PATH
make run                              # abre no ares (flatpak)
make figuras                          # refaz as figuras 01 a 11 deste texto
```

### Testes

Os testes rodam a ROM em um núcleo libretro sem janela e comparam **cada pixel** da tela com o que o gerador em Python espera. Os núcleos não estão no repositório: ponha `mesen_libretro.so` e `nestopia_libretro.so` em `tools/testes/nucleos/`.

```sh
PARTS="poses0 poses1 pe0 anda0 troca0" TRAF="pisca0 transito" tools/testes/roda.sh
```

Nesta versão, 162 posições dirigindo e 140 a pé, com a câmera parada, saíram sem nenhum pixel errado, e nenhuma tela saiu pela metade em 263 conferidas com o carro andando.

## Arquivos

| Arquivo | O que faz |
|---|---|
| [`src/rua.s`](src/rua.s) | o jogo inteiro, em assembly 6502 |
| [`tools/genrua.py`](tools/genrua.py) | cidade, tiles do cenário e todas as tabelas |
| [`tools/vqlib.py`](tools/vqlib.py), [`nearest.c`](tools/nearest.c) | quantização vetorial |
| [`tools/objetos.py`](tools/objetos.py) | carros e personagem em sprites |
| [`tools/carro.py`](tools/carro.py) | carro dirigido e paletas |
| [`tools/fundo.py`](tools/fundo.py) | cópia dos carros em tiles de fundo |
| [`tools/figuras.py`](tools/figuras.py), [`figuras_rom.py`](tools/figuras_rom.py) | figuras deste texto |
| [`tools/testrua.py`](tools/testrua.py), [`testtraf.py`](tools/testtraf.py), [`tools/testes/`](tools/testes) | testes, medição de tempo e gravação do vídeo |

## Limites

- Só foi testado em emuladores (Mesen, Nestopia e ares), nunca em um console de verdade.
- O emulador precisa ter MMC5 completo: atributos estendidos, 32 KB de PRG-RAM e 1 MB de CHR.
- Os 3 primeiros tiles da primeira linha da tela aparecem sempre como céu, por uma limitação do MMC5.

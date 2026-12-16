# Inventário de design do Painel

Gerado por `ferramentas/inventario_design.py`. Rode de novo para ver o "depois".

- Arquivos CSS lidos: **24**
- Espaços distintos: **35** · tamanhos de letra: **31** · cantos: **26** · camadas (z-index): **30**
- Quebras de tela (@media): **10** (560px, 700px, 720px, 760px, 860px, 900px, 1100px, 1180px, 1279px, 1500px)
- Durações de movimento: **27** · curvas: **9** · @keyframes: **28**
- Cores soltas fora de `tema.css`: **64** distintas, **138** usos
- Seletores repetidos (mesmo seletor e mesma @media em mais de um lugar): **93**
- Riscos de corte/sobreposição: !important ×16, overflow: hidden ×42, position: absolute ×41, position: fixed ×14, position: sticky ×6

### Espaços (margin, padding, gap) (35 valores distintos)

| Valor | Usos |
|---|---|
| `8px` | 160 |
| `10px` | 148 |
| `12px` | 141 |
| `6px` | 128 |
| `4px` | 94 |
| `14px` | 91 |
| `16px` | 58 |
| `2px` | 46 |
| `18px` | 39 |
| `3px` | 27 |
| `7px` | 23 |
| `20px` | 19 |
| `9px` | 18 |
| `22px` | 15 |
| `5px` | 13 |
| `1px` | 11 |
| `24px` | 7 |
| `-8px` | 4 |
| `-6px` | 3 |
| `11px` | 3 |
| `-4px` | 2 |
| `13px` | 2 |
| `26px` | 2 |
| `30px` | 2 |
| `38px` | 2 |
| `70px` | 2 |
| `-1px` | 1 |
| `-5px` | 1 |
| `32px` | 1 |
| `36px` | 1 |
| `3vh` | 1 |
| `40px` | 1 |
| `63px` | 1 |
| `68px` | 1 |
| `90px` | 1 |

### Tamanhos de letra (31 valores distintos)

| Valor | Usos |
|---|---|
| `12px` | 102 |
| `13px` | 80 |
| `12.5px` | 70 |
| `13.5px` | 36 |
| `14px` | 22 |
| `15px` | 17 |
| `17px` | 9 |
| `16px` | 7 |
| `28px` | 6 |
| `18px` | 5 |
| `30px` | 4 |
| `12.5px !important` | 3 |
| `22px` | 3 |
| `24px` | 3 |
| `.75rem` | 2 |
| `.85rem` | 2 |
| `.9rem` | 2 |
| `19px` | 2 |
| `26px` | 2 |
| `32px` | 2 |
| `.72rem` | 1 |
| `1.05rem` | 1 |
| `1.25rem` | 1 |
| `1.3rem` | 1 |
| `1.5rem` | 1 |
| `12px !important` | 1 |
| `14.5px` | 1 |
| `1rem` | 1 |
| `20px` | 1 |
| `21px` | 1 |
| `36px` | 1 |

### Cantos (border-radius) (26 valores distintos)

| Valor | Usos |
|---|---|
| `999px` | 62 |
| `50%` | 43 |
| `12px` | 34 |
| `14px` | 27 |
| `16px` | 23 |
| `10px` | 19 |
| `18px` | 14 |
| `22px` | 11 |
| `8px` | 7 |
| `0` | 6 |
| `20px` | 6 |
| `3px` | 6 |
| `6px` | 5 |
| `9px` | 5 |
| `24px` | 4 |
| `11px` | 3 |
| `26px` | 3 |
| `0 4px 4px 0` | 2 |
| `0 12px 12px 0` | 1 |
| `12px 0 0 12px` | 1 |
| `2px` | 1 |
| `30px` | 1 |
| `4px` | 1 |
| `5px` | 1 |
| `7px` | 1 |
| `inherit` | 1 |

### Camadas (z-index) (30 valores distintos)

| Valor | Usos |
|---|---|
| `-1  (.fundo-bolhas)` | 1 |
| `1  (.dp-marca)` | 1 |
| `1  (.nf-pend-dia h3)` | 1 |
| `1  (.robo-vivo > i)` | 1 |
| `100  (.cg-veu)` | 1 |
| `101  (.cg-info)` | 1 |
| `2  (.dp-topo)` | 1 |
| `20  (.capsula)` | 1 |
| `20  (.nf-hotel-painel)` | 1 |
| `20  (.topo)` | 1 |
| `25  (.capsula)` | 1 |
| `3  (.mov-dica)` | 1 |
| `30  (.avisos)` | 1 |
| `30  (.fh-menu)` | 1 |
| `30  (.rodape)` | 1 |
| `35  (.busca-recente)` | 1 |
| `4  (.nf-acao)` | 1 |
| `4  (.nf-baixo)` | 1 |
| `40  (.escolha-menu)` | 1 |
| `40  (.nf-menu-lista)` | 1 |
| `45  (.escrever-fundo)` | 1 |
| `46  (.escrever-barra)` | 1 |
| `48  (.menu-op)` | 1 |
| `5  (.combo-lista)` | 1 |
| `5  (.grafico-dica)` | 1 |
| `50  (.janela-fundo)` | 1 |
| `55  (.envios-canto)` | 1 |
| `60  (.aviso-parado)` | 1 |
| `60  (.avisos-canto)` | 1 |
| `70  (.menu-email)` | 1 |

### Quebras de tela (10 valores distintos)

| Valor | Usos |
|---|---|
| `760px` | 13 |
| `1279px` | 9 |
| `1100px` | 5 |
| `900px` | 3 |
| `720px` | 2 |
| `1180px` | 1 |
| `1500px` | 1 |
| `560px` | 1 |
| `700px` | 1 |
| `860px` | 1 |

### Durações de movimento (27 valores distintos)

| Valor | Usos |
|---|---|
| `2s` | 40 |
| `3s` | 17 |
| `22s` | 14 |
| `18s` | 13 |
| `25s` | 9 |
| `4s` | 8 |
| `15s` | 6 |
| `1.3s` | 4 |
| `1s` | 4 |
| `45s` | 4 |
| `1.2s` | 3 |
| `1.6s` | 3 |
| `2.4s` | 3 |
| `0s` | 2 |
| `1.1s` | 2 |
| `1.4s` | 2 |
| `2.6s` | 2 |
| `55s` | 2 |
| `5s` | 2 |
| `9s` | 2 |
| `06s` | 1 |
| `1.8s` | 1 |
| `16s` | 1 |
| `2.2s` | 1 |
| `35s` | 1 |
| `7s` | 1 |
| `8s` | 1 |

### Curvas (9 valores distintos)

| Valor | Usos |
|---|---|
| `cubic-bezier(.2, .8, .2, 1)` | 17 |
| `ease-in-out` | 10 |
| `ease-out` | 8 |
| `cubic-bezier(.3, 1.6, .5, 1)` | 6 |
| `ease` | 6 |
| `linear` | 6 |
| `cubic-bezier(.3, 1.4, .5, 1)` | 3 |
| `cubic-bezier(.3, .7, .2, 1)` | 2 |
| `cubic-bezier(.3, 1.5, .5, 1)` | 2 |

### @keyframes (28 valores distintos)

| Valor | Usos |
|---|---|
| `anel-abre (componentes/Bloco.css)` | 1 |
| `aparece (componentes/Janela.css)` | 1 |
| `balanca (telas/VisaoGeral.css)` | 1 |
| `brilho (componentes/Graficos.css)` | 1 |
| `carga-enche (componentes/CarregandoTela.css)` | 1 |
| `carga-vai (componentes/CarregandoTela.css)` | 1 |
| `cg-gira (componentes/Carregando.css)` | 1 |
| `cg-pisca (componentes/Carregando.css)` | 1 |
| `dica (componentes/Graficos.css)` | 1 |
| `enche (telas/Robo.css)` | 1 |
| `entra (estilo/base.css)` | 1 |
| `gira (componentes/Bloco.css)` | 1 |
| `ma-respira (telas/Gerencia.css)` | 1 |
| `nf-chegou (telas/notas/Notas.css)` | 1 |
| `pisca (componentes/Bloco.css)` | 1 |
| `pisca-cx (moldura/Moldura.css)` | 1 |
| `ponto (componentes/Graficos.css)` | 1 |
| `ponto-chip (telas/VisaoGeral.css)` | 1 |
| `pula (componentes/Bloco.css)` | 1 |
| `pulsa (telas/VisaoGeral.css)` | 1 |
| `pulsa-em (telas/CaixaEntrada.css)` | 1 |
| `pulsa-robo (telas/Robo.css)` | 1 |
| `respira (telas/VisaoGeral.css)` | 1 |
| `respira-etapa (telas/Robo.css)` | 1 |
| `surge (estilo/base.css)` | 1 |
| `tela-entra (estilo/base.css)` | 1 |
| `treme (componentes/Bloco.css)` | 1 |
| `troca (componentes/Graficos.css)` | 1 |

### Cores soltas (64 valores distintos)

| Valor | Usos |
|---|---|
| `#fff` | 35 |
| `rgba(0, 0, 0, .45)` | 10 |
| `#222` | 7 |
| `rgba(0, 0, 0, .5)` | 7 |
| `rgba(0, 0, 0, .55)` | 6 |
| `#b30000` | 4 |
| `#f2f2f2` | 3 |
| `rgba(0, 0, 0, .6)` | 3 |
| `rgba(128,128,128,.25)` | 3 |
| `#111` | 2 |
| `#2e9e5b` | 2 |
| `#555` | 2 |
| `rgba(0, 0, 0, .35)` | 2 |
| `rgba(10, 24, 18, .34)` | 2 |
| `#14917f` | 1 |
| `#1d8098` | 1 |
| `#2f6f9f` | 1 |
| `#3a2a00` | 1 |
| `#3a3320` | 1 |
| `#3b82f6` | 1 |
| `#3cc6a3` | 1 |
| `#4d3b0c` | 1 |
| `#5fcde3` | 1 |
| `#636363` | 1 |
| `#6b7560` | 1 |
| `#6e5c2b` | 1 |
| `#6fb2e6` | 1 |
| `#7457a8` | 1 |
| `#8b9086` | 1 |
| `#8f978c` | 1 |
| `#999` | 1 |
| `#9a7314` | 1 |
| `#a9b59b` | 1 |
| `#b0457a` | 1 |
| `#b59cf0` | 1 |
| `#b8612f` | 1 |
| `#c2412f` | 1 |
| `#c98a00` | 1 |
| `#c9ced6` | 1 |
| `#d69a1e` | 1 |
| `#d9a21b` | 1 |
| `#e00000` | 1 |
| `#e2cf91` | 1 |
| `#e5bf5c` | 1 |
| `#f080b6` | 1 |
| `#f09a62` | 1 |
| `#f2dfaa` | 1 |
| `#f5b942` | 1 |
| `#f6ecc9` | 1 |
| `#ff8a7a` | 1 |
| `rgba(0, 0, 0, .04)` | 1 |
| `rgba(0,0,0,.18)` | 1 |
| `rgba(10, 24, 18, .3)` | 1 |
| `rgba(128,128,128,.12)` | 1 |
| `rgba(128,128,128,.3)` | 1 |
| `rgba(128,128,128,.35)` | 1 |
| `rgba(224, 0, 0, .13)` | 1 |
| `rgba(255, 255, 255, .04)` | 1 |
| `rgba(255, 255, 255, .12)` | 1 |
| `rgba(255, 255, 255, .28)` | 1 |
| `rgba(255, 255, 255, .35)` | 1 |
| `rgba(255, 255, 255, .9)` | 1 |
| `rgba(34, 46, 39, .94)` | 1 |
| `rgba(40, 46, 36, .14)` | 1 |

### Sombras (50 valores distintos)

| Valor | Usos |
|---|---|
| `0 4px 12px -6px rgba(0, 0, 0, .45)` | 6 |
| `inset 0 0 0 1.5px var(--verde)` | 6 |
| `0 0 0 3px var(--verde-suave)` | 5 |
| `0 0 0 0 var(--verde)` | 3 |
| `0 18px 44px -18px rgba(0, 0, 0, .55)` | 3 |
| `0 30px 80px -30px rgba(0, 0, 0, .6)` | 3 |
| `inset 0 0 0 1px var(--vidro-borda)` | 3 |
| `0 0 0 7px transparent` | 2 |
| `0 10px 20px -14px var(--sombra)` | 2 |
| `0 24px 60px -24px rgba(0, 0, 0, .55)` | 2 |
| `0 6px 16px -8px rgba(0, 0, 0, .45)` | 2 |
| `inset 0 0 0 1px currentColor` | 2 |
| `inset 0 0 0 2px var(--azul-texto)` | 2 |
| `0 -12px 32px -24px var(--sombra)` | 1 |
| `0 0 0 0 color-mix(in srgb, var(--verde) 55%, transparent)` | 1 |
| `0 0 0 1.5px var(--c, var(--verde)), 0 4px 12px -6px rgba(0, ` | 1 |
| `0 0 0 1px var(--vidro-borda), 0 8px 24px rgba(0,0,0,.18)` | 1 |
| `0 0 0 2px var(--sel-fundo)` | 1 |
| `0 0 0 2px var(--verde), 0 10px 24px -16px var(--sombra)` | 1 |
| `0 0 0 3px var(--verde)` | 1 |
| `0 0 0 3px var(--verde), 0 14px 30px -14px var(--sombra)` | 1 |
| `0 0 0 3px var(--vermelho-suave)` | 1 |
| `0 0 0 3px var(--vidro-forte)` | 1 |
| `0 0 0 6px var(--vermelho-suave)` | 1 |
| `0 0 0 8px color-mix(in srgb, var(--verde) 0%, transparent)` | 1 |
| `0 0 0 8px transparent` | 1 |
| `0 10px 22px -12px var(--sombra)` | 1 |
| `0 10px 22px -12px var(--verde-esc)` | 1 |
| `0 10px 24px -16px var(--sombra)` | 1 |
| `0 10px 30px -12px rgba(0, 0, 0, .5)` | 1 |
| `0 12px 24px -16px var(--sombra)` | 1 |
| `0 12px 30px -12px rgba(0, 0, 0, .5)` | 1 |
| `0 14px 34px -14px rgba(0, 0, 0, .55)` | 1 |
| `0 16px 36px -14px rgba(0, 0, 0, .5)` | 1 |
| `0 18px 40px -18px rgba(0, 0, 0, .5)` | 1 |
| `0 18px 44px -18px rgba(0, 0, 0, .5)` | 1 |
| `0 1px 4px rgba(0, 0, 0, .35)` | 1 |
| `0 22px 44px -30px var(--sombra)` | 1 |
| `0 24px 48px -20px var(--sombra)` | 1 |
| `0 24px 50px -24px var(--sombra)` | 1 |
| `0 6px 16px -6px rgba(0, 0, 0, .45)` | 1 |
| `0 8px 16px -10px rgba(0, 0, 0, .5)` | 1 |
| `0 8px 18px -10px rgba(0, 0, 0, .5)` | 1 |
| `inset 0 -2px 0 var(--verde)` | 1 |
| `inset 0 0 0 1.5px color-mix(in srgb, var(--verde) 60%, trans` | 1 |
| `inset 0 0 0 1.5px var(--ambar-texto)` | 1 |
| `inset 0 0 0 1.5px var(--vermelho)` | 1 |
| `inset 0 1px 0 var(--luz), 0 18px 40px -28px var(--sombra)` | 1 |
| `inset 0 1px 0 var(--luz), 0 26px 46px -26px var(--sombra)` | 1 |
| `inset 3px 0 0 var(--verde)` | 1 |

### Seletores repetidos

| Seletor | @media | Onde |
|---|---|---|
| `.anel` | - | componentes/Graficos.css ×2 |
| `.anel-e-fatos` | - | telas/VisaoGeral.css ×2 |
| `.atencao-item` | - | telas/VisaoGeral.css ×2 |
| `.aviso-desfazer` | - | componentes/Avisos.css ×2 |
| `.barra-linha` | - | telas/VisaoGeral.css ×2 |
| `.bloco` | - | componentes/Bloco.css, telas/VisaoGeral.css ×2 |
| `.bolinha` | - | componentes/Bloco.css ×2 |
| `.bolinha.anim-gira::after` | - | componentes/Bloco.css ×2 |
| `.bolinha.anim-pulsa::after` | - | componentes/Bloco.css ×2 |
| `.c-onde` | - | telas/correio/Correio.css ×2 |
| `.classificador button` | - | telas/CaixaEntrada.css ×2 |
| `.classificador button:hover` | - | telas/CaixaEntrada.css ×2 |
| `.divisor:focus-visible i` | - | telas/CaixaEntrada.css ×2 |
| `.dois-numeros > div` | - | telas/Robo.css ×2 |
| `.dp dt` | - | telas/notas/NotaPrevista.css ×2 |
| `.dp h4` | - | telas/notas/NotaPrevista.css ×2 |
| `.em` | - | telas/CaixaEntrada.css ×2 |
| `.em:focus-visible` | - | telas/CaixaEntrada.css ×2 |
| `.envio-cartao i` | - | telas/correio/Envios.css ×2 |
| `.etapas i` | - | telas/Robo.css ×3 |
| `.etapas i.agora` | - | telas/Robo.css ×2 |
| `.etapas i.feita` | - | telas/Robo.css ×2 |
| `.fato-linha` | - | telas/Robo.css ×2 |
| `.fg-cab` | - | telas/correio/Correio.css ×2 |
| `.fg-l` | - | telas/correio/Correio.css ×2 |
| `.fila-linha` | - | telas/Robo.css ×2 |
| `.lista-ferr` | - | telas/CaixaEntrada.css, telas/correio/Correio.css ×2 |
| `.ma-cartao` | - | telas/Gerencia.css ×2 |
| `.ma-cartao b` | - | telas/Gerencia.css ×2 |
| `.ma-cartao small` | - | telas/Gerencia.css ×2 |
| `.ma-cartao-var` | - | telas/Gerencia.css ×2 |
| `.ma-cartoes` | - | telas/Gerencia.css ×2 |
| `.ma-contra` | - | telas/Gerencia.css ×2 |
| `.ma-fatias li` | - | telas/Gerencia.css ×2 |
| `.ma-filtros` | - | telas/Gerencia.css ×2 |
| `.ma-frases` | - | telas/Gerencia.css ×2 |
| `.ma-frases li` | - | telas/Gerencia.css ×2 |
| `.ma-frases li::before` | - | telas/Gerencia.css ×2 |
| `.ma-frescor` | - | telas/Gerencia.css ×2 |
| `.ma-frescor span.atrasado` | - | telas/Gerencia.css ×2 |
| `.ma-grade` | - | telas/Gerencia.css ×2 |
| `.ma-taxa b` | - | telas/Gerencia.css ×2 |
| `.ma-taxa small` | - | telas/Gerencia.css ×3 |
| `.ma-taxas` | - | telas/Gerencia.css ×2 |
| `.ma-topo` | - | telas/Gerencia.css ×2 |
| `.ma-topo-texto` | - | telas/Gerencia.css ×2 |
| `.nf-dados` | - | telas/notas/Notas.css ×2 |
| `.nf-formulario .nf-sub` | - | telas/notas/Notas.css ×2 |
| `.nf-nota` | - | telas/notas/Notas.css ×2 |
| `.nf-nota` | @media (max-width: 1180px) | telas/notas/Notas.css ×2 |
| `.nf-pend` | - | telas/notas/Notas.css ×3 |
| `.nf-pend-acoes .botao` | - | telas/notas/Notas.css ×2 |
| `.nf-pend-cab` | - | telas/notas/Notas.css ×2 |
| `.nf-pend-dia h3` | - | telas/notas/Notas.css ×2 |
| `.nf-pend-estado` | - | telas/notas/Notas.css ×2 |
| `.nf-pend-estado.ok` | - | telas/notas/Notas.css ×2 |
| `.nf-pend-lista` | - | telas/notas/Notas.css ×2 |
| `.nf-pend-nome` | - | telas/notas/Notas.css ×2 |
| `.nf-pend.aberta` | - | telas/notas/Notas.css ×2 |
| `.nf-pend.pronta` | - | telas/notas/Notas.css ×2 |
| `.nf-pend::before` | - | telas/notas/Notas.css ×2 |
| `.nf-tela` | - | telas/notas/Notas.css ×2 |
| `.numero` | - | telas/VisaoGeral.css ×2 |
| `.numero-valor` | - | telas/VisaoGeral.css ×2 |
| `.numero:hover .numero-valor` | - | telas/VisaoGeral.css ×2 |
| `.partes i` | - | telas/VisaoGeral.css ×2 |
| `.partes li` | - | telas/VisaoGeral.css ×2 |
| `.pasta` | - | telas/CaixaEntrada.css ×2 |
| `.pasta:is(button):hover` | - | telas/CaixaEntrada.css ×2 |
| `.pc-fora` | - | telas/CaixaEntrada.css, telas/VisaoGeral.css ×2 |
| `.pc-ok` | - | telas/CaixaEntrada.css, telas/VisaoGeral.css ×2 |
| `.principal.nf` | - | telas/notas/Notas.css ×2 |
| `.qt` | - | telas/CaixaEntrada.css ×2 |
| `.ra-passos` | - | telas/Robo.css ×2 |
| `.resumo` | - | telas/VisaoGeral.css ×2 |
| `.robo-aviso` | - | telas/Robo.css ×2 |
| `.robo-recado` | - | telas/Robo.css ×2 |
| `.rodape` | - | moldura/Moldura.css ×2 |
| `.topo-busca` | - | moldura/Moldura.css ×2 |
| `.trilha-anel` | - | componentes/Graficos.css ×2 |
| `0%` | - | componentes/Bloco.css, telas/CaixaEntrada.css, telas/Robo.css, telas/VisaoGeral.css, telas/notas/Notas.css ×8 |
| `100%` | - | componentes/Bloco.css, telas/CaixaEntrada.css, telas/Robo.css, telas/VisaoGeral.css, telas/notas/Notas.css ×8 |
| `40%` | - | componentes/Bloco.css, telas/notas/Notas.css ×2 |
| `50%` | - | componentes/Bloco.css, componentes/Carregando.css, componentes/Graficos.css, moldura/Moldura.css, telas/Gerencia.css, telas/Robo.css, telas/VisaoGeral.css ×7 |
| `60%` | - | componentes/Bloco.css, telas/VisaoGeral.css ×2 |
| `70%` | - | componentes/Bloco.css, telas/CaixaEntrada.css, telas/Robo.css, telas/VisaoGeral.css ×5 |
| `90%` | - | componentes/Bloco.css, telas/VisaoGeral.css ×2 |
| `:root` | - | estilo/tema.css, telas/agentes/Agentes.css ×2 |
| `:root[data-tema="escuro"]` | - | estilo/tema.css, telas/agentes/Agentes.css ×2 |
| `body` | - | estilo/base.css ×2 |
| `from` | - | componentes/CarregandoTela.css, componentes/Graficos.css, componentes/Janela.css, estilo/base.css, telas/Robo.css, telas/VisaoGeral.css ×11 |
| `input` | - | estilo/base.css ×2 |
| `to` | - | componentes/Bloco.css, componentes/Carregando.css, componentes/CarregandoTela.css, estilo/base.css ×4 |

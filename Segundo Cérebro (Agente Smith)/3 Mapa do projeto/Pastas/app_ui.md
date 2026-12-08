---
tipo: pasta
pasta: "3 Mapa do projeto/Pastas"
pai: "[[Pastas e arquivos]]"
risco: azul
tags: [cerebro/pastas, risco/azul]
---
# app_ui

> [!risco-azul] Risco azul · Tela do Painel
> o que a equipe vê; mexer seguindo o Padrão de design e com capturas.

O que o servidor do Painel entrega pronto. **Desde 27/11/2026 a tela é React** (código em `app_react/`); aqui fica só o que já sai montado.

## O que tem dentro
- `v2/`: a tela **montada** (`index.html` + `assets/`), gerada por `npm run build` dentro de `app_react/`. Não se edita à mão.
- `agentes/mapa.json`: os blocos e ligações do mapa dos Agentes do Smith (só o administrador recebe).
- `assinaturas/`: selos dos agentes (PNG) usados nos e-mails.
- `icone.ico` / `icone.png`: ícone do app.

## Como o Claude mexe
- Mudança de tela vai em `app_react/src/` e depois `npm run build` (o `v2/` muda junto e sobe no mesmo commit).
- Seguir o [[Padrão de design]] e as leis de UX; fotografar no modo demonstração (claro e escuro, 1100 a 1920 px), sem texto cortado.

## Nunca
- Editar `v2/` à mão. Pôr dado real de hóspede em foto ou teste.

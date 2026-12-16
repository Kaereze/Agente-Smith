"""Inventário de design do Painel: lê todos os .css de app_react/src e escreve Segundo Cérebro/6 Documentos/Design/inventario.md.
Mostra o "antes/depois" em números: espaços, letras, cantos, camadas, movimento, cores soltas, seletores repetidos e quebras de tela."""
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SRC = RAIZ / "app_react" / "src"
SAIDA = RAIZ / "Segundo Cérebro (Agente Smith)" / "6 Documentos" / "Design" / "inventario.md"


def regras(texto):
    """(seletor, corpo, @media ou '') de cada regra, sem entrar em @keyframes."""
    texto = re.sub(r"/\*.*?\*/", "", texto, flags=re.S)
    achados, pilha, i, n = [], [], 0, len(texto)
    inicio = 0
    while i < n:
        c = texto[i]
        if c == "{":
            cab = texto[inicio:i].strip()
            pilha.append((cab, i + 1))
            inicio = i + 1
        elif c == "}":
            if pilha:
                cab, ini = pilha.pop()
                corpo = texto[ini:i]
                if "{" not in corpo and not cab.startswith("@"):
                    medias = " ".join(p[0] for p in pilha if p[0].startswith("@media"))
                    achados.append((cab, corpo, medias))
            inicio = i + 1
        elif c == ";" and not pilha:
            inicio = i + 1
        i += 1
    return achados


def tabela(titulo, contador, nota=""):
    linhas = [f"### {titulo} ({len(contador)} valores distintos)", nota] if nota else [f"### {titulo} ({len(contador)} valores distintos)"]
    linhas += ["", "| Valor | Usos |", "|---|---|"] + [f"| `{v}` | {n} |" for v, n in sorted(contador.items(), key=lambda t: (-t[1], t[0]))] + [""]
    return "\n".join(linhas)


def main():
    arquivos = sorted(SRC.rglob("*.css"))
    esp, letras, cantos, z, quebras, tempos, curvas, cores, na_regua = (Counter() for _ in range(9))
    sombras, seletores, flags, anim = Counter(), defaultdict(list), Counter(), Counter()
    for arq in arquivos:
        rel = arq.relative_to(SRC).as_posix()
        texto = arq.read_text(encoding="utf-8")
        for m in re.findall(r"@media[^{]*\((?:max|min)-width:\s*(\d+)px\)", texto):
            quebras[f"{m}px"] += 1
        for m in re.findall(r"@keyframes\s+([\w-]+)", texto):
            anim[f"{m} ({rel})"] += 1
        for cab, corpo, media in regras(texto):
            for sel in [s.strip() for s in cab.split(",")]:
                seletores[(sel, media)].append(rel)
            for prop, val in re.findall(r"([\w-]+)\s*:\s*([^;]+)", corpo):
                val = val.strip()
                if prop in ("margin", "padding", "gap", "row-gap", "column-gap") or prop.startswith(("margin-", "padding-")):
                    for v in re.findall(r"-?\d+(?:\.\d+)?(?:px|rem|em|vh|vw)", val):
                        esp[v] += 1
                elif prop == "font-size":
                    (na_regua if "var(--tx-" in val else letras)[val if "var(--tx-" not in val else "tx"] += 1
                elif prop == "border-radius":
                    (na_regua if "var(--raio-" in val else cantos)[val if "var(--raio-" not in val else "raio"] += 1
                elif prop == "z-index":
                    z[f"{val}  ({cab[:40]})"] += 1
                elif prop == "box-shadow" and val != "none":
                    sombras[val[:60]] += 1
                elif prop in ("transition", "animation"):
                    for t in re.findall(r"\b(\d*\.?\d+m?s)\b", val):
                        tempos[t] += 1
                    for c in re.findall(r"cubic-bezier\([^)]*\)|ease-in-out|ease-out|ease-in|\bease\b|linear", val):
                        curvas[c] += 1
                if "!important" in val:
                    flags["!important"] += 1
                if prop == "overflow" and "hidden" in val:
                    flags["overflow: hidden"] += 1
                if prop == "position" and val in ("absolute", "fixed", "sticky"):
                    flags[f"position: {val}"] += 1
                if not rel.endswith("tema.css"):
                    for c in re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)", val):
                        cores[c] += 1
    repetidos = {k: v for k, v in seletores.items() if len(v) > 1}
    partes = [
        "# Inventário de design do Painel", "",
        "Gerado por `ferramentas/inventario_design.py`. Rode de novo para ver o \"depois\".", "",
        f"- Arquivos CSS lidos: **{len(arquivos)}** · letras e cantos já na régua (`--tx-*`, `--raio-*`): **{sum(na_regua.values())}** usos",
        f"- Espaços fora da régua: **{len(esp)}** valores distintos · tamanhos de letra fora da régua: **{len(letras)}** · cantos fora da régua: **{len(cantos)}** · camadas (z-index): **{len(z)}**",
        f"- Quebras de tela (@media): **{len(quebras)}** ({', '.join(sorted(quebras, key=lambda v: int(v[:-2])))})",
        f"- Durações de movimento: **{len(tempos)}** · curvas: **{len(curvas)}** · @keyframes: **{len(anim)}**",
        f"- Cores soltas fora de `tema.css`: **{len(cores)}** distintas, **{sum(cores.values())}** usos",
        f"- Seletores repetidos (mesmo seletor e mesma @media em mais de um lugar): **{len(repetidos)}**",
        "- Riscos de corte/sobreposição: " + ", ".join(f"{k} ×{v}" for k, v in sorted(flags.items())), "",
        tabela("Espaços (margin, padding, gap)", esp), tabela("Tamanhos de letra", letras), tabela("Cantos (border-radius)", cantos),
        tabela("Camadas (z-index)", z), tabela("Quebras de tela", quebras), tabela("Durações de movimento", tempos), tabela("Curvas", curvas),
        tabela("@keyframes", anim), tabela("Cores soltas", cores), tabela("Sombras", sombras),
        "### Seletores repetidos", "", "| Seletor | @media | Onde |", "|---|---|---|",
    ]
    partes += [f"| `{s}` | {m or '-'} | {', '.join(sorted(set(v)))} ×{len(v)} |" for (s, m), v in sorted(repetidos.items())]
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text("\n".join(partes) + "\n", encoding="utf-8")
    print(f"Escrito {SAIDA.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

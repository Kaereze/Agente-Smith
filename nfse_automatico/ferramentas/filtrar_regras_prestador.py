"""Extrai, da aba de regras de negócio (RN) do Anexo I já convertida em texto, as regras que valem para um DPS enviado
pelo PRESTADOR (colunas marcadas com "V") e que tocam o grupo infDPS.

Passo a passo:
    python ferramentas/dump_xlsx.py referencias/oficiais/documentacao_homologacao/<anexo_i_prodrest>.xlsx saida_texto/anexo_i
    python ferramentas/filtrar_regras_prestador.py saida_texto/anexo_i/7_RN_DPS_NFS_e_1_01.txt saida_texto/regras_prestador.txt

(O nome do arquivo 7_RN... pode mudar conforme a versão do anexo. A tabela tem células mescladas: confira as regras
 importantes também na planilha original.)
"""
import re
import sys
from pathlib import Path


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    entrada, saida = Path(sys.argv[1]), Path(sys.argv[2])
    regras = []
    for ln in entrada.read_text(encoding="utf-8").split("\n"):
        p = [x.strip() for x in ln.split(" | ")]
        if len(p) < 10 or not re.fullmatch(r"\d+", p[0]):
            continue
        caminho, campo, regra, aplic, efeito, cod, msg = p[1], p[2], p[3], p[4], p[5], p[6], p[7]
        if "DPS/infDPS" not in caminho or not cod.startswith("E") or p[9] != "V":
            continue
        regras.append(f"{cod} [n{p[8]}] {caminho}{campo}\n    REGRA: {regra[:420]}\n    MSG: {msg[:200]}  ({aplic}/{efeito})")
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text("\n".join(regras), encoding="utf-8")
    print(f"{len(regras)} regras gravadas em {saida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

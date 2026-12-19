"""Confere, SEM internet e SEM certificado, se o DPS gerado a partir de um arquivo de dados passa no XSD oficial.

Use antes de cada tentativa de emissão: o governo reporta um erro por vez, e o XSD pega os erros de estrutura aqui.

    python ferramentas/validar_dps_contra_xsd.py nfse/dados_teste.json
    python ferramentas/validar_dps_contra_xsd.py nfse/dados_teste_2.json --xsd referencias/oficiais/xsd_prod_restrita/DPS_v1.01.xsd
"""
import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from nfse import dps  # noqa: E402

XSD_PADRAO = RAIZ / "referencias" / "oficiais" / "xsd_prod_restrita" / "DPS_v1.01.xsd"
XSD_PRODUCAO = RAIZ / "referencias" / "oficiais" / "xsd_producao_1.02" / "DPS_v1.02.xsd"   # perfil "producao"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dados", nargs="?", default="nfse/nota.json", help="arquivo de dados (padrão: nfse/nota.json)")
    ap.add_argument("--xsd", default=None, help="padrão: DPS_v1.01.xsd (perfil teste) ou DPS_v1.02.xsd (perfil producao)")
    args = ap.parse_args()
    d = dps.de_json(args.dados)
    achados = dps.problemas(d)
    print(f"DPS nº {d.n_dps} | valor R$ {d.valor} | tomador: {d.tomador_nome or '(não identificado)'}")
    if achados:
        print("DADOS COM PROBLEMA:\n  - " + "\n  - ".join(achados))
        return 1
    xsd = args.xsd or str(XSD_PRODUCAO if d.perfil == dps.PERFIL_PRODUCAO else XSD_PADRAO)
    print(f"Perfil: {d.perfil} | XSD: {Path(xsd).name}")
    erros = dps.validar_xsd(dps.montar_dps(d), xsd)
    if erros:
        print("O XSD RECUSOU:\n  - " + "\n  - ".join(erros))
        return 1
    print("VÁLIDO no XSD oficial.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

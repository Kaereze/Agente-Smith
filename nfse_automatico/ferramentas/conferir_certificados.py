"""Confere TODOS os certificados de uma pasta (validade, CNPJ) e monta/atualiza a tabela de hotéis `nfse/hoteis.json`.

    $s = Read-Host -AsSecureString "Senha"; $env:NFSE_CERT_SENHA = [Net.NetworkCredential]::new("", $s).Password
    python ferramentas/conferir_certificados.py "C:\\Users\\redea\\Desktop\\CERTIFICADOS TESTE"

- A senha vem da variável NFSE_CERT_SENHA (ou é digitada); é tentada em todos os arquivos. Quem tiver outra senha aparece como
  "senha não confere" e é só repetir com a senha certa (a tabela mantém o que já foi achado).
- Nada é enviado à internet. A tabela `nfse/hoteis.json` tem CNPJ de hotel e fica FORA do GitHub (.gitignore).
- Os campos `im` (inscrição municipal) e `cod_municipio` (IBGE de 7 dígitos) ficam vazios: preencha à mão, um por hotel.
"""
import getpass
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from nfse import certificado  # noqa: E402

TABELA = RAIZ / "nfse" / "hoteis.json"


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    pasta = Path(sys.argv[1])
    senha = os.environ.get("NFSE_CERT_SENHA") or getpass.getpass("Senha do certificado (não aparece na tela): ")
    tabela = json.loads(TABELA.read_text(encoding="utf-8")) if TABELA.exists() else {}
    hoje = datetime.now(timezone.utc)
    arquivos = sorted(p for p in pasta.iterdir() if p.suffix.lower() in (".pfx", ".p12"))
    ok = venc = falha = 0
    print(f"{'ARQUIVO':32} {'CNPJ':16} {'VENCE':11} SITUAÇÃO")
    for p in arquivos:
        try:
            c = certificado.carregar(str(p), senha)
        except certificado.CertificadoInvalido as erro:
            falha += 1
            print(f"{p.name:32} {'-':16} {'-':11} {erro}")
            continue
        vencido = c.valido_ate < hoje
        dias = (c.valido_ate - hoje).days
        situ = "VENCIDO" if vencido else ("vence em %d dias" % dias if dias < 60 else "ok")
        venc += vencido
        ok += not vencido
        print(f"{p.name:32} {c.cnpj or '(sem CNPJ)':16} {c.valido_ate:%d/%m/%Y} {situ}")
        antigo = tabela.get(p.name, {})
        tabela[p.name] = {"nome_certificado": c.nome, "cnpj": c.cnpj, "valido_ate": f"{c.valido_ate:%Y-%m-%d}",
                          "pfx": str(p), "im": antigo.get("im", ""), "cod_municipio": antigo.get("cod_municipio", "")}
    TABELA.write_text(json.dumps(tabela, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{len(arquivos)} arquivos: {ok} ok, {venc} vencidos, {falha} com senha que não confere. Tabela: {TABELA}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

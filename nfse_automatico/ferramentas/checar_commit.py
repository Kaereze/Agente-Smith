"""Checagem antes de cada commit (gancho .githooks/pre-commit).

1. Nenhum arquivo de credencial (.pfx, .p12, .pem, .key, .env), nem saída/dados de teste deste PC.
2. Nenhum conteúdo com cara de credencial (chave privada, senha do certificado escrita).
3. Nenhum CPF/CNPJ válido que não seja o de exemplo (ADR-05: dado real nunca em teste nem em documento).
   Os arquivos de `referencias/` (documentação oficial do governo) não entram nessa conferência.
4. Ruff sem erro (se estiver instalado) e todos os testes passando.

Ligar neste PC (uma vez):  git config core.hooksPath .githooks
"""
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from nfse import validacao  # noqa: E402

NOMES_PROIBIDOS = re.compile(r"(\.(pfx|p12|pem|key)$|(^|/)\.env$|(^|/)dados_teste(_\d+)?\.json$|^saida_nfse_teste/)", re.IGNORECASE)
PADROES = {
    "chave privada": re.compile(r"-----BEGIN (RSA |EC |ENCRYPTED )?PRIVATE KEY-----"),
    "senha do certificado escrita": re.compile(r"NFSE_CERT_SENHA\s*=\s*[\"'][^\"']"),
}
DOC = re.compile(r"(?<![\d./-])(\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}|\d{3}\.?\d{3}\.?\d{3}-?\d{2})(?![\d./-])")
# Números inventados e conhecidos (mesma lista do projeto original, ADR-05). Número novo = use um destes
# ou gere um inválido (troque o último dígito).
DOCS_DE_EXEMPLO = {"11144477735", "52998224725", "12345678909", "01234567890", "98765432100", "12345678000195", "11222333000181"}
PASTAS_SEM_CONFERENCIA_DE_DOC = ("referencias/",)


def _so_digitos(texto):
    return re.sub(r"\D", "", texto)


def docs_validos_de_verdade(texto):
    """CPF/CNPJ que passam no dígito verificador e não são o de exemplo. Só o número de ocorrências é usado."""
    achados = set()
    for m in DOC.findall(texto):
        d = _so_digitos(m)
        if d in DOCS_DE_EXEMPLO or len(set(d)) == 1:
            continue
        if (len(d) == 11 and validacao.cpf_valido(d)) or (len(d) == 14 and validacao.cnpj_valido(d)):
            achados.add(d)
    return achados


def _git(*args):
    return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, check=True).stdout


def arquivos_no_commit():
    saida = _git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
    return [p for p in saida.decode("utf-8").split("\0") if p]


def problemas(arquivos, ler):
    achados = []
    for rel in arquivos:
        if NOMES_PROIBIDOS.search(rel):
            achados.append(f"{rel} (credencial, dado ou saída de teste: nunca sobe)")
            continue
        texto = ler(rel) or ""
        achados += [f"{rel} ({tipo})" for tipo, padrao in PADROES.items() if padrao.search(texto)]
        if not rel.startswith(PASTAS_SEM_CONFERENCIA_DE_DOC):
            n = len(docs_validos_de_verdade(texto))
            if n:
                achados.append(f"{rel} ({n} CPF/CNPJ válido fora da lista de exemplos: use 111.444.777-35 / 11.222.333/0001-81 ou troque o último dígito)")
    return achados


def _ler_do_indice(rel):
    try:
        dados = _git("show", f":{rel}")
    except subprocess.CalledProcessError:
        return ""
    return "" if len(dados) > 5_000_000 else dados.decode("utf-8", errors="ignore")


def main():
    sys.stderr.reconfigure(encoding="utf-8")
    achados = problemas(arquivos_no_commit(), _ler_do_indice)
    if achados:
        print("COMMIT BARRADO: isto não pode ir pro GitHub:", *achados, sep="\n  - ", file=sys.stderr)
        print("Tire do commit com:  git restore --staged <arquivo>", file=sys.stderr)
        return 1
    ruff = None
    if importlib.util.find_spec("ruff") is not None:      # sem o ruff instalado, o python devolve 1 e pareceria erro de código
        ruff = subprocess.run([sys.executable, "-m", "ruff", "check", "--quiet", "."], cwd=RAIZ).returncode
    if ruff == 1:
        print("COMMIT BARRADO: o ruff achou erro no código (veja acima).", file=sys.stderr)
        return 1
    if ruff not in (0, 1):
        print("Aviso: ruff não instalado; pulei essa conferência (pip install -r requirements-dev.txt).", file=sys.stderr)
    if subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=RAIZ).returncode:
        print("COMMIT BARRADO: há testes falhando (veja acima).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

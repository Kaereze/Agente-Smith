"""Trava contra CPF/CNPJ de hóspede em teste ou documento (LGPD, 27/10/2026).

O gancho de commit (ferramentas/checar_commit.py) compara com os backups da Central, mas só roda num PC que tem `estado/`.
Esta trava roda em qualquer lugar (casa, GitHub): qualquer CPF/CNPJ com dígitos verificadores válidos que apareça em
teste, cofre, CHANGELOG ou ferramentas, e que não esteja na lista abaixo, derruba os testes.

- EXEMPLOS: números inventados e conhecidos, pode usar à vontade.
- JA_EXISTIAM: impressão digital (SHA-256) dos números que já estavam nos testes em 27/10/2026 (só o resumo, nunca o
  número). Não crescem: número novo = use um exemplo, ou gere um inválido (ex.: troque o último dígito).
config.json fica de fora: os CNPJ lá são dos hotéis da rede, não de hóspedes.
"""
import hashlib
import re
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
EXTENSOES = (".py", ".md", ".html", ".js", ".txt", ".csv", ".bat", ".ps1", ".yml", ".json")
FORA = ("config.json", "package-lock.json")
EXEMPLOS = {"11144477735", "52998224725", "12345678909", "01234567890", "98765432100", "12345678000195", "11222333000181"}
JA_EXISTIAM = {
    "0601892f5b4c6830",
    "2eb50f04f470e2ad",
    "3ac88f4fa49c0530",
    "3e1074392928a50d",
    "9514d11150f2aa0f",
    "a0d33d1ff01c9725",
    "c357f5777da814c0",
    "c6fd69145051398f",
    "dba7f60663000b6a",
    "eba12a00a77c344f",
    "f15ac3c815973ffb",
    "fa53f235dd429db4",
    # 19/12/2026: CNPJ dos HOTEIS (prestador) do projeto de emissao em nfse_automatico/ (so CNPJ de 14 digitos; nenhum CPF, nenhum tomador)
    "1c1f2f36cc8faf3e",
    "212583b1ab1b6ab2",
    "27db007bd3498f16",
    "2f50ed89357fad0f",
    "54d7cfc98e612ca4",
    "9e23169f8acd6570",
    "a004fba8eb1cc717",
    "a9892e684249087a",
    "c12a28d973b42ecd",
    "e3ca2baab2de2714",
    # 21/12/2026: CNPJ dos HOTEIS das fichas novas do NFS-e (so prestador; nenhum CPF, nenhum tomador)
    "02b95376cf2c1a07",
    "04463882e63218f9",
    "05ba32d4dfba43de",
    "05e664482ac579e4",
    "101bbf922cc12462",
    "150ae38e0dd58d83",
    "166d4a4b9175e916",
    "274b5714cdcc732b",
    "29520a2a91f28900",
    "3cb0ac7291f7669e",
    "457580485d449e66",
    "4b66bcfaa549a8b0",
    "5b3f07db758529b6",
    "6ac5cf21b4aa8709",
    "6c43a85f90e0e15e",
    "6ef01030cfde62fd",
    "78582879a5182d8c",
    "790ab6b45fc19d48",
    "7a4ea76be28091db",
    "7d76536c54975cd8",
    "7eb8de54867bee65",
    "7eec021014cee3dc",
    "8004fd484fbf5b39",
    "889f9707b19f4455",
    "8a3e3e2446d97320",
    "901649211cdd7a29",
    "938c52203c9be7fc",
    "940699b66c03a5c2",
    "9e13aa59dd9172d8",
    "abc8778f93c7b72e",
    "b27fdaaf540972e0",
    "b3e9751deadcd97c",
    "b8139ae7fec210f0",
    "babbb36abcb77324",
    "bbd2115b3deb5536",
    "c121c248670d06e4",
    "c379b091e3c8317b",
    "c5f386002a1735ae",
    "c698be88ba45c322",
    "d0531fe178b6ecc5",
    "d09c6c97bd9f961c",
    "e29c8a54c94fe78f",
    "e660e329b4a3518e",
    "f0926a0b6ac498ee",
    "f6552c6afa0cc6d4",
    "fbd1880a97fd4098",
    "fd229978c4164276",
}
NUMERO = re.compile(r"(?<![\d.\-/])(\d{3}\.\d{3}\.\d{3}-\d{2}|\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}|\d{11}|\d{14})(?!\d)")


def cpf_valido(d):
    if len(d) != 11 or len(set(d)) == 1:
        return False
    for n in (9, 10):
        soma = sum(int(d[i]) * (n + 1 - i) for i in range(n))
        if int(d[n]) != ((soma * 10) % 11) % 10:
            return False
    return True


def cnpj_valido(d):
    if len(d) != 14 or len(set(d)) == 1:
        return False
    pesos = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    for n in (12, 13):
        p = pesos if n == 12 else [6] + pesos
        resto = sum(int(d[i]) * p[i] for i in range(n)) % 11
        if int(d[n]) != (0 if resto < 2 else 11 - resto):
            return False
    return True


def documentos_validos(texto):
    """Dígitos de cada CPF/CNPJ válido do texto (com ou sem pontuação)."""
    achados = set()
    for m in NUMERO.finditer(texto):
        d = re.sub(r"\D", "", m.group(1))
        if cpf_valido(d) or cnpj_valido(d):
            achados.add(d)
    return achados


def impressao(d):
    return hashlib.sha256(d.encode()).hexdigest()[:16]


def novos(texto):
    return {d for d in documentos_validos(texto) if d not in EXEMPLOS and impressao(d) not in JA_EXISTIAM}


def arquivos_do_projeto():
    try:
        saida = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=RAIZ, capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return []
    nomes = [p for p in saida.decode("utf-8").split("\0") if p]
    return [RAIZ / n for n in nomes if n.endswith(EXTENSOES) and n.rsplit("/", 1)[-1] not in FORA]


def test_o_detector_acha_so_numero_valido():
    assert documentos_validos("CPF 111.444.777-35 e 11144477736 e CNPJ 11.222.333/0001-81 e 12.345.678/0001-96") == {
        "11144477735", "11222333000181"}
    assert novos("CPF 111.444.777-35") == set()
    base = "390533447"   # monta um CPF válido na hora (sem escrevê-lo aqui): fora das listas, a trava barra
    for n in (9, 10):
        base += str(((sum(int(base[i]) * (n + 1 - i) for i in range(n)) * 10) % 11) % 10)
    assert cpf_valido(base) and novos(f"CPF {base}") == {base}


def test_nenhum_cpf_ou_cnpj_novo_em_teste_ou_documento():
    arquivos = arquivos_do_projeto()
    if not arquivos:
        return   # sem git (pacote do pendrive): nada a conferir
    achados = []
    for arq in arquivos:
        try:
            texto = arq.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        achados += [f"{arq.relative_to(RAIZ).as_posix()} ({len(novos(texto))} número(s) válido(s))" for _ in [0] if novos(texto)]
    assert not achados, ("CPF/CNPJ válido fora das listas (pode ser de hóspede de verdade). Use 111.444.777-35 / 11.222.333/0001-81, "
                         "ou troque o último dígito para ficar inválido: " + "; ".join(achados))

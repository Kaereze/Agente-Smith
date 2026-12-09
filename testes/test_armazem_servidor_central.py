"""servidor_central/armazem.py: devolver o WAL para o banco principal (09/12/2026, achado: o WAL só cresce sem isto,
e toda leitura fica mais pesada a cada dia — 20 MB depois de só 9 dias no ar)."""
from pathlib import Path

from servidor_central.armazem import Armazem

P = "planilha-de-teste"


def test_checkpoint_devolve_o_wal_ao_banco_principal(tmp_path):
    caminho = tmp_path / "central.sqlite"
    a = Armazem(str(caminho))
    a.criar_aba_log(P, "Aba", ["id"])
    a.anexar_linhas(P, "Aba", [[str(i)] for i in range(500)])   # várias transações: o WAL cresce
    wal = Path(f"{caminho}-wal")
    assert wal.exists() and wal.stat().st_size > 0

    travado, no_wal, levadas = a.checkpoint()

    assert travado == 0   # ninguém segurava o banco: o checkpoint terminou de verdade (não só tentou)
    assert no_wal > 0 and levadas == no_wal   # havia página para levar, e TODAS foram levadas ao banco principal
    # PASSIVE não encolhe o arquivo do WAL no disco (para isso seria preciso TRUNCATE, que pode esperar um leitor) —
    # o que importa é não sobrar página pendente (achado acima); o banco continua intacto e consultável depois
    assert wal.exists()
    assert a.ler_abas(P, ["Aba"])[0]["Aba"] == [["id"]] + [[str(i)] for i in range(500)]
    a.fechar()


def test_checkpoint_no_banco_em_memoria_nao_derruba_nada():
    """O vigia roda `armazem.checkpoint()` mesmo quando o banco é `:memory:` (como nos testes do vigia) — sem WAL de
    verdade, é um "não fiz nada", nunca um erro."""
    a = Armazem()
    a.criar_aba_log(P, "Aba", ["id"])
    assert a.checkpoint()[0] == 0

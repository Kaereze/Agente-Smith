"""12/12/2026: o robô não pode travar o Outlook de quem está usando, sem deixar e-mail para trás.
Tudo com um Outlook de mentira, em memória: nenhum Outlook de verdade é tocado."""
import datetime
import types

import confirmar_nfs
from emails import cortesia, vigia_outlook


# ---------- adiar e respirar ----------
def test_adia_enquanto_usa_o_outlook_mas_nunca_para_sempre():
    agora, usando = [0.0], [True]
    educado = cortesia.Adiamento(espera_max=60, usando=lambda: usando[0], relogio=lambda: agora[0])
    assert educado.adiar("conferencia")
    agora[0] = 59
    assert educado.adiar("conferencia")
    agora[0] = 60
    assert not educado.adiar("conferencia")   # passou do limite: roda assim mesmo
    agora[0] = 70
    assert educado.adiar("conferencia")       # a passada seguinte ganha uma espera nova
    usando[0] = False
    assert not educado.adiar("conferencia")   # parou de usar: roda já


def test_espera_zero_desliga_o_adiamento():
    assert not cortesia.Adiamento(espera_max=0, usando=lambda: True).adiar("vigia")


def test_respirar_faz_a_pausa_curta():
    pausas = []
    cortesia.respirar(dormir=pausas.append)
    assert pausas == [cortesia.PAUSA] and 0 < cortesia.PAUSA <= 1


def test_nos_testes_ninguem_esta_usando():
    assert cortesia.usando_outlook() is False


# ---------- leitura em bloco (confirmar_nfs) ----------
class Tabela:
    def __init__(self, ids):
        self.resto, self.Columns = list(ids), types.SimpleNamespace(RemoveAll=lambda: None, Add=lambda _c: None)

    @property
    def EndOfTable(self):
        return not self.resto

    def GetArray(self, n):
        lote, self.resto = self.resto[:n], self.resto[n:]
        return [(i,) for i in lote]


class Outlook:
    def __init__(self, ids, com_tabela=True, ruins=()):
        self.ids, self.abertos, self.ruins = list(ids), [], set(ruins)
        itens = types.SimpleNamespace(Restrict=lambda _f: [types.SimpleNamespace(EntryID=i) for i in self.ids])
        pasta = types.SimpleNamespace(Items=itens)
        if com_tabela:
            pasta.GetTable = lambda _f: Tabela(self.ids)
        self.conta = types.SimpleNamespace(DeliveryStore=types.SimpleNamespace(StoreID="loja", GetDefaultFolder=lambda _n: pasta))

    def GetItemFromID(self, entry, loja):
        assert loja == "loja"
        if entry in self.ruins:
            raise RuntimeError("ocupado")
        self.abertos.append(entry)
        return types.SimpleNamespace(EntryID=entry)


def _novos(ns, vistos, **kw):
    return [i.EntryID for i in confirmar_nfs._ainda_nao_vistos(ns, ns.conta, 5, "[SentOn] >= 'x'", vistos, **kw)]


def test_so_abre_o_que_e_novo_mesmo_chegando_milhares_de_uma_vez():
    todos = [f"e{i}" for i in range(2500)]   # mais de um bloco de 1.000
    ns = Outlook(todos)
    assert _novos(ns, set(todos[:1000])) == todos[1000:]
    assert ns.abertos == todos[1000:]


def test_sem_a_tabela_le_um_a_um_como_antes():
    ns = Outlook(["a", "b"], com_tabela=False)
    assert _novos(ns, {"a"}) == ["a", "b"]   # quem chama pula o que já viu, como sempre fez


def test_email_que_nao_abriu_fica_para_a_proxima_volta():
    ns, vistos = Outlook(["a", "b", "c"], ruins=["b"]), set()
    assert _novos(ns, vistos) == ["a", "c"]
    ns.ruins = set()
    assert _novos(ns, {"a", "c"}) == ["b"]


def test_limite_por_caixa_continua_valendo():
    assert _novos(Outlook(["a", "b", "c"]), set(), max_itens=2) == ["a", "b"]


# ---------- vigia: conta primeiro, procura onde mudou ----------
class Pasta:
    def __init__(self):
        self.ids, self.procuras = [], 0

    @property
    def Count(self):
        return len(self.ids)

    def Restrict(self, _filtro):
        self.procuras += 1
        return [types.SimpleNamespace(EntryID=i, Class=43) for i in self.ids]


def _caixa():
    pastas = {5: Pasta(), 6: Pasta()}
    conta = types.SimpleNamespace(SmtpAddress="nf@exemplo.com.br", DeliveryStore=types.SimpleNamespace(
        GetDefaultFolder=lambda n: types.SimpleNamespace(Items=pastas[n])))
    return pastas, types.SimpleNamespace(Accounts=[conta])


def _vigia():
    relogio = [datetime.datetime(2026, 12, 12, 14, 0)]

    def passa(segundos):
        relogio[0] += datetime.timedelta(seconds=segundos)

    return vigia_outlook.Vigia(relogio=lambda: relogio[0]), passa


def test_so_procura_na_pasta_em_que_a_contagem_mudou():
    pastas, ns = _caixa()
    vig, passa = _vigia()
    vig.novidades(ns)
    passa(10)
    vig.novidades(ns)
    assert (pastas[5].procuras, pastas[6].procuras) == (1, 1)   # só a da partida
    pastas[6].ids = [f"r{i}" for i in range(300)]   # 300 chegando juntos
    passa(10)
    assert vig.novidades(ns) == {"enviado": 0, "recebido": 300, "saiu": 0}
    assert (pastas[5].procuras, pastas[6].procuras) == (1, 2)


def test_um_entra_e_outro_sai_e_pego_na_passada_completa():
    pastas, ns = _caixa()
    vig, passa = _vigia()
    pastas[6].ids = ["velho"]
    vig.novidades(ns)
    pastas[6].ids = ["novo"]   # a contagem não muda
    passa(10)
    assert vig.novidades(ns)["recebido"] == 0
    passa(60)
    assert vig.novidades(ns)["recebido"] == 1


def test_saida_da_caixa_de_entrada_continua_contando():
    pastas, ns = _caixa()
    vig, passa = _vigia()
    pastas[6].ids = ["a", "b"]
    vig.novidades(ns)
    pastas[6].ids = ["a"]
    passa(10)
    assert vig.novidades(ns)["saiu"] == 1

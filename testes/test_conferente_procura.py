"""Procura do e-mail de solicitação (consolidado) num Outlook DE MENTIRA, em memória: nenhum Outlook de verdade é tocado.
Reproduz o caso do PC do João (02/12/2026): muitos pedidos pendentes cujo e-mail não está mais na caixa."""
import datetime

import conferente

AGORA = datetime.datetime(2026, 12, 2, 17, 0)
CAIXA = "hotel@exemplo.com.br"


class Item:
    def __init__(self, entry, corpo, assunto, conta_aberturas):
        self.EntryID, self.Subject, self._corpo, self._conta = entry, assunto, corpo, conta_aberturas
        self.HTMLBody, self.Categories, self.salvo = "<p></p>", "", 0

    @property
    def Body(self):   # abrir o texto é o que pesa no Outlook: contamos cada vez
        self._conta[0] += 1
        return self._corpo

    def Save(self):
        self.salvo += 1


class Itens(list):
    def Sort(self, *_a):
        pass


class Pasta:
    def __init__(self, itens=(), subpastas=()):
        self.Items, self.Folders = Itens(itens), list(subpastas)


class Loja:
    StoreID = "loja"

    def __init__(self, entrada):
        self.entrada = entrada

    def GetDefaultFolder(self, _n):
        return self.entrada


class Conta:
    def __init__(self, entrada):
        self.SmtpAddress, self.DeliveryStore = CAIXA, Loja(entrada)


class Namespace:
    def __init__(self, entrada):
        self.Accounts, self.entrada = [Conta(entrada)], entrada

    def GetItemFromID(self, entry, _loja=None):
        pastas = [self.entrada] + self.entrada.Folders
        return next(i for p in pastas for i in p.Items if i.EntryID == entry)


class Outlook:
    Inspectors = []


class Registro:
    def __init__(self, codigos):
        self.solicitacoes = {}
        self.emails = {c: {"destinatario": CAIXA, "assunto": "Solicitação NF", "refs": [], "precisa_atualizar": True} for c in codigos}


def caixa(aberturas, itens_por_pasta=300, subpastas=3):
    def pasta(prefixo):
        return [Item(f"{prefixo}-{i}", "um e-mail qualquer do hotel", "assunto", aberturas) for i in range(itens_por_pasta)]
    return Pasta(pasta("in"), [Pasta(pasta(f"sub{n}")) for n in range(subpastas)])


def codigo(n):
    return f"NF-{n:010X}"


def preparar(monkeypatch):
    conferente._codigos_do_item.clear()
    monkeypatch.setattr(conferente, "PAUSA_S", 0)
    monkeypatch.setattr(conferente, "ORCAMENTO_PROCURA_S", 60.0)
    monkeypatch.setattr(conferente, "assunto_com_contador", lambda a, *_x: a)
    monkeypatch.setattr(conferente, "categorias_atualizadas", lambda a, *_x: a)
    monkeypatch.setattr(conferente, "resumo_email", lambda _s: (1, 1, False))


def test_cada_email_e_aberto_uma_vez_e_depois_a_procura_espera(monkeypatch):
    preparar(monkeypatch)
    aberturas = [0]
    ns, reg = Namespace(caixa(aberturas)), Registro([codigo(n) for n in range(40)])   # 40 pedidos que não estão na caixa
    conferente.atualizar_consolidados(Outlook(), ns, reg, AGORA)
    assert aberturas[0] == 1200                                    # 300 + 3 subpastas, UMA vez (antes: 1200 x 40 = 48.000)
    for minuto in range(1, 10):                                    # as voltas seguintes não procuram: estão esperando
        conferente.atualizar_consolidados(Outlook(), ns, reg, AGORA + datetime.timedelta(minutes=minuto))
    assert aberturas[0] == 1200
    conferente.atualizar_consolidados(Outlook(), ns, reg, AGORA + datetime.timedelta(minutes=11))
    assert aberturas[0] == 1200                                    # passou a espera: procura de novo sem reabrir nada
    assert {d["tentativas"] for d in reg.emails.values()} == {2}


def test_email_que_esta_numa_subpasta_continua_ganhando_o_selo(monkeypatch):
    preparar(monkeypatch)
    aberturas = [0]
    entrada = caixa(aberturas, 50, 2)
    alvo = Item("alvo", f"Código de envio: {codigo(1)}", "Solicitação NF - Hotel", aberturas)
    entrada.Folders[1].Items.append(alvo)
    reg = Registro([codigo(1), codigo(2)])
    assert conferente.atualizar_consolidados(Outlook(), Namespace(entrada), reg, AGORA) == 1
    assert alvo.salvo == 1 and reg.emails[codigo(1)]["precisa_atualizar"] is False
    assert reg.emails[codigo(1)]["entry_id_recebido"] == "alvo" and "procurar_depois" not in reg.emails[codigo(1)]
    assert reg.emails[codigo(2)]["precisa_atualizar"] is True and reg.emails[codigo(2)]["tentativas"] == 1


def test_email_que_chega_depois_e_achado_na_proxima_procura(monkeypatch):
    preparar(monkeypatch)
    aberturas = [0]
    entrada = caixa(aberturas, 20, 0)
    reg = Registro([codigo(7)])
    conferente.atualizar_consolidados(Outlook(), Namespace(entrada), reg, AGORA)
    antes = aberturas[0]
    entrada.Items.insert(0, Item("novo", f"Código de envio: {codigo(7)}", "Solicitação NF", aberturas))
    assert conferente.atualizar_consolidados(Outlook(), Namespace(entrada), reg, AGORA + datetime.timedelta(minutes=11)) == 1
    assert aberturas[0] - antes <= 3                              # só abre o e-mail novo, não os 20 de antes


def test_resposta_do_hospede_com_o_codigo_nao_ganha_selo(monkeypatch):
    preparar(monkeypatch)
    entrada = Pasta([Item("re", f"Código de envio: {codigo(3)}", "RE: Solicitação NF", [0])])
    assert conferente.atualizar_consolidados(Outlook(), Namespace(entrada), Registro([codigo(3)]), AGORA) == 0


def test_sem_tempo_para_a_procura_continua_depois_sem_penalizar(monkeypatch):
    preparar(monkeypatch)
    aberturas = [0]
    ns, reg = Namespace(caixa(aberturas, 100, 0)), Registro([codigo(9)])
    monkeypatch.setattr(conferente, "ORCAMENTO_PROCURA_S", 0.0)
    conferente.atualizar_consolidados(Outlook(), ns, reg, AGORA)
    assert aberturas[0] == 0 and "tentativas" not in reg.emails[codigo(9)]
    monkeypatch.setattr(conferente, "ORCAMENTO_PROCURA_S", 60.0)
    conferente.atualizar_consolidados(Outlook(), ns, reg, AGORA)
    assert aberturas[0] == 100 and reg.emails[codigo(9)]["tentativas"] == 1


def test_a_lista_de_contas_e_pedida_uma_vez_por_volta(monkeypatch):
    """12/12/2026: Outlook travando no PC do João. Eram 1.640 pendentes e 19 contas, e o robô perguntava as contas
    ao Outlook de novo para cada pendente (~65 s por volta). Agora é uma vez, tenha quantos pendentes tiver."""
    class Contando(Namespace):
        pedidas = 0

        @property
        def Accounts(self):
            type(self).pedidas += 1
            return self._contas

        @Accounts.setter
        def Accounts(self, contas):
            self._contas = contas

    registro = Registro([codigo(n) for n in range(200)])
    for n, dados in enumerate(registro.emails.values()):
        if n % 2:   # metade é de caixa que não está neste Outlook (o caso que mais pesava)
            dados["destinatario"] = "outra.caixa@exemplo.com.br"
    achados = conferente._achar_pendentes(Contando(caixa([0], itens_por_pasta=1, subpastas=0)), registro, AGORA)
    assert achados == {}
    assert Contando.pedidas == 1

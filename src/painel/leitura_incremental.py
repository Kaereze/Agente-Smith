"""A volta do Painel só com o que mudou (01/12/2026, fase 1 do plano de dados).

Com o servidor central, cada Painel baixava as abas internas (uns 2 MB, 6 mil linhas) a cada 15 s mesmo sem nada novo: sete PCs
repetindo o mesmo pedido, e o servidor lendo e montando tudo para cada um. O servidor já sabe dizer a versão de cada aba
(`versoes_das_abas`: 2 ms, 1 KB). Aqui o Painel pergunta primeiro e só lê as abas cuja versão mudou; das outras usa a cópia da volta
anterior.

Rede de segurança: a cada `tudo_a_cada` segundos relê tudo, mesmo com a versão igual (cobre, por exemplo, um banco restaurado de
backup, em que a versão pode voltar atrás). O botão de recarregar (`forcar`) também lê tudo.

A aba de comandos mora no Google (é por ela que se liga o servidor e se manda atualizar): com o servidor ligado ela é olhada a cada
`comandos_a_cada` segundos, não a cada volta. Sem `versoes_das_abas` no backend (Google puro, demonstração) nada muda: lê tudo a
cada volta, como sempre.
"""
import time


class LeituraIncremental:
    def __init__(self, relogio=time.monotonic, tudo_a_cada=120, comandos_a_cada=30, aba_comandos=""):
        self.relogio = relogio
        self.tudo_a_cada, self.comandos_a_cada, self.aba_comandos = tudo_a_cada, comandos_a_cada, aba_comandos
        self._guardadas = {}                     # aba -> (versão, faixa, linhas) da última leitura boa
        self._tudo_em = self._comandos_em = -1e9
        self.ultima = {"lidas": 0, "guardadas": 0, "tudo": True}   # o que a última volta fez (para teste e diagnóstico)

    def ler(self, backend, central, nomes, faixas=None, forcar=False, sempre_ler=()):
        """Igual a `backend.ler_abas(central, nomes, faixas=faixas)` -> ({aba: linhas}, {aba: erro}), mas só lê o que mudou.
        `sempre_ler`: abas que precisam vir frescas nesta volta (ex.: a Tratamento inteira, que é a conferência dela)."""
        faixas = faixas or {}
        versoes_de = getattr(backend, "versoes_das_abas", None)
        if versoes_de is None:
            return backend.ler_abas(central, nomes, faixas=faixas)
        agora = self.relogio()
        nomes = list(dict.fromkeys(nomes))
        if self.aba_comandos in nomes and not forcar and agora - self._comandos_em < self.comandos_a_cada:
            nomes.remove(self.aba_comandos)
        try:
            versoes = dict(versoes_de(central, nomes) or {})
        except Exception:   # servidor não respondeu: a leitura normal logo abaixo dá o erro de sempre
            versoes = {}
        tudo = bool(forcar) or not versoes or agora - self._tudo_em >= self.tudo_a_cada
        guardadas, a_ler = {}, []
        for nome in nomes:
            g = self._guardadas.get(nome)
            if (not tudo and nome not in sempre_ler and nome in versoes and g is not None
                    and g[0] == versoes[nome] and g[1] == faixas.get(nome, "")):
                guardadas[nome] = list(g[2])
            else:
                a_ler.append(nome)
        lidas, erros = {}, {}
        if a_ler:
            lidas, erros = backend.ler_abas(central, a_ler, faixas={n: f for n, f in faixas.items() if n in a_ler})
        for nome in a_ler:   # a versão foi pedida ANTES da leitura: se algo gravou no meio, a próxima volta lê de novo (nunca fica velho)
            if nome in lidas and nome not in erros and nome in versoes:
                self._guardadas[nome] = (versoes[nome], faixas.get(nome, ""), list(lidas[nome]))
            else:
                self._guardadas.pop(nome, None)
        if tudo and a_ler:
            self._tudo_em = agora
        if self.aba_comandos in a_ler:
            self._comandos_em = agora
        self.ultima = {"lidas": len(a_ler), "guardadas": len(guardadas), "tudo": tudo}
        lidas.update(guardadas)
        return lidas, erros

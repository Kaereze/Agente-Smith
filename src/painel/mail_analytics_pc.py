"""Recuperar dias do Mail Analytics a pedido do Painel (João, 03/12/2026: o PC da Camila ficou sem gravar de 26/11 a 01/12).

O Mail Analytics é outro programa, instalado em C:\\MailAnalytics em cada PC. Ele aceita `robo.py --data=AAAA-MM-DD` e, ao gravar,
atualiza a linha do mesmo dia e hotel (rodar de novo não duplica). O Painel do PC do operador só o chama, um dia de cada vez:

- o único programa executado é o robô do próprio Mail Analytics, sem shell, e a única coisa que vem do pedido são as DUAS DATAS,
  conferidas aqui (formato, no passado, no máximo 45 dias atrás, no máximo 10 dias por pedido);
- um pedido de cada vez por PC; a saída vai para o log_execucao.txt do Mail Analytics, como na execução automática;
- o Outlook daquele PC precisa estar aberto (regra do próprio Mail Analytics).
"""
import datetime
import os
import re
import socket
import subprocess
import threading
from pathlib import Path

from sistema.log_util import configurar_logging

logger = configurar_logging("mail_analytics_pc")

COMANDO = "mail_dias"                 # "mail_dias 2026-11-26 2026-12-01"
COMANDO_ATUALIZAR = "mail_atualizar"   # sem nada depois: git pull fixo na pasta do Mail Analytics (atualizar_aqui)
PASTA = Path(r"C:\MailAnalytics")
MAX_DIAS, MAX_ATRAS = 10, 45
LIMITE_POR_DIA_S = 40 * 60
_rodando = threading.Lock()


def datas_do_pedido(comando, hoje=None):
    """'mail_dias A B' -> [datas de A até B]. ValueError com a frase para a tela quando o pedido não vale."""
    hoje = hoje or datetime.date.today()
    m = re.fullmatch(rf"{COMANDO} (\d{{4}}-\d{{2}}-\d{{2}}) (\d{{4}}-\d{{2}}-\d{{2}})", str(comando or "").strip())
    if not m:
        raise ValueError("diga o primeiro e o último dia")
    try:
        ini, fim = datetime.date.fromisoformat(m.group(1)), datetime.date.fromisoformat(m.group(2))
    except ValueError:
        raise ValueError("data que não existe")
    if fim < ini:
        raise ValueError("o último dia é antes do primeiro")
    if fim >= hoje:
        raise ValueError("só dá para recuperar dias que já passaram")
    if (hoje - ini).days > MAX_ATRAS:
        raise ValueError(f"só até {MAX_ATRAS} dias atrás")
    dias = [ini + datetime.timedelta(days=i) for i in range((fim - ini).days + 1)]
    if len(dias) > MAX_DIAS:
        raise ValueError(f"no máximo {MAX_DIAS} dias por vez")
    return dias


FIM = "Mail Analytics:"     # começo da 2ª resposta, quando os dias terminam de rodar
COMECOU = "comecei"
PEDIDOS_NA_TELA = 12


def situacao(resposta, idade_min, validade_min):
    """Respostas de um pedido -> (código, frase curta para a tela). `resposta` = textos que o PC mandou, na ordem."""
    final = next((r for r in resposta if r.startswith(FIM)), "")
    if final:
        return ("falhou" if "falhou" in final else "feito"), final[len(FIM):].strip()
    if not resposta:
        if idade_min > validade_min:
            return "sem_resposta", "o PC não respondeu a tempo"
        return "esperando", "esperando o PC pegar o pedido"
    ultima = resposta[-1]
    if ultima.startswith(COMECOU):
        return "rodando", "rodando no PC dele"
    if ultima == "comando desconhecido":
        return "falhou", "o Painel desse PC precisa ser atualizado"
    return "falhou", ultima


def _limite_min(de, ate):
    """Tempo máximo que um pedido pode ficar rodando (o limite de cada dia vezes os dias pedidos)."""
    try:
        dias = (datetime.date.fromisoformat(ate) - datetime.date.fromisoformat(de)).days + 1
    except ValueError:
        dias = 1
    return max(1, dias) * LIMITE_POR_DIA_S / 60


def pedidos(linhas, validade_min, agora=None):
    """Linhas da aba Comandos_PC -> os pedidos de dias do Mail Analytics, do mais novo para o mais antigo."""
    agora = agora or datetime.datetime.now()
    feitos, respostas = {}, {}
    for linha in (linhas or [])[1:]:
        quando, id_c, para, comando, por, resposta = (str(v).strip() for v in (list(linha) + [""] * 6)[:6])
        partes = comando.split()
        if len(partes) != 3 or partes[0] != COMANDO:
            continue
        if resposta:
            respostas.setdefault((id_c, para.lower()), []).append(resposta)
        else:
            feitos[(id_c, para.lower())] = {"quando": quando, "pc": para, "por": por, "de": partes[1], "ate": partes[2]}
    lista = []
    for chave, p in feitos.items():
        try:
            idade = (agora - datetime.datetime.fromisoformat(p["quando"].replace(" ", "T"))).total_seconds() / 60
        except ValueError:
            idade = validade_min + 1
        codigo, texto = situacao(respostas.get(chave, []), idade, validade_min)
        if codigo == "rodando" and idade > _limite_min(p["de"], p["ate"]):   # PC antigo ou reiniciado não avisa o fim
            codigo, texto = "sem_resposta", "começou, mas o PC não avisou o fim"
        lista.append({**p, "situacao": codigo, "texto": texto})
    return sorted(lista, key=lambda p: p["quando"], reverse=True)


def pc_do_agente(pcs, agente):
    """O PC que roda o Mail Analytics deste agente (ligado primeiro). PC só de painel (o notebook servidor) nunca."""
    seus = [p for p in pcs if p.get("agente") == agente and p.get("papel") != "so_painel"]
    return min(seus, key=lambda p: not p.get("online")) if seus else None


def controle(linhas, pcs, validade_min, agora=None):
    """O que o painel de controle mostra: o PC de cada agente e os últimos pedidos."""
    nomes = {p["pc"].lower(): p.get("agente", "") for p in pcs}
    todos = [{**p, "agente": nomes.get(p["pc"].lower(), "")} for p in pedidos(linhas, validade_min, agora)]
    agentes = {}
    for agente in sorted({p.get("agente", "") for p in pcs} - {""}):
        pc = pc_do_agente(pcs, agente)
        if pc:
            agentes[agente] = {"pc": pc["pc"], "online": bool(pc.get("online")),
                               "pedido": next((p for p in todos if p["pc"].lower() == pc["pc"].lower()), None)}
    return {"agentes": agentes, "pedidos": todos[:PEDIDOS_NA_TELA]}


LIMITE_GIT_S = 180


def _git():
    """O git do PC: o do PATH ou o do instalador padrão do Git for Windows (o Painel pode subir sem o PATH do usuário)."""
    import shutil
    achado = shutil.which("git")
    if achado:
        return achado
    for candidato in (r"C:\Program Files\Git\cmd\git.exe", r"C:\Program Files (x86)\Git\cmd\git.exe"):
        if Path(candidato).exists():
            return candidato
    return "git"


def _pastas_das_tarefas(rodar=subprocess.run):
    """Pastas que as tarefas agendadas MailAnalytics_* chamam (06/12/2026: no PC da Camila ele não está em nenhum lugar
    padrão). Lê "...\\<pasta>\\.Bat\\..." dos argumentos das tarefas; comando fixo, só leitura."""
    texto = _texto_das_tarefas(rodar)
    achadas = []
    padroes = (r'([A-Za-z]:\\[^"\r\n|]*?)\\(?:\.Bat|src)\\', r'([A-Za-z]:\\[^"\r\n|]*?)\\robo\.py', r'\|([A-Za-z]:\\[^"\r\n|]+?)\s*$')
    for padrao in padroes:
        for trecho in re.findall(padrao, texto, flags=re.MULTILINE):
            p = Path(trecho.strip().rstrip("\\"))
            if p not in achadas:
                achadas.append(p)
    return achadas


def _texto_das_tarefas(rodar=subprocess.run):
    """'executável argumentos|pasta de início' de cada ação das tarefas MailAnalytics_*, uma por linha ('' se não der)."""
    # UTF-8 dos dois lados (06/12/2026: "C:\Users\Usuário" chegava como "Usu rio" e a pasta não era achada)
    script = ("[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
              "Get-ScheduledTask -TaskName 'MailAnalytics_*' -ErrorAction SilentlyContinue | "
              "ForEach-Object { $_.Actions | ForEach-Object { $_.Execute + ' ' + $_.Arguments + '|' + $_.WorkingDirectory } }")
    try:
        r = rodar(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], capture_output=True, text=True,
                  encoding="utf-8", errors="replace", timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError):
        return ""
    return r.stdout or ""


def _nao_achei():
    """Frase de 'não está instalado' com o que as tarefas deste PC mostram (para achar o caminho sem adivinhar)."""
    tarefas = " / ".join(l.strip() for l in _texto_das_tarefas().splitlines() if l.strip())
    return ("o Mail Analytics não está instalado neste PC (procurei em C:\\MailAnalytics, na Área de Trabalho e nas tarefas"
            + (f"; tarefas: {tarefas[:110]}" if tarefas else "; nenhuma tarefa MailAnalytics_*") + ")")


def _pastas_possiveis():
    """Onde o Mail Analytics pode estar: C:\\MailAnalytics (padrão), na Área de Trabalho (como no notebook) ou onde as
    tarefas agendadas dele apontam."""
    casa = Path(os.environ.get("USERPROFILE", str(Path.home())))
    mesas = [casa / "Desktop", casa / "OneDrive" / "Desktop", casa / "OneDrive" / "Área de Trabalho"]
    fixas = [PASTA] + [m / nome for m in mesas for nome in ("Mail Analitycs", "Mail Analytics", "Mail-Analytics", "MailAnalytics", "Mails Analytcs", "Mails Analytics")]
    return fixas + [p for p in _pastas_das_tarefas() if p not in fixas]


def atualizar_aqui(pasta=None, rodar=subprocess.run):
    """O notebook administrador pede pela rede (João, 06/12/2026: "manda atualizar os outros PCs pela rede"): traz o
    código novo do Mail Analytics DESTE PC do GitHub. Comando fixo (`git pull --ff-only` na pasta do Mail Analytics):
    o pedido não escolhe pasta, comando nem versão; alteração local no PC não é atropelada (o --ff-only recusa).
    A escuta do Mail Analytics percebe o código novo e reinicia sozinha; o robô agendado já roda o novo.
    -> {"pc", "pasta", "antes", "depois", "saida"} (+ "erro")."""
    pasta = Path(pasta) if pasta else next((p for p in _pastas_possiveis() if (p / ".git").exists()), PASTA)
    resposta = {"pc": socket.gethostname(), "pasta": str(pasta)}
    if not (pasta / ".git").exists():
        resposta["erro"] = f"o Mail Analytics deste PC ({pasta}) não é uma cópia do GitHub (sem .git)"
        logger.warning(f"⚠️ Atualizar Mail Analytics: {resposta['erro']}")
        return resposta
    git, sem_janela = _git(), getattr(subprocess, "CREATE_NO_WINDOW", 0)

    def versao():
        r = rodar([git, "-C", str(pasta), "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=30,
                  creationflags=sem_janela)
        return (r.stdout or "").strip()

    resposta["antes"] = versao()
    r = rodar([git, "-C", str(pasta), "pull", "--ff-only"], capture_output=True, text=True, timeout=LIMITE_GIT_S,
              creationflags=sem_janela)
    resposta["depois"] = versao()
    resposta["saida"] = ((r.stdout or "").strip().splitlines() or [""])[-1][:200]
    if r.returncode != 0:
        resposta["erro"] = ((r.stderr or "").strip() or f"saída {r.returncode}")[-300:]
    logger.info(f"🔄 Mail Analytics deste PC a pedido do notebook administrador: {resposta['antes']} → {resposta['depois']}"
                f"{' · ' + resposta['erro'] if 'erro' in resposta else ''}")
    return resposta


COMANDO_CONVERTER = "mail_converter_git"
REPOSITORIO = "https://github.com/Kaereze/Mail-Analytics.git"
RAMO = "master"
LIMITE_PIP_S = 15 * 60
_convertendo = threading.Lock()


def converter_para_git(pasta=None, rodar=subprocess.run, hoje=None):
    """João, 06/12/2026: o Mail Analytics do PC da Camila (C:\\MailAnalytics) foi instalado como cópia solta, sem .git, e não
    se atualiza pela rede. Comandos e endereço fixos; só age numa pasta com robo.py e SEM .git:
    1. cópia de segurança de tudo menos .venv (robocopy para <pasta>_antes_do_git_AAAAMMDD);
    2. git init + origin fixo + fetch + reset --hard origin/master: o código passa a ser o do GitHub; o que o git não guarda
       (config/*.json deste PC, credenciais, .venv, logs, caches) fica como está;
    3. pip install -r requirements.txt na .venv do próprio Mail Analytics.
    -> (ok, frase)."""
    import datetime as _dt
    pasta = Path(pasta) if pasta else next((p for p in _pastas_possiveis() if (p / "robo.py").exists()), PASTA)
    if not (pasta / "robo.py").exists():
        return False, _nao_achei()
    if (pasta / ".git").exists():
        return False, f"{pasta} já é cópia do GitHub (use mail_atualizar)"
    git, sem_janela = _git(), getattr(subprocess, "CREATE_NO_WINDOW", 0)
    copia = pasta.parent / f"{pasta.name}_antes_do_git_{(hoje or _dt.date.today()):%Y%m%d}"

    def passo(cmd, limite=LIMITE_GIT_S):
        r = rodar(cmd, capture_output=True, text=True, timeout=limite, creationflags=sem_janela)
        return r.returncode, ((r.stderr or "") + (r.stdout or "")).strip()

    codigo, saida = passo(["robocopy", str(pasta), str(copia), "/E", "/XD", ".venv", "/R:1", "/W:1", "/NFL", "/NDL", "/NP"], 600)
    if codigo >= 8:   # robocopy: 0-7 = copiou; 8+ = falhou
        return False, f"não fiz nada: a cópia de segurança falhou ({saida[-150:]})"
    for cmd in (["init"], ["remote", "add", "origin", REPOSITORIO], ["fetch", "origin", RAMO],
                ["reset", "--hard", f"origin/{RAMO}"], ["branch", "-M", RAMO], ["branch", f"--set-upstream-to=origin/{RAMO}", RAMO]):
        codigo, saida = passo([git, "-C", str(pasta), *cmd])
        if codigo != 0:
            return False, f"git {cmd[0]} falhou: {saida[-200:]} (cópia de segurança em {copia})"
    _codigo, versao = passo([git, "-C", str(pasta), "rev-parse", "--short", "HEAD"])
    python = pasta / ".venv" / "Scripts" / "python.exe"
    texto = f"convertido: {pasta} agora é cópia do GitHub na versão {versao} (cópia de segurança em {copia.name})"
    if python.exists():
        codigo, saida = passo([str(python), "-m", "pip", "install", "-q", "-r", str(pasta / "requirements.txt")], LIMITE_PIP_S)
        texto += "; bibliotecas instaladas" if codigo == 0 else f"; pip falhou: {saida[-120:]}"
    logger.info(f"🔄 Mail Analytics: {texto}")
    return True, texto


def converter(ao_terminar=None, em_segundo_plano=True, **kw):
    """Roda converter_para_git (pode levar minutos por causa do pip) -> frase imediata; o fim vai para ao_terminar."""
    if not _convertendo.acquire(blocking=False):
        return "não fiz: a conversão já está rodando neste PC"

    def rodar():
        try:
            ok, texto = converter_para_git(**kw)
        except Exception as e:
            ok, texto = False, f"{type(e).__name__}: {e}"
        finally:
            _convertendo.release()
        if ao_terminar:
            ao_terminar(f"{FIM} {'' if ok else 'falhou: '}{texto}"[:200])

    if em_segundo_plano:
        threading.Thread(target=rodar, daemon=True).start()
        return "comecei a converter o Mail Analytics deste PC para cópia do GitHub"
    rodar()
    return "pronto"


COMANDO_SIMULAR = "mail_simular"     # "mail_simular" (ontem) ou "mail_simular 2026-12-05"
LIMITE_SIMULACAO_S = 20 * 60
_simulando = threading.Lock()


def data_da_simulacao(comando, hoje=None):
    """'mail_simular' -> ontem; 'mail_simular AAAA-MM-DD' -> esse dia (passado, até MAX_ATRAS dias). ValueError se não vale."""
    hoje = hoje or datetime.date.today()
    partes = str(comando or "").split()
    if len(partes) == 1:
        return hoje - datetime.timedelta(days=1)
    if len(partes) != 2 or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", partes[1]):
        raise ValueError("use mail_simular ou mail_simular AAAA-MM-DD")
    try:
        dia = datetime.date.fromisoformat(partes[1])
    except ValueError:
        raise ValueError("data que não existe")
    if dia >= hoje or (hoje - dia).days > MAX_ATRAS:
        raise ValueError(f"só dias que já passaram, até {MAX_ATRAS} dias atrás")
    return dia


def _rodar_simulacao(pasta, dia):
    ambiente = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([str(pasta / ".venv" / "Scripts" / "python.exe"), str(pasta / "src" / "simular_coleta.py"),
                        f"--data={dia.isoformat()}"], cwd=str(pasta), capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=ambiente, timeout=LIMITE_SIMULACAO_S, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    linhas = [l.strip() for l in (r.stdout or "").splitlines() if l.strip()]
    final = next((l for l in reversed(linhas) if l.startswith("SIMULAÇÃO")), "")
    return final or f"a simulação não terminou (saída {r.returncode}): {((r.stderr or '').strip().splitlines() or [''])[-1][:120]}"


def simular(comando, ao_terminar=None, rodar=_rodar_simulacao, em_segundo_plano=True):
    """João, 06/12/2026: testar a coleta em todos os PCs sem gravar nada. Roda src/simular_coleta.py do Mail Analytics deste
    PC (só lê o Outlook e o cadastro) -> frase imediata; o resumo vai para ao_terminar."""
    try:
        dia = data_da_simulacao(comando)
    except ValueError as e:
        return f"não fiz: {e}"
    pasta = next((p for p in _pastas_possiveis() if (p / "src" / "simular_coleta.py").exists()
                  and (p / ".venv" / "Scripts" / "python.exe").exists()), None)
    if pasta is None:
        return "não fiz: o Mail Analytics deste PC não tem a simulação (rode mail_atualizar antes)"
    if not _simulando.acquire(blocking=False):
        return "não fiz: já há uma simulação rodando neste PC"

    def tocar():
        try:
            texto = rodar(pasta, dia)
        except Exception as e:
            texto = f"falhou: {type(e).__name__}: {str(e)[:120]}"
        finally:
            _simulando.release()
        logger.info(f"🧪 {texto}")
        if ao_terminar:
            ao_terminar(f"{FIM} {texto}"[:200])

    if em_segundo_plano:
        threading.Thread(target=tocar, daemon=True).start()
    else:
        tocar()
    return f"comecei a simular a coleta de {dia:%d/%m} (nada é gravado)"


def frase_da_atualizacao(r):
    """Resposta de atualizar_aqui -> frase curta para a coluna de resposta da Comandos_PC."""
    if r.get("erro"):
        return f"Mail Analytics não atualizou: {r['erro']}"[:200]
    if r.get("antes") == r.get("depois"):
        return f"Mail Analytics já estava na versão mais nova ({r.get('depois')})"
    return f"Mail Analytics atualizado: {r.get('antes')} → {r.get('depois')} (a escuta reinicia sozinha)"


def _executar(pasta, dia):
    ambiente = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    with open(pasta / "log_execucao.txt", "a", encoding="utf-8") as saida:
        r = subprocess.run([str(pasta / ".venv" / "Scripts" / "python.exe"), "robo.py", f"--data={dia.isoformat()}"], cwd=str(pasta),
                           stdout=saida, stderr=subprocess.STDOUT, env=ambiente, timeout=LIMITE_POR_DIA_S,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.returncode


def recuperar(comando, pasta=None, executar=_executar, ao_terminar=None, em_segundo_plano=True):
    """Começa a recuperar os dias do pedido -> frase para quem pediu (a execução segue sozinha, um dia por vez)."""
    # 06/12/2026: no PC da Clara o Mail Analytics está na Área de Trabalho, não em C:\MailAnalytics
    pasta = Path(pasta) if pasta else next((p for p in _pastas_possiveis()
                                            if (p / "robo.py").exists() and (p / ".venv" / "Scripts" / "python.exe").exists()), PASTA)
    try:
        dias = datas_do_pedido(comando)
    except ValueError as e:
        return f"não fiz: {e}"
    if not (pasta / "robo.py").exists() or not (pasta / ".venv" / "Scripts" / "python.exe").exists():
        return "não fiz: o Mail Analytics não está instalado neste PC (procurei em C:\\MailAnalytics e na Área de Trabalho)"
    if not _rodando.acquire(blocking=False):
        return "não fiz: já há uma recuperação rodando neste PC"

    def rodar():
        certos, errados = [], []
        try:
            for dia in dias:
                try:
                    (certos if executar(pasta, dia) == 0 else errados).append(dia)
                except Exception as e:
                    logger.warning(f"⚠️ Mail Analytics de {dia:%d/%m}: {e}")
                    errados.append(dia)
        finally:
            _rodando.release()
        texto = f"Mail Analytics: {len(certos)} de {len(dias)} dia(s) rodado(s)"
        if errados:
            texto += " · falhou: " + ", ".join(f"{d:%d/%m}" for d in errados)
        logger.info(texto)
        if ao_terminar:
            ao_terminar(texto)

    if em_segundo_plano:
        threading.Thread(target=rodar, daemon=True).start()
    else:
        rodar()
    return f"comecei a recuperar {len(dias)} dia(s), de {dias[0]:%d/%m} a {dias[-1]:%d/%m} (o Outlook precisa ficar aberto)"

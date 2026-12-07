"""Teste do hora a hora dos e-mails (usuário, 07/12/2026): conta os e-mails de HOJE (ou de AAAA-MM-DD) por hora neste PC e mostra na tela.

SÓ LEITURA: não grava estado, não publica aba na Central, não abre nem marca e-mail. Roda no PC de um agente (com Outlook).
Uso:  .venv\\Scripts\\python.exe ferramentas\\teste_emails_por_hora.py [AAAA-MM-DD]
"""
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))


def main():
    import pythoncom

    from central.backend_roteado import criar_backend
    from config import carregar_config
    from emails import espelho_emails, outlook_vivo
    from painel import contagem_horaria

    dia = datetime.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else datetime.date.today()
    cfg = carregar_config()
    pythoncom.CoInitialize()
    namespace = outlook_vivo.aplicativo().GetNamespace("MAPI")
    espelho = espelho_emails.Espelho(criar_backend(cfg, somente_leitura=True), cfg)
    caixas = espelho._caixas_do_outlook(namespace, espelho._caixas())
    meus = [str(getattr(c, "SmtpAddress", "") or "").lower() for c in namespace.Accounts]
    meus = [c for c in meus if c in caixas]
    print(f"Dia {dia:%d/%m/%Y} — {len(meus)} caixa(s) de hotel neste PC: {', '.join(meus) or 'nenhuma'}")
    horas = contagem_horaria.contar_horas(namespace, caixas, dia)
    print("Hora  Recebidos  Enviados")
    for h in range(24):
        r, e = horas["recebidos"][h], horas["enviados"][h]
        if r or e:
            print(f"{h:02d}h   {r:9d}  {e:8d}")
    print(f"Total {sum(horas['recebidos']):9d}  {sum(horas['enviados']):8d}")
    print("(só leitura: nada foi gravado nem publicado)")


if __name__ == "__main__":
    main()

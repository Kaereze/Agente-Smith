# De onde este projeto veio

Este projeto nasceu **dentro** do repositório do Painel Fiscal (`Kaereze/Agente-Smith`, privado), na branch `NFS-EaUTOMATIC`, em 07/11/2026. Em 09/11/2026 o João decidiu separá-lo ("o Painel já é grande e pesado"), e esta pasta foi montada com tudo que é de NFS-e.

## O que veio
- Pacote `nfse/` e seus testes (`testes/test_nfse_*.py`, `apoio_nfse.py`).
- Documentação (`nfse/LEIA-ME.md`), diários de 07/11 e 09/11, ADR-13 e ADR-05 (regra herdada do Painel: dado real nunca em teste nem em documento), pendências e "onde mexer" do trecho de NFS-e.
- Documentação oficial do governo baixada em 09/11/2026 e a pesquisa própria sobre as regras do prestador.
- As evidências dos testes deste PC (`saida_nfse_teste/`, fora do git).

## O que NÃO veio
- O Painel Fiscal, o robô de solicitações, as planilhas e o cofre do Painel: continuam no repositório original.
- O histórico do git: o repositório novo começa limpo. No repositório original só existe **um commit** do NFS-e: `f1e247f` (2026-11-07, "NFS-e: primeiro programa de teste na produção restrita"). Todo o trabalho de 09/11 (correções, IBS/CBS, testes novos) nunca tinha sido commitado lá.
- As notas `[[...]]` dentro dos diários e do ADR-05 apontam para notas do cofre do Painel (Hierarquia, Credenciais, LGPD, etc.) que não vieram. O que importa delas está resumido no `CLAUDE.md` e no `nfse/LEIA-ME.md`.
- O guia do Painel Administrativo Municipal (PDF de 14 MB, não interessa a quem emite nota) foi deixado de fora de `referencias/`.

## No repositório do Painel (nada foi apagado)
A branch `NFS-EaUTOMATIC` e a pasta `nfse/` continuam lá, com as alterações de 08/11 e 09/11 **não commitadas**. Decidir depois se remove ou se mantém só como histórico.

## Subir ao GitHub (depois de criar o repositório vazio, privado)
```
cd C:\Users\Usuário\Desktop\NFSe-Automatica
git init -b main
git config core.hooksPath .githooks
git add .
git status          # conferir: nenhum .pfx, nada em saida_nfse_teste/, nenhum nfse/dados_teste*.json
git commit -m "NFS-e Automática: projeto separado do Painel Fiscal"
git remote add origin https://github.com/<usuario>/<repositorio>.git
git push -u origin main
```

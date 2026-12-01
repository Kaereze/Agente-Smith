# SOLICITACOES NF - atalho "Painel Notas Fiscais" na Area de Trabalho para abrir o app
# 01/12/2026: com o Electron instalado neste PC (app_react\node_modules\electron), o atalho e o "liga escondido" da pasta
# Inicializar abrem a janela Electron (app_react\electron\main.cjs). Sem ele, continua a janela pywebview (src\app_janela.py).
$projeto = Split-Path -Parent $PSScriptRoot
$desktop = [Environment]::GetFolderPath("Desktop")
$inicializar = [Environment]::GetFolderPath("Startup")
Remove-Item (Join-Path $desktop "Solicitacoes NF.lnk") -ErrorAction SilentlyContinue   # nome da versao de teste
$electron = Join-Path $projeto "app_react\node_modules\electron\dist\electron.exe"
$comElectron = Test-Path $electron
$shell = New-Object -ComObject WScript.Shell

function Montar($caminho, $escondida) {
    $a = $shell.CreateShortcut($caminho)
    if ($comElectron) {
        $a.TargetPath = $electron
        $a.Arguments = '"' + (Join-Path $projeto "app_react") + '"' + $(if ($escondida) { " --escondida" } else { "" })
        $a.IconLocation = (Join-Path $projeto "app_react\electron\icone.ico") + ",0"
    } else {
        $a.TargetPath = Join-Path $projeto ".venv\Scripts\pythonw.exe"
        $a.Arguments = '"' + (Join-Path $projeto "src\app_janela.py") + '"' + $(if ($escondida) { " --escondida" } else { "" })
        $a.IconLocation = (Join-Path $projeto "app_ui\icone.ico") + ",0"
    }
    $a.WorkingDirectory = $projeto
    $a.Description = $(if ($escondida) { "Liga o Painel Notas Fiscais escondido ao entrar no Windows (clique no atalho da Area de Trabalho pra ver)" } else { "Painel Notas Fiscais" })
    $a.Save()
}

Montar (Join-Path $desktop "Painel Notas Fiscais.lnk") $false
if (Test-Path $inicializar) { Montar (Join-Path $inicializar "Painel Notas Fiscais (liga escondido).lnk") $true }
Write-Host ("Atalho criado na Area de Trabalho: Painel Notas Fiscais (" + $(if ($comElectron) { "janela Electron" } else { "janela pywebview" }) + ")")

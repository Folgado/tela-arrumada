# Creates the Tidy Screen shortcuts (desktop + start with Windows in the tray).
# Run it from the program folder:
#     powershell -ExecutionPolicy Bypass -File .\instalar.ps1
# Option: -SemInicializacao  (don't start with Windows)
param([switch]$SemInicializacao)
$ErrorActionPreference = 'Stop'
$pasta = Split-Path -Parent $MyInvocation.MyCommand.Path
$app = Join-Path $pasta 'tela_arrumada.pyw'

$py = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
if (-not $py) {
    $p = (Get-Command python.exe -ErrorAction SilentlyContinue).Source
    if ($p) { $py = Join-Path (Split-Path $p) 'pythonw.exe' }
}
if (-not $py -or -not (Test-Path $py)) { throw 'Python 3.10+ not found. Install it from https://www.python.org and tick "Add to PATH".' }
if (-not (Get-Command git.exe -ErrorAction SilentlyContinue)) {
    Write-Warning 'git not found: the program works, but the update button does not. Install it with: winget install Git.Git'
}

# create the icon if it doesn't exist yet
$ico = Join-Path $pasta 'tela\icone.ico'
if (-not (Test-Path $ico)) {
    $env:TA_PASTA = $pasta
    & (Join-Path (Split-Path $py) 'python.exe') -I -c "import os, sys; sys.path.insert(0, os.environ['TA_PASTA']); from tela import icone; icone.gerar()"
}

# shortcuts in either language are replaced (a second one would open the program twice)
$nomes = @('Tidy Screen.lnk', 'Tela Arrumada.lnk')
$locais = @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Startup'))
foreach ($l in $locais) { foreach ($n in $nomes) { Remove-Item (Join-Path $l $n) -ErrorAction SilentlyContinue } }

$atalhos = @(@{ Caminho = Join-Path $locais[0] $nomes[0]; Args = "`"$app`"" })
if (-not $SemInicializacao) {
    $atalhos += @{ Caminho = Join-Path $locais[1] $nomes[0]; Args = "`"$app`" --minimizado" }
}
$sh = New-Object -ComObject WScript.Shell
foreach ($a in $atalhos) {
    $l = $sh.CreateShortcut($a.Caminho)
    $l.TargetPath = $py
    $l.Arguments = $a.Args
    $l.WorkingDirectory = $pasta
    $l.IconLocation = "$ico,0"
    $l.Description = 'Puts your desktop icons back in place after gaming'
    $l.Save()
    Write-Host "Shortcut created: $($a.Caminho)"
}
Write-Host 'Done. Open it with the "Tidy Screen" shortcut on the desktop.'

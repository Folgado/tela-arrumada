"""Integrações simples com o Windows: instância única, nitidez (DPI) e atalhos (área de trabalho / iniciar com o Windows)."""
from __future__ import annotations

import ctypes
import os
import subprocess
import sys
from pathlib import Path

from . import RAIZ, argumentos, executavel, programa_do_sistema
from .idioma import NOME, NOMES_ATALHO, t
from .win import BOOL, DWORD, HANDLE, fn

CREATE_NO_WINDOW = 0x08000000
MUTEX = "Local\\TelaArrumada"
EVENTO_MOSTRAR = "Local\\TelaArrumada_Mostrar"
ERROR_ALREADY_EXISTS = 183
_evento = None
_mutex = None


def instancia_unica() -> bool:
    """True = pode abrir. False = já havia uma janela aberta (ela foi avisada para reaparecer)."""
    global _evento, _mutex
    _mutex = fn("kernel32", "CreateMutexW", HANDLE, ctypes.c_void_p, BOOL, ctypes.c_wchar_p)(None, False, MUTEX)
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS and "--ignorar-instancia" not in sys.argv:
        ev = fn("kernel32", "OpenEventW", HANDLE, DWORD, BOOL, ctypes.c_wchar_p)(0x0002, False, EVENTO_MOSTRAR)
        if ev:
            fn("kernel32", "SetEvent", BOOL, HANDLE)(ev)
            fn("kernel32", "CloseHandle", BOOL, HANDLE)(ev)
            return False
    _evento = fn("kernel32", "CreateEventW", HANDLE, ctypes.c_void_p, BOOL, BOOL, ctypes.c_wchar_p)(
        None, False, False, EVENTO_MOSTRAR)
    return True


def pediram_para_mostrar() -> bool:
    return bool(_evento) and fn("kernel32", "WaitForSingleObject", DWORD, HANDLE, DWORD)(_evento, 0) == 0


def nitidez_dpi() -> None:
    """Coordenadas reais em pixels (sem isso, as posições dos ícones viriam escaladas em telas com zoom)."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)   # igual à Central (ciente do DPI do sistema)
    except (OSError, AttributeError):
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except (OSError, AttributeError):
            pass


# ---------------------------------------------------------------- atalhos
def _pasta(especial: str) -> Path:
    r = subprocess.run([programa_do_sistema("powershell.exe"), "-NoProfile", "-Command",
                        f"[Environment]::GetFolderPath('{especial}')"],
                       capture_output=True, text=True, creationflags=CREATE_NO_WINDOW)
    return Path(r.stdout.strip())


def caminho_atalho(onde: str, nome: str | None = None) -> Path:
    return _pasta("Startup" if onde == "inicializacao" else "Desktop") / f"{nome or NOME}.lnk"


def existe_atalho(onde: str) -> bool:
    pasta = caminho_atalho(onde).parent
    return any((pasta / f"{n}.lnk").exists() for n in NOMES_ATALHO)


def criar_atalho(onde: str, icone: Path, nome: str | None = None) -> tuple[bool, str]:
    remover_atalho(onde)   # um atalho em outro idioma abriria o programa duas vezes
    destino = caminho_atalho(onde, nome)
    args = subprocess.list2cmdline(argumentos(*(["--minimizado"] if onde == "inicializacao" else [])))
    # os valores vão por variáveis de ambiente, nunca colados dentro do script
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:ALVO_LNK);"
          "$s.TargetPath=$env:ALVO_EXE;$s.Arguments=$env:ALVO_ARGS;$s.WorkingDirectory=$env:ALVO_DIR;"
          "$s.IconLocation=$env:ALVO_ICO;$s.Description=$env:ALVO_DESC;$s.Save()")
    amb = dict(os.environ, ALVO_LNK=str(destino), ALVO_EXE=executavel(), ALVO_ARGS=args, ALVO_DIR=str(RAIZ),
               ALVO_ICO=f"{icone},0", ALVO_DESC=t("Puts your desktop icons back in place after gaming",
                                                  "Devolve os ícones da área de trabalho ao lugar depois de jogar"))
    r = subprocess.run([programa_do_sistema("powershell.exe"), "-NoProfile", "-Command", ps],
                       capture_output=True, text=True, env=amb, creationflags=CREATE_NO_WINDOW)
    return destino.exists(), (r.stderr or "").strip()[-300:]


def remover_atalho(onde: str) -> None:
    pasta = caminho_atalho(onde).parent
    for n in NOMES_ATALHO:
        try:
            (pasta / f"{n}.lnk").unlink()
        except OSError:
            pass

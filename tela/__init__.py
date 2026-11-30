"""Tela Arrumada (Tidy Screen) — guarda a posição dos ícones da área de trabalho e devolve tudo no lugar
depois de jogar. Também avisa quando o monitor voltou para 60 Hz.

Código aberto (MIT). Só Python padrão + APIs do próprio Windows via ctypes."""
from __future__ import annotations

import os
import sys
from pathlib import Path

VERSAO = "1.0.0"

# Pasta do programa (raiz do repositório) e ponto de entrada usado pelos atalhos e reinícios
RAIZ = Path(__file__).resolve().parent.parent
ENTRADA = RAIZ / "tela_arrumada.pyw"

# Configurações e arranjos ficam só no PC de cada pessoa (nunca no repositório)
DADOS = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "TelaArrumada"

# CONGELADO: rodando como .exe empacotado (ex.: PyInstaller) — aí não dá para atualizar com git
CONGELADO = bool(getattr(sys, "frozen", False))


def programa_do_sistema(nome: str) -> str:
    """Caminho completo de uma ferramenta do Windows (nunca resolvido pelo PATH nem pela pasta atual)."""
    raiz = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
    if nome.lower() == "powershell.exe":
        return str(raiz / "WindowsPowerShell" / "v1.0" / "powershell.exe")
    return str(raiz / nome)


def executavel() -> str:
    """Programa a chamar para abrir de novo este app (atalhos e reinícios)."""
    if CONGELADO:
        return sys.executable
    exe = Path(sys.executable)
    return str(exe.with_name("pythonw.exe") if exe.with_name("pythonw.exe").exists() else exe)


def argumentos(*args: str) -> list[str]:
    """Argumentos para executavel(): no modo script inclui o arquivo de entrada."""
    return list(args) if CONGELADO else [str(ENTRADA), *args]

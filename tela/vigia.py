"""Vigia: percebe quando a resolução muda (um jogo em tela cheia) e decide quando pôr os ícones no lugar.

- Regras: máquina de estados pura (testável). Recebe a assinatura do layout de monitores a cada mudança e o
  relógio; devolve ações ("saiu" = deixou o layout normal; "restaurar" = voltou e ficou estável por ESPERA_S).
- Janela: janela oculta do Windows (thread própria) que recebe WM_DISPLAYCHANGE e a volta da suspensão e avisa
  o programa por uma fila. Nenhum hook global, nenhum contato com o jogo."""
from __future__ import annotations

import ctypes
import queue
import threading

from .win import WNDPROC, criar_janela_oculta, def_window_proc, fn, laco_de_mensagens, BOOL, HWND, UINT, WPARAM, LPARAM

ESPERA_S = 3.0   # tempo de estabilidade depois que a resolução volta ao normal


class Regras:
    def __init__(self, espera_s: float = ESPERA_S):
        self.espera_s = espera_s
        self.normal = None        # assinatura do layout "normal" (a do arranjo principal)
        self.fora = False         # o layout saiu do normal e ainda não voltou de forma estável
        self.prazo = None         # quando restaurar, se continuar normal até lá

    def definir_normal(self, assinatura) -> None:
        if assinatura != self.normal:
            self.normal = assinatura
            self.fora, self.prazo = False, None

    def evento(self, assinatura, agora: float, ligado: bool) -> list[str]:
        """Chamado a cada mudança de vídeo, com a assinatura do layout de agora."""
        if not ligado or self.normal is None:
            self.fora, self.prazo = False, None
            return []
        if assinatura != self.normal:
            self.prazo = None             # saiu de novo: cancela uma restauração pendente
            if not self.fora:
                self.fora = True
                return ["saiu"]
            return []
        if self.fora:
            self.prazo = agora + self.espera_s   # voltou: espera ficar estável (mudanças rápidas são agrupadas)
        return []

    def tic(self, assinatura, agora: float, ligado: bool) -> list[str]:
        """Chamado periodicamente."""
        if not ligado:
            self.fora, self.prazo = False, None
            return []
        if self.prazo is not None and agora >= self.prazo:
            self.prazo = None
            if assinatura == self.normal:
                self.fora = False
                return ["restaurar"]
        return []

    @property
    def no_normal(self) -> bool:
        return self.normal is not None and not self.fora and self.prazo is None


# ---------------------------------------------------------------- janela oculta do Windows
WM_DISPLAYCHANGE = 0x007E
WM_POWERBROADCAST = 0x0218
WM_CLOSE, WM_DESTROY = 0x0010, 0x0002
PBT_APMRESUMEAUTOMATIC = 0x0012


class Janela:
    """Põe "tela" (mudou o vídeo) e "acordou" (voltou da suspensão) em self.eventos."""

    def __init__(self, nome_classe: str = "TelaArrumadaVigia"):
        self.nome_classe = nome_classe
        self.eventos: queue.Queue[str] = queue.Queue()
        self._hwnd = None
        self._pronto = threading.Event()
        self._proc = WNDPROC(self._wndproc)   # manter referência, senão o callback é coletado

    def iniciar(self) -> bool:
        threading.Thread(target=self._loop, daemon=True, name="vigia").start()
        self._pronto.wait(5)
        return self._hwnd is not None

    def parar(self) -> None:
        if self._hwnd:
            fn("user32", "PostMessageW", BOOL, HWND, UINT, WPARAM, LPARAM)(self._hwnd, WM_CLOSE, 0, 0)

    def _loop(self):
        import os
        self._hwnd = criar_janela_oculta(f"{self.nome_classe}{os.getpid()}", self._proc)
        self._pronto.set()
        if self._hwnd:
            laco_de_mensagens()

    def _wndproc(self, hwnd, msg, wparam, lparam):
        if msg == WM_DISPLAYCHANGE:
            self.eventos.put("tela")
        elif msg == WM_POWERBROADCAST and wparam == PBT_APMRESUMEAUTOMATIC:
            self.eventos.put("acordou")
        elif msg == WM_CLOSE:
            fn("user32", "DestroyWindow", BOOL, HWND)(hwnd)
            return 0
        elif msg == WM_DESTROY:
            fn("user32", "PostQuitMessage", None, ctypes.c_int)(0)
            return 0
        return def_window_proc(hwnd, msg, wparam, lparam)

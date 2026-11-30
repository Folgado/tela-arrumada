"""🖥 Monitores: Hz atual x máximo na resolução atual, com botão "Usar N Hz" (com volta automática)."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..idioma import t
from ..tema import COR, cabecalho, cartao, dica, texto


class PaginaMonitores(tk.Frame):
    def __init__(self, pai, app):
        super().__init__(pai, bg=COR["fundo"])
        self.app = app
        cabecalho(self, t("🖥 Monitors", "🖥 Monitores"),
                  t("Hz (refresh rate) is how many times per second the screen redraws the picture. After games, driver "
                    "updates or restarts, a 144/165 Hz monitor can silently fall back to 60 Hz.",
                    "Hz (taxa de atualização) é quantas vezes por segundo a tela redesenha a imagem. Depois de jogos, "
                    "atualizações de driver ou reinícios, um monitor de 144/165 Hz pode voltar para 60 Hz sem avisar."))
        self.caixa = tk.Frame(self, bg=COR["fundo"])
        self.caixa.pack(fill="x")
        linha = tk.Frame(self, bg=COR["fundo"])
        linha.pack(fill="x", pady=(6, 0))
        ttk.Button(linha, text=t("⟳ Check again", "⟳ Conferir de novo"), command=self._recarregar).pack(side="left")

        c = cartao(self)
        self.var_hz = tk.BooleanVar(value=bool(app.cfg.get("avisar_hz", True)))
        ttk.Checkbutton(c, variable=self.var_hz, command=lambda: app.definir_avisar_hz(self.var_hz.get()),
                        text=t("Warn me (near the clock) when a monitor drops below its maximum",
                               "Avisar (perto do relógio) quando um monitor cair abaixo do máximo")).pack(anchor="w")
        dica(c, t("Checked when the program opens, when the PC wakes up and when the resolution changes. "
                  "Quiet while a game is using another resolution.",
                  "Confere ao abrir o programa, ao voltar da suspensão e quando a resolução muda. "
                  "Fica quieto enquanto um jogo usa outra resolução."), 820)
        dica(self, t("“Use N Hz” works like Windows' own test: the screen may blink, and if you don't confirm within 15 "
                     "seconds it goes back by itself. The maximum shown is for the current resolution.",
                     "“Usar N Hz” funciona como o teste do próprio Windows: a tela pode piscar e, se você não confirmar "
                     "em 15 segundos, ela volta sozinha. O máximo mostrado é o da resolução atual."))

    def _recarregar(self):
        self.app._ler_telas()
        self.app.atualizar_paginas()
        self.app.status_msg(t("Monitors checked.", "Monitores conferidos."))

    def atualizar_estado(self):
        for w in self.caixa.winfo_children():
            w.destroy()
        if not self.app.telas_cache:
            texto(self.caixa, t("Couldn't read the monitors.", "Não consegui ler os monitores."), cor=COR["cinza"]).pack(fill="x")
        for tela in self.app.telas_cache:
            abaixo = tela.abaixo
            c = cartao(self.caixa, fundo=COR["aviso"] if abaixo else None, faixa=COR["laranja"] if abaixo else COR["verde_vivo"])
            fundo = c.cget("bg")
            esq = tk.Frame(c, bg=fundo)
            esq.pack(side="left", fill="x", expand=True)
            texto(esq, ("⭐ " if tela.principal else "") + tela.nome, 12, True, fundo=fundo).pack(fill="x")
            texto(esq, t("{w}×{h} · now {hz} Hz · maximum at this resolution: {m} Hz",
                         "{w}×{h} · agora {hz} Hz · máximo nesta resolução: {m} Hz",
                         w=tela.largura, h=tela.altura, hz=tela.hz, m=tela.hz_max), 10, cor=COR["cinza"], fundo=fundo).pack(fill="x")
            if abaixo:
                texto(esq, t("⚠ Below the maximum: games and the mouse will look less smooth.",
                             "⚠ Abaixo do máximo: jogos e o mouse ficam menos suaves."), 10, True,
                      cor=COR["aviso_txt"], fundo=fundo).pack(fill="x")
                ttk.Button(c, text=t("Use {m} Hz", "Usar {m} Hz", m=tela.hz_max), style="Grande.TButton",
                           command=lambda x=tela: self.app.usar_hz(x)).pack(side="right")
            else:
                texto(c, "✅", 16, fundo=fundo).pack(side="right")
        self.var_hz.set(bool(self.app.cfg.get("avisar_hz", True)))

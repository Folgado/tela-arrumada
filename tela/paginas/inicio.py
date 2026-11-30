"""🏠 Início: último arranjo guardado, monitores e Hz, e o interruptor "depois do jogo"."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..idioma import NOME, t
from ..tema import COR, cabecalho, cartao, dica, texto


class PaginaInicio(tk.Frame):
    def __init__(self, pai, app):
        super().__init__(pai, bg=COR["fundo"])
        self.app = app
        cabecalho(self, t("🏠 Home", "🏠 Início"),
                  t("Save where your desktop icons are and put them back with one click — or by themselves after gaming.",
                    "Guarde onde estão os ícones da área de trabalho e devolva tudo com um clique — ou sozinho depois de jogar."))

        c = cartao(self, faixa=COR["teal"])
        texto(c, t("📌 Icons", "📌 Ícones"), 12, True).pack(fill="x")
        self.lbl_icones = texto(c, "", 10, cor=COR["cinza"], wraplength=820)
        self.lbl_icones.pack(fill="x", pady=(2, 8))
        linha = tk.Frame(c, bg=COR["branco"])
        linha.pack(fill="x")
        ttk.Button(linha, text=t("📌 Save icon positions now", "📌 Guardar posição dos ícones agora"), style="Grande.TButton",
                   command=lambda: app.guardar()).pack(side="left")
        ttk.Button(linha, text=t("↩ Put the icons back in place", "↩ Pôr os ícones no lugar"), style="Grande.TButton",
                   command=lambda: app.por_no_lugar()).pack(side="left", padx=8)
        self.bt_desfazer = ttk.Button(linha, text=t("⤺ Undo", "⤺ Desfazer"), command=app.desfazer)
        self.bt_desfazer.pack(side="left")

        c = cartao(self, faixa=COR["azul"])
        topo = tk.Frame(c, bg=COR["branco"])
        topo.pack(fill="x")
        texto(topo, t("🖥 Monitors", "🖥 Monitores"), 12, True).pack(side="left")
        ttk.Button(topo, text=t("See details", "Ver detalhes"), command=lambda: app.ir("monitores")).pack(side="right")
        self.caixa_telas = tk.Frame(c, bg=COR["branco"])
        self.caixa_telas.pack(fill="x", pady=(4, 0))

        c = cartao(self, faixa=COR["roxo"])
        texto(c, t("🎮 After gaming", "🎮 Depois do jogo"), 12, True).pack(fill="x")
        self.var_auto = tk.BooleanVar(value=bool(app.cfg.get("restaurar_sozinho")))
        ttk.Checkbutton(c, variable=self.var_auto, command=lambda: app.definir_auto(self.var_auto.get()),
                        text=t("Put the icons back in place by myself", "Pôr os ícones no lugar sozinho")).pack(anchor="w", pady=(4, 0))
        dica(c, t("When a full-screen game changes the resolution and it goes back to normal, {n} waits 3 seconds and "
                  "restores your favorite arrangement — with an Undo. The program must stay open (in the tray, near the clock).",
                  "Quando um jogo em tela cheia muda a resolução e ela volta ao normal, a {n} espera 3 segundos e "
                  "restaura seu arranjo favorito — com Desfazer. O programa precisa ficar aberto (na bandeja, perto do relógio).",
                  n=NOME), 820)

    def atualizar_estado(self):
        from ..app import quando
        app = self.app
        p = app.colecao.principal()
        if p:
            self.lbl_icones.configure(text=t("Favorite: “{n}” — {q} icon(s), {r}, saved {w}.",
                                             "Favorito: “{n}” — {q} ícone(s), {r}, guardado {w}.",
                                             n=p["nome"], q=len(p["itens"]), r=p["resolucao"], w=quando(p["criado"])))
        else:
            self.lbl_icones.configure(text=t("Nothing saved yet. Arrange your icons the way you like and click “Save”.",
                                             "Nada guardado ainda. Arrume os ícones do jeito que gosta e clique em “Guardar”."))
        self.bt_desfazer.state(["!disabled"] if app.pode_desfazer else ["disabled"])
        self.var_auto.set(bool(app.cfg.get("restaurar_sozinho")))

        for w in self.caixa_telas.winfo_children():
            w.destroy()
        if not app.telas_cache:
            texto(self.caixa_telas, t("Couldn't read the monitors.", "Não consegui ler os monitores."), cor=COR["cinza"]).pack(fill="x")
        for tela in app.telas_cache:
            linha = tk.Frame(self.caixa_telas, bg=COR["branco"])
            linha.pack(fill="x", pady=1)
            texto(linha, f"{tela.nome}  ·  {tela.largura}×{tela.altura}", 10).pack(side="left")
            if tela.abaixo:
                texto(linha, t("   {hz} Hz ⚠ can use {m} Hz", "   {hz} Hz ⚠ pode usar {m} Hz", hz=tela.hz, m=tela.hz_max), 10, True,
                      cor=COR["laranja"]).pack(side="left")
                ttk.Button(linha, text=t("Use", "Usar"), command=lambda x=tela: app.usar_hz(x)).pack(side="left", padx=8)
            else:
                texto(linha, f"   {tela.hz} Hz ✅", 10, True, cor=COR["verde"]).pack(side="left")

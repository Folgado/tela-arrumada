"""📌 Ícones: lista de arranjos — guardar, pôr no lugar, favoritar, renomear, apagar e desfazer."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..icones import LIMITE
from ..idioma import t
from ..tema import COR, ListaRolavel, cabecalho, cartao, dica, selo, texto


class PaginaIcones(tk.Frame):
    def __init__(self, pai, app):
        super().__init__(pai, bg=COR["fundo"])
        self.app = app
        cabecalho(self, t("📌 Icons", "📌 Ícones"),
                  t("Each saved arrangement remembers where every icon was, the resolution and your monitors. "
                    "Up to {n} are kept; the oldest leave first, except the ⭐ favorites.",
                    "Cada arranjo guardado lembra onde estava cada ícone, a resolução e os monitores. "
                    "Ficam até {n}; os mais antigos saem primeiro, menos os ⭐ favoritos.", n=LIMITE))
        linha = tk.Frame(self, bg=COR["fundo"])
        linha.pack(fill="x", pady=(0, 8))
        ttk.Button(linha, text=t("📌 Save icon positions now", "📌 Guardar posição dos ícones agora"), style="Grande.TButton",
                   command=lambda: app.guardar()).pack(side="left")
        self.bt_desfazer = ttk.Button(linha, text=t("⤺ Undo the last restore", "⤺ Desfazer a última restauração"),
                                      command=app.desfazer)
        self.bt_desfazer.pack(side="left", padx=8)
        self.lista = ListaRolavel(self)
        self.lista.pack(fill="both", expand=True)
        dica(self, t("“↩ Put in place” first saves the current positions as “Before restoring”, so you can always undo. "
                     "Icons that no longer exist are skipped; new icons stay where they are.",
                     "“↩ Pôr no lugar” antes guarda as posições atuais como “Antes da restauração”, então sempre dá para desfazer. "
                     "Ícones que não existem mais são ignorados; ícones novos ficam onde estão."))

    def atualizar_estado(self):
        from ..app import quando
        app = self.app
        self.bt_desfazer.state(["!disabled"] if app.pode_desfazer else ["disabled"])
        self.lista.limpar()
        principal = app.colecao.principal()
        if not app.colecao.lista:
            texto(self.lista.interno, t("Nothing saved yet.", "Nada guardado ainda."), 11, cor=COR["cinza"]).pack(fill="x", pady=12)
            return
        tipos = {"manual": None, "auto": (t("automatic", "automático"), COR["azul"]),
                 "antes": (t("before restoring", "antes da restauração"), COR["cinza"])}
        for a in app.colecao.lista:
            eh_principal = principal is not None and a["id"] == principal["id"]
            c = cartao(self.lista.interno, faixa=COR["teal"] if eh_principal else None)
            esq = tk.Frame(c, bg=COR["branco"])
            esq.pack(side="left", fill="x", expand=True)
            topo = tk.Frame(esq, bg=COR["branco"])
            topo.pack(fill="x")
            texto(topo, ("⭐ " if a.get("favorito") else "") + a["nome"], 11, True).pack(side="left", padx=(0, 8))
            if eh_principal:
                selo(topo, t("used to restore", "usado para restaurar"), COR["teal"])
            if tipos.get(a["tipo"]):
                selo(topo, *tipos[a["tipo"]])
            texto(esq, t("{q} · {n} icon(s) · {r} · {m} monitor(s)", "{q} · {n} ícone(s) · {r} · {m} monitor(es)",
                         q=quando(a["criado"]), n=len(a["itens"]), r=a["resolucao"] or "?", m=len(a["monitores"])),
                  9, cor=COR["cinza"]).pack(fill="x")
            dir_ = tk.Frame(c, bg=COR["branco"])
            dir_.pack(side="right")
            ttk.Button(dir_, text=t("↩ Put in place", "↩ Pôr no lugar"), command=lambda x=a: app.por_no_lugar(x)).pack(side="left")
            ttk.Button(dir_, text=t("☆ Unfavorite", "☆ Desfavoritar") if a.get("favorito") else t("⭐ Favorite", "⭐ Favoritar"),
                       command=lambda x=a: app.alternar_favorito(x)).pack(side="left", padx=4)
            ttk.Button(dir_, text=t("✏ Rename", "✏ Renomear"), command=lambda x=a: app.renomear(x)).pack(side="left")
            ttk.Button(dir_, text=t("🗑 Delete", "🗑 Apagar"), command=lambda x=a: app.apagar(x)).pack(side="left", padx=(4, 0))

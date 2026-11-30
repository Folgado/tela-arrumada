"""💡 Por que isso acontece? Explicação para leigos e atalhos para as telas certas do Windows."""
from __future__ import annotations

import os
import tkinter as tk
from tkinter import ttk

from ..idioma import t
from ..tema import COR, ListaRolavel, cabecalho, cartao, texto


def abrir_configuracao(uri: str) -> None:
    """Abre uma tela de Configurações do Windows (ms-settings:...) sem passar por shell."""
    os.startfile(uri)


class PaginaDicas(tk.Frame):
    def __init__(self, pai, app):
        super().__init__(pai, bg=COR["fundo"])
        self.app = app
        cabecalho(self, t("💡 Why does this happen?", "💡 Por que isso acontece?"),
                  t("Windows places icons on a grid that depends on the screen size. When the size changes, it reshuffles them.",
                    "O Windows põe os ícones numa grade que depende do tamanho da tela. Quando o tamanho muda, ele embaralha tudo."))
        lista = ListaRolavel(self)
        lista.pack(fill="both", expand=True)
        corpo = lista.interno

        dicas = [
            (t("🎮 Full-screen games at another resolution", "🎮 Jogos em tela cheia com outra resolução"),
             t("In “exclusive full screen”, a game can switch the whole screen to another resolution (e.g. CS in stretched "
               "4:3). The desktop shrinks, the icons don't fit and Windows moves them. When the game closes, they don't come back.",
               "Em “tela cheia exclusiva”, o jogo pode trocar a tela inteira para outra resolução (ex.: CS em 4:3 esticado). "
               "A área de trabalho encolhe, os ícones não cabem e o Windows os muda de lugar. Quando o jogo fecha, eles não voltam."),
             t("How to avoid it: in the game's video settings choose “borderless window” (or “windowed full screen”). "
               "It looks the same and doesn't change the desktop resolution.",
               "Como evitar: nas opções de vídeo do jogo, escolha “janela sem bordas” (ou “tela cheia em janela”). "
               "Fica igual na tela e não muda a resolução da área de trabalho."), []),
            (t("🧲 “Auto arrange” and “Align to grid”", "🧲 “Organizar automaticamente” e “Alinhar à grade”"),
             t("These are two options in the desktop's right-click menu › View. “Auto arrange” keeps pushing every icon "
               "to the left in a column — any custom layout is lost. “Align to grid” only snaps icons to invisible squares.",
               "São duas opções do menu do botão direito na área de trabalho › Exibir. “Organizar automaticamente” empurra "
               "todos os ícones para a esquerda em coluna — qualquer arrumação sua se perde. “Alinhar à grade” só encaixa "
               "os ícones em quadradinhos invisíveis."),
             t("How to avoid it: keep “Auto arrange” off.", "Como evitar: deixe “Organizar automaticamente” desligado."),
             [(t("Turn off “Auto arrange” now", "Desligar “Organizar automaticamente” agora"), app.desligar_organizar)]),
            (t("🔍 Different scale between monitors", "🔍 Escala diferente entre monitores"),
             t("If one monitor uses 100% scale and another 125% or 150% (Settings › Display › Scale), Windows recomputes "
               "positions every time a screen turns on/off or the PC wakes up.",
               "Se um monitor usa escala 100% e outro 125% ou 150% (Configurações › Tela › Escala), o Windows recalcula "
               "as posições toda vez que uma tela liga/desliga ou o PC acorda."),
             t("How to avoid it: when possible, use the same scale on every monitor.",
               "Como evitar: quando der, use a mesma escala em todos os monitores."),
             [(t("Open Display settings", "Abrir Configurações de Tela"), lambda: abrir_configuracao("ms-settings:display"))]),
            (t("📺 TV or second monitor turning on and off", "📺 TV ou segundo monitor ligando e desligando"),
             t("When a TV/monitor turns off (or the cable is unplugged), Windows moves its icons to the screen that is left.",
               "Quando uma TV/monitor desliga (ou o cabo sai), o Windows leva os ícones dela para a tela que sobrou."),
             t("How to avoid it: keep your icons on the main monitor.", "Como evitar: deixe seus ícones no monitor principal."), []),
            (t("⏱ Monitor back at 60 Hz", "⏱ Monitor de volta em 60 Hz"),
             t("Games that change the video mode, driver updates and some cables can reset the refresh rate. The picture "
               "works, but it's less smooth — and nobody warns you.",
               "Jogos que mudam o modo de vídeo, atualizações de driver e alguns cabos podem zerar a taxa de atualização. "
               "A imagem funciona, mas fica menos suave — e ninguém avisa."),
             t("How to fix it: page 🖥 Monitors (or Windows › Advanced display).",
               "Como resolver: página 🖥 Monitores (ou Windows › Vídeo avançado)."),
             [(t("Open Advanced display", "Abrir Vídeo avançado"), lambda: abrir_configuracao("ms-settings:display-advanced"))]),
        ]
        for titulo, porque, evitar, botoes in dicas:
            c = cartao(corpo)
            texto(c, titulo, 12, True).pack(fill="x")
            texto(c, porque, 10, wraplength=820).pack(fill="x", pady=(4, 2))
            texto(c, evitar, 10, True, cor=COR["verde"], wraplength=820).pack(fill="x", pady=(2, 0))
            if botoes:
                linha = tk.Frame(c, bg=COR["branco"])
                linha.pack(fill="x", pady=(6, 0))
                for rot, cmd in botoes:
                    ttk.Button(linha, text=rot, command=cmd).pack(side="left", padx=(0, 8))

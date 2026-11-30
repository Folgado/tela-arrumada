"""⚙ Configurações: idioma, inicialização, bandeja, automático, aviso de Hz, atualizações e dados."""
from __future__ import annotations

import os
import tkinter as tk
from tkinter import messagebox, ttk

from .. import DADOS, RAIZ, VERSAO
from .. import idioma as IDI
from .. import sistema as SIS
from ..idioma import NOME, t
from ..tema import COR, ListaRolavel, cabecalho, cartao, dica, texto


class PaginaConfig(tk.Frame):
    def __init__(self, pai, app):
        super().__init__(pai, bg=COR["fundo"])
        self.app = app
        from ..app import ATUALIZA_PELO_GIT
        cabecalho(self, t("⚙ Settings", "⚙ Configurações"), t("How the program behaves on your computer.",
                                                             "Como o programa se comporta no seu computador."))
        lista = ListaRolavel(self)
        lista.pack(fill="both", expand=True)
        corpo = lista.interno

        c = cartao(corpo)
        texto(c, t("Language", "Idioma"), 12, True).pack(fill="x")
        linha = tk.Frame(c, bg=COR["branco"])
        linha.pack(fill="x", pady=(6, 0))
        self.idiomas = IDI.disponiveis()
        self.var_idioma = tk.StringVar(value=self.idiomas.get(IDI.ATUAL, "English"))
        cb = ttk.Combobox(linha, values=list(self.idiomas.values()), textvariable=self.var_idioma, state="readonly", width=24)
        cb.pack(side="left")
        cb.bind("<<ComboboxSelected>>", lambda e: self._mudar_idioma())
        tk.Label(linha, text=t("  The program restarts to apply it.", "  O programa reinicia para aplicar."),
                 bg=COR["branco"], fg=COR["cinza"]).pack(side="left")

        c = cartao(corpo)
        texto(c, t("Startup and tray", "Inicialização e bandeja"), 12, True).pack(fill="x")
        self.var_inicio = tk.BooleanVar(value=SIS.existe_atalho("inicializacao"))
        ttk.Checkbutton(c, text=t("Start with Windows (opens straight to the tray, near the clock)",
                                  "Iniciar com o Windows (abre direto na bandeja, perto do relógio)"),
                        variable=self.var_inicio, command=self._mudar_inicio).pack(anchor="w", pady=(6, 0))
        self.var_bandeja = tk.BooleanVar(value=bool(app.cfg.get("fechar_para_bandeja", True)))
        ttk.Checkbutton(c, text=t("When closing the window, keep running in the tray (needed for the automatic restore)",
                                  "Ao fechar a janela, continuar rodando na bandeja (necessário para a restauração automática)"),
                        variable=self.var_bandeja, command=self._mudar_bandeja).pack(anchor="w", pady=(4, 0))
        ttk.Button(c, text=t("🖥 Create a desktop shortcut", "🖥 Criar atalho na área de trabalho"),
                   command=self._atalho_desktop).pack(anchor="w", pady=(8, 0))

        c = cartao(corpo)
        texto(c, t("Automatic", "Automático"), 12, True).pack(fill="x")
        self.var_auto = tk.BooleanVar(value=bool(app.cfg.get("restaurar_sozinho")))
        ttk.Checkbutton(c, text=t("Put the icons back in place by myself after gaming (always with Undo)",
                                  "Pôr os ícones no lugar sozinho depois do jogo (sempre com Desfazer)"),
                        variable=self.var_auto, command=lambda: app.definir_auto(self.var_auto.get())).pack(anchor="w", pady=(6, 0))
        self.var_hz = tk.BooleanVar(value=bool(app.cfg.get("avisar_hz", True)))
        ttk.Checkbutton(c, text=t("Warn when a monitor drops below its maximum Hz",
                                  "Avisar quando um monitor cair abaixo do Hz máximo"),
                        variable=self.var_hz, command=lambda: app.definir_avisar_hz(self.var_hz.get())).pack(anchor="w", pady=(4, 0))
        dica(c, t("With the automatic restore on, the program also saves a copy of your icons once a day and right before "
                  "a game changes the resolution (marked “automatic”).",
                  "Com a restauração automática ligada, o programa também guarda uma cópia dos ícones uma vez por dia e "
                  "logo antes de um jogo mudar a resolução (marcadas como “automático”)."), 820)

        c = cartao(corpo)
        texto(c, t("Updates", "Atualizações"), 12, True).pack(fill="x")
        if ATUALIZA_PELO_GIT:
            self.var_upd = tk.BooleanVar(value=bool(app.cfg.get("verificar_atualizacoes")))
            ttk.Checkbutton(c, text=t("Check for a new version on startup (only asks the program's own GitHub repository)",
                                      "Procurar versão nova ao abrir (consulta só o repositório do programa no GitHub)"),
                            variable=self.var_upd, command=self._mudar_upd).pack(anchor="w", pady=(6, 0))
            ttk.Button(c, text=t("⟳ Check now", "⟳ Procurar agora"),
                       command=lambda: app.verificar_atualizacao(silencioso=False)).pack(anchor="w", pady=(8, 0))
        else:
            dica(c, t("This copy didn't come from GitHub: download new versions from the project page.",
                      "Esta cópia não veio do GitHub: baixe a versão nova na página do projeto."), 820)

        c = cartao(corpo)
        texto(c, t("Your data", "Seus dados"), 12, True).pack(fill="x")
        dica(c, t("Everything stays on this computer only, in {p}: settings and saved arrangements (icon names and "
                  "positions), as readable JSON files. Nothing is sent to the internet.",
                  "Tudo fica só neste computador, em {p}: configurações e arranjos guardados (nomes e posições dos ícones), "
                  "em arquivos JSON legíveis. Nada é enviado para a internet.", p=DADOS), 820)
        linha = tk.Frame(c, bg=COR["branco"])
        linha.pack(fill="x")
        ttk.Button(linha, text=t("📂 Open the data folder", "📂 Abrir a pasta de dados"), command=self._abrir_dados).pack(side="left")
        ttk.Button(linha, text=t("📂 Open the program folder", "📂 Abrir a pasta do programa"),
                   command=lambda: os.startfile(RAIZ)).pack(side="left", padx=8)

        c = cartao(corpo)
        texto(c, t("About", "Sobre"), 12, True).pack(fill="x")
        texto(c, t("{n} {v} — free software (MIT license). Contributions are welcome on GitHub.",
                   "{n} {v} — software livre (licença MIT). Contribuições são bem-vindas no GitHub.", n=NOME, v=VERSAO),
              cor=COR["cinza"], wraplength=820).pack(fill="x", pady=(4, 0))
        ttk.Button(c, text=t("📄 View the license", "📄 Ver a licença"), command=self._licenca).pack(anchor="w", pady=(8, 0))

    def atualizar_estado(self):
        self.var_auto.set(bool(self.app.cfg.get("restaurar_sozinho")))
        self.var_hz.set(bool(self.app.cfg.get("avisar_hz", True)))

    def _mudar_idioma(self):
        codigo = next((k for k, v in self.idiomas.items() if v == self.var_idioma.get()), "en")
        if codigo == IDI.ATUAL:
            return
        self.app.cfg["idioma"] = codigo
        self.app.cfg.salvar()
        # os atalhos levam o nome do programa: recria no idioma novo
        nome_novo = IDI.NOMES_ATALHO[1] if codigo == "pt" else IDI.NOMES_ATALHO[0]
        for onde in ("inicializacao", "desktop"):
            if SIS.existe_atalho(onde):
                SIS.criar_atalho(onde, self.app.icone, nome=nome_novo)
        self.app.reiniciar()

    def _mudar_inicio(self):
        if self.var_inicio.get():
            ok, erro = SIS.criar_atalho("inicializacao", self.app.icone)
            self.app.status_msg(t("Will start with Windows (in the tray).", "Vai iniciar com o Windows (na bandeja).") if ok
                                else t("Couldn't create the shortcut: {e}", "Não consegui criar o atalho: {e}", e=erro))
        else:
            SIS.remover_atalho("inicializacao")
            self.app.status_msg(t("Won't start with Windows anymore.", "Não inicia mais com o Windows."))
        self.var_inicio.set(SIS.existe_atalho("inicializacao"))

    def _mudar_bandeja(self):
        self.app.cfg["fechar_para_bandeja"] = self.var_bandeja.get()
        self.app.cfg.salvar()

    def _mudar_upd(self):
        self.app.cfg["verificar_atualizacoes"] = self.var_upd.get()
        self.app.cfg.salvar()

    def _atalho_desktop(self):
        ok, erro = SIS.criar_atalho("desktop", self.app.icone)
        self.app.status_msg(t("Desktop shortcut created.", "Atalho criado na área de trabalho.") if ok
                            else t("Couldn't create the shortcut: {e}", "Não consegui criar o atalho: {e}", e=erro))

    def _abrir_dados(self):
        DADOS.mkdir(parents=True, exist_ok=True)
        os.startfile(DADOS)

    def _licenca(self):
        arq = RAIZ / "LICENSE"
        if arq.exists():
            os.startfile(arq)
        else:
            messagebox.showinfo(t("License", "Licença"), "MIT")

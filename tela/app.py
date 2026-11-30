"""Janela principal: navegação, bandeja, vigia da resolução, ícones, Hz e atualização."""
from __future__ import annotations

import sys
import threading
import time
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import messagebox, simpledialog, ttk

from . import CONGELADO, VERSAO
from . import atualizador as U
from . import bandeja as B
from . import icone as ICO
from . import icones as I
from . import sistema as SIS
from . import telas as T
from . import vigia as V
from .dados import PASTA_ARRANJOS, Config, registrar_erro
from .idioma import NOME, t
from .tema import COR, EMOJI, FONTE, JanelaAviso, aplicar_estilo

ATUALIZA_PELO_GIT = not CONGELADO   # um .exe empacotado não se atualiza com git
TESTE_HZ_S = 15                     # tempo para confirmar o novo Hz antes de voltar sozinho
INSTANTANEO_S = 60                  # de quanto em quanto tempo guarda (na memória) as posições enquanto está normal


def quando(iso: str) -> str:
    """'há 5 minutos', 'ontem 21:30', '28/11 09:12'."""
    try:
        d = datetime.fromisoformat(iso)
    except ValueError:
        return iso
    s = (datetime.now() - d).total_seconds()
    if s < 60:
        return t("just now", "agora há pouco")
    if s < 3600:
        return t("{n} min ago", "há {n} min", n=int(s // 60))
    if d.date() == datetime.now().date():
        return t("today {h}", "hoje {h}", h=f"{d:%H:%M}")
    if d.date() == (datetime.now() - timedelta(days=1)).date():
        return t("yesterday {h}", "ontem {h}", h=f"{d:%H:%M}")
    return f"{d:%d/%m %H:%M}"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.cfg = Config()
        self.title(NOME)
        self.geometry("1120x760")
        self.minsize(940, 620)
        aplicar_estilo(self)
        self.icone = ICO.garantir()
        try:
            self.iconbitmap(str(self.icone))
        except tk.TclError:
            pass

        self.colecao = I.Colecao(PASTA_ARRANJOS)
        self.adaptador = I.AdaptadorWindows()
        self.regras = V.Regras()
        self.layout: list[dict] = self._ler_layout()
        self.telas_cache: list[T.Tela] = []
        self._ler_telas()
        self._definir_normal()
        self._instantaneo = None          # (itens, monitores) guardados na memória enquanto a tela está normal
        self._hz_avisado = frozenset()
        self._balao = None                # o que acontece ao clicar no último aviso da bandeja
        self._janela_desfazer = None

        self.vigia = V.Janela()
        if not self.vigia.iniciar():
            registrar_erro("vigia: não consegui criar a janela oculta")
        self._montar_ui()
        self.bandeja = B.Bandeja(NOME, t("Open {n}", "Abrir {n}", n=NOME), str(self.icone), "TelaArrumadaBandeja")
        if not self.bandeja.iniciar():
            self.bandeja = None
        self._atualizar_bandeja()
        self._avisou_bandeja = False
        self.protocol("WM_DELETE_WINDOW", self._fechar)
        self.ir("inicio")
        self.after(400, self._loop_rapido)
        self.after(5000, self._loop_minuto)
        self.after(2500, lambda: self.checar_hz())
        if ATUALIZA_PELO_GIT and self.cfg.get("verificar_atualizacoes"):
            self.after(3000, lambda: self.verificar_atualizacao(silencioso=True))
        if not self.cfg.get("assistente_feito") and not self.colecao.lista:
            self.after(600, self._assistente)

    # ------------------------------------------------------------ layout da janela
    def _montar_ui(self):
        from .paginas import apoio, config, dicas, icones, inicio, monitores

        lateral = tk.Frame(self, bg=COR["lateral"], width=230)
        lateral.pack(side="left", fill="y")
        lateral.pack_propagate(False)
        topo = tk.Frame(lateral, bg=COR["lateral"], padx=16, pady=18)
        topo.pack(fill="x")
        tk.Label(topo, text="🗂", font=(EMOJI, 22), bg=COR["lateral"], fg="white").pack(side="left")
        tk.Label(topo, text=t("Tidy\nScreen", "Tela\nArrumada"), font=(FONTE, 12, "bold"), bg=COR["lateral"], fg="white",
                 justify="left").pack(side="left", padx=(8, 0))

        self.paginas: dict[str, tk.Frame] = {}
        self.botoes_nav: dict[str, tk.Label] = {}
        conteudo = tk.Frame(self, bg=COR["fundo"])
        conteudo.pack(side="left", fill="both", expand=True)
        self.faixa_upd = tk.Frame(conteudo, bg=COR["aviso"], padx=16, pady=6)
        self.lbl_upd = tk.Label(self.faixa_upd, bg=COR["aviso"], fg=COR["aviso_txt"], font=(FONTE, 10, "bold"))
        self.lbl_upd.pack(side="left")
        ttk.Button(self.faixa_upd, text=t("Update now", "Atualizar agora"), command=self.atualizar_programa).pack(side="left", padx=10)
        self.area = tk.Frame(conteudo, bg=COR["fundo"], padx=22, pady=16)
        self.area.pack(fill="both", expand=True)
        base = tk.Frame(conteudo, bg=COR["fundo"], padx=22, pady=4)
        base.pack(fill="x")
        self.status = tk.Label(base, text="", bg=COR["fundo"], fg=COR["cinza"], anchor="w")
        self.status.pack(side="left", fill="x", expand=True)

        itens = [("inicio", "🏠", t("Home", "Início"), inicio.PaginaInicio),
                 ("icones", "📌", t("Icons", "Ícones"), icones.PaginaIcones),
                 ("monitores", "🖥", t("Monitors", "Monitores"), monitores.PaginaMonitores),
                 ("dicas", "💡", t("Why does this happen?", "Por que isso acontece?"), dicas.PaginaDicas),
                 ("config", "⚙", t("Settings", "Configurações"), config.PaginaConfig),
                 ("apoio", "💜", t("Support the project", "Apoiar o projeto"), apoio.PaginaApoio)]
        for chave, ic, nome, classe in itens:
            lb = tk.Label(lateral, text=f"  {ic}   {nome}", font=(FONTE, 11), bg=COR["lateral"], fg=COR["lateral_txt"],
                          anchor="w", padx=12, pady=10, cursor="hand2")
            lb.pack(fill="x", padx=8, pady=1)
            lb.bind("<Button-1>", lambda e, c=chave: self.ir(c))
            lb.bind("<Enter>", lambda e, l=lb, c=chave: l.configure(bg=COR["lateral_ativo"]) if c != self.pagina_atual else None)
            lb.bind("<Leave>", lambda e, l=lb, c=chave: l.configure(bg=COR["lateral"]) if c != self.pagina_atual else None)
            self.botoes_nav[chave] = lb
            self.paginas[chave] = classe(self.area, self)
        self.pagina_atual = None

        rod = tk.Frame(lateral, bg=COR["lateral"], padx=16, pady=14)
        rod.pack(side="bottom", fill="x")
        versao = t("version {v}", "versão {v}", v=VERSAO) + (f" • {U.versao_local()}" if ATUALIZA_PELO_GIT else "")
        self.lbl_versao = tk.Label(rod, text=versao, font=(FONTE, 8), bg=COR["lateral"], fg=COR["lateral_txt"], anchor="w")
        self.lbl_versao.pack(fill="x")
        if ATUALIZA_PELO_GIT:
            b = tk.Label(rod, text=t("⟳  Update program", "⟳  Atualizar programa"), font=(FONTE, 10, "bold"),
                         bg=COR["lateral_ativo"], fg="white", padx=10, pady=6, cursor="hand2")
            b.pack(fill="x", pady=(6, 0))
            b.bind("<Button-1>", lambda e: self.verificar_atualizacao(silencioso=False))

    def ir(self, chave: str):
        if self.pagina_atual == chave:
            return
        if self.pagina_atual:
            self.paginas[self.pagina_atual].pack_forget()
            self.botoes_nav[self.pagina_atual].configure(bg=COR["lateral"], fg=COR["lateral_txt"], font=(FONTE, 11))
        self.pagina_atual = chave
        self.botoes_nav[chave].configure(bg=COR["realce"], fg="white", font=(FONTE, 11, "bold"))
        pag = self.paginas[chave]
        pag.pack(fill="both", expand=True)
        if hasattr(pag, "atualizar_estado"):
            pag.atualizar_estado()

    def status_msg(self, msg: str):
        self.status.configure(text=msg)

    def atualizar_paginas(self):
        for p in self.paginas.values():
            if hasattr(p, "atualizar_estado"):
                try:
                    p.atualizar_estado()
                except Exception as ex:   # uma página com problema não pode travar as outras
                    registrar_erro("atualizar página", ex)
        self._atualizar_bandeja()

    def _erro(self, contexto: str, ex: Exception, mostrar: bool):
        registrar_erro(contexto, ex)
        msg = t("The desktop didn't respond (Explorer may be restarting). Try again in a few seconds.",
                "A área de trabalho não respondeu (o Explorer pode estar reiniciando). Tente de novo em alguns segundos.")
        self.status_msg(msg)
        if mostrar:
            messagebox.showwarning(NOME, msg)

    # ------------------------------------------------------------ monitores
    def _ler_layout(self) -> list[dict]:
        try:
            return T.layout_atual()
        except OSError as ex:
            registrar_erro("layout", ex)
            return []

    def _ler_telas(self):
        try:
            self.telas_cache = T.listar()
        except OSError as ex:
            registrar_erro("listar telas", ex)
            self.telas_cache = []

    def _definir_normal(self):
        p = self.colecao.principal()
        self.regras.definir_normal(I.layout(p["monitores"]) if p and p.get("monitores") else None)

    def no_layout_normal(self) -> bool:
        return self.regras.normal is None or I.layout(self.layout) == self.regras.normal

    def checar_hz(self):
        """Avisa (uma vez por situação) quando um monitor está abaixo do Hz máximo. Fica quieto durante jogos."""
        if not self.cfg.get("avisar_hz", True) or self.regras.fora or not self.no_layout_normal():
            return
        abaixo = [x for x in self.telas_cache if x.abaixo]
        chave = frozenset((x.dispositivo, x.hz, x.hz_max) for x in abaixo)
        if chave and chave != self._hz_avisado and self.bandeja:
            x = abaixo[0]
            self._balao = "hz"
            self.bandeja.aviso(t("🖥 Monitor below its maximum", "🖥 Monitor abaixo do máximo"),
                               t("{m} is at {hz} Hz but can use {max} Hz. Click here to see it.",
                                 "{m} está em {hz} Hz, mas pode usar {max} Hz. Clique aqui para ver.",
                                 m=x.nome, hz=x.hz, max=x.hz_max))
        self._hz_avisado = chave

    def usar_hz(self, tela: T.Tela):
        alvo, antes = tela.hz_max, tela.hz
        if not messagebox.askyesno(NOME, t(
                "Switch {m} from {a} Hz to {b} Hz?\n\nThe screen may blink. If the picture doesn't come back right, "
                "just wait: it returns to {a} Hz by itself in {s} seconds.",
                "Mudar {m} de {a} Hz para {b} Hz?\n\nA tela pode piscar. Se a imagem não voltar direito, é só "
                "esperar: ela volta sozinha para {a} Hz em {s} segundos.", m=tela.nome, a=antes, b=alvo, s=TESTE_HZ_S)):
            return
        ok, cod = T.trocar_hz(tela.dispositivo, alvo, permanente=False)
        if not ok:
            messagebox.showwarning(NOME, t("Windows didn't accept {b} Hz on this monitor (code {c}). Nothing was changed.",
                                           "O Windows não aceitou {b} Hz neste monitor (código {c}). Nada foi mudado.",
                                           b=alvo, c=cod))
            return

        def manter():
            ok2, cod2 = T.trocar_hz(tela.dispositivo, alvo, permanente=True)
            self.status_msg(t("{m} now uses {b} Hz.", "{m} agora usa {b} Hz.", m=tela.nome, b=alvo) if ok2 else
                            t("Couldn't save {b} Hz (code {c}); it stays until the PC restarts.",
                              "Não consegui gravar {b} Hz (código {c}); vale até reiniciar o PC.", b=alvo, c=cod2))
            self.after(800, self._depois_hz)

        def voltar():
            T.trocar_hz(tela.dispositivo, antes, permanente=False)
            self.status_msg(t("{m} is back to {a} Hz.", "{m} voltou para {a} Hz.", m=tela.nome, a=antes))
            self.after(800, self._depois_hz)

        JanelaAviso(self, t("Does the picture look right?", "A imagem está boa?"),
                    t("{m} is now at {b} Hz. Keep it?", "{m} agora está em {b} Hz. Manter?", m=tela.nome, b=alvo),
                    datetime.now() + timedelta(seconds=TESTE_HZ_S),
                    [(t("✅ Keep", "✅ Manter"), manter), (t("↩ Go back", "↩ Voltar"), voltar)],
                    icone_janela=str(self.icone), ao_esgotar=voltar,
                    rotulo_fim=t("until it goes back to {a} Hz", "para voltar a {a} Hz", a=antes))

    def _depois_hz(self):
        self._ler_telas()
        self._hz_avisado = frozenset((x.dispositivo, x.hz, x.hz_max) for x in self.telas_cache if x.abaixo)
        self.atualizar_paginas()

    # ------------------------------------------------------------ ícones
    @property
    def pode_desfazer(self) -> bool:
        d = self.cfg.get("desfazer")
        return bool(d and self.colecao.obter(d.get("arranjo")))

    def guardar(self, nome: str | None = None, tipo: str = "manual", favorito: bool = False, itens=None,
                monitores=None, silencioso: bool = False) -> dict | None:
        agora = datetime.now()
        try:
            itens = itens if itens is not None else self.adaptador.ler()
            monitores = monitores if monitores is not None else T.layout_atual()
            try:
                opcoes = self.adaptador.opcoes()
            except OSError:
                opcoes = None
        except OSError as ex:
            self._erro("guardar", ex, mostrar=not silencioso)
            return None
        if not itens and not silencioso:
            messagebox.showinfo(NOME, t("There are no icons on the desktop to save.", "Não há ícones na área de trabalho para guardar."))
            return None
        nome = nome or t("Saved {d}", "Guardado em {d}", d=f"{agora:%d/%m %H:%M}")
        primeiro_favorito = tipo == "manual" and not any(a.get("favorito") for a in self.colecao.lista)
        a = I.criar(itens, monitores, nome, agora, tipo, favorito or primeiro_favorito, opcoes)
        self.colecao.adicionar(a)
        self._definir_normal()
        if not silencioso:
            self.status_msg(t("📌 Saved: {n} icon(s) on {r}.", "📌 Guardado: {n} ícone(s) em {r}.", n=len(itens), r=a["resolucao"]))
        self.atualizar_paginas()
        return a

    def por_no_lugar(self, arranjo: dict | None = None, automatico: bool = False) -> None:
        arranjo = arranjo or self.colecao.principal()
        if not arranjo:
            if not automatico:
                messagebox.showinfo(NOME, t("Nothing saved yet. Arrange your icons the way you like and click “Save”.",
                                            "Nada guardado ainda. Arrume os ícones do jeito que gosta e clique em “Guardar”."))
            return
        try:
            monitores = T.layout_atual()
            if not I.mesmo_layout(arranjo.get("monitores") or [], monitores):
                if automatico:
                    return
                if not messagebox.askyesno(NOME, t(
                        "Your monitors are different from when “{n}” was saved (number, position or resolution).\n\n"
                        "Icons may land in odd places. Restore anyway? (You can undo.)",
                        "Os monitores estão diferentes de quando “{n}” foi guardado (quantidade, posição ou resolução).\n\n"
                        "Os ícones podem ir para lugares estranhos. Restaurar mesmo assim? (Dá para desfazer.)",
                        n=arranjo["nome"])):
                    return
            atuais = self.adaptador.ler()
            try:
                opcoes = self.adaptador.opcoes()
            except OSError:
                opcoes = None
            novas_opcoes = None
            if opcoes and automatico and opcoes[0]:
                if self.bandeja:
                    self.bandeja.aviso(NOME, t("“Auto arrange icons” is on, so the icons weren't moved. Open the program to fix it.",
                                               "“Organizar ícones automaticamente” está ligado, então não mexi nos ícones. Abra o programa para resolver."))
                return
            if opcoes and not automatico:
                auto, grade = opcoes
                if auto or (grade and not self.cfg.get("nao_perguntar_grade")):
                    ligadas = [x for x, on in ((t("“Auto arrange icons”", "“Organizar ícones automaticamente”"), auto),
                                               (t("“Align icons to grid”", "“Alinhar ícones à grade”"), grade)) if on]
                    r = messagebox.askyesnocancel(NOME, t(
                        "{o} is on in Windows. With it, icons may move again by themselves (or shift a little).\n\n"
                        "Turn it off now? (Undo turns it back on.)\n\nYes = turn off and restore · No = restore without "
                        "changing it · Cancel = do nothing",
                        "{o} está ligado no Windows. Assim os ícones podem voltar a se mexer sozinhos (ou se deslocar um "
                        "pouco).\n\nDesligar agora? (O Desfazer religa.)\n\nSim = desligar e restaurar · Não = restaurar "
                        "sem mudar · Cancelar = não fazer nada", o=t(" and ", " e ").join(ligadas)))
                    if r is None:
                        return
                    if r:
                        novas_opcoes = (False, False)
                    elif grade and not auto:
                        self.cfg["nao_perguntar_grade"] = True
            plano = I.planejar(arranjo, atuais)
            if not plano.mover and not novas_opcoes:
                if not automatico:
                    self.status_msg(t("Everything was already in place ({n} icon(s)).", "Já estava tudo no lugar ({n} ícone(s)).",
                                      n=plano.no_lugar))
                    self._avisar_ausentes(plano)
                return
            agora = datetime.now()
            antes = I.criar(atuais, monitores, t("Before restoring ({d})", "Antes da restauração ({d})", d=f"{agora:%d/%m %H:%M:%S}"),
                            agora, "antes", opcoes=opcoes)
            self.colecao.adicionar(antes)
            if novas_opcoes:
                self.adaptador.definir_opcoes(*novas_opcoes)
            self.adaptador.mover(plano.mover)
        except OSError as ex:
            self._erro("pôr no lugar", ex, mostrar=not automatico)
            return
        self.cfg["desfazer"] = {"arranjo": antes["id"], "opcoes": list(opcoes) if novas_opcoes else None}
        self.cfg.salvar()
        msg = t("↩ {n} icon(s) in place", "↩ {n} ícone(s) no lugar", n=plano.no_lugar)
        if plano.ausentes:
            msg += t(", {m} not found", ", {m} não encontrado(s)", m=len(plano.ausentes))
        self.status_msg(msg + ".")
        if automatico and self.bandeja:
            self._balao = "desfazer"
            self.bandeja.aviso(t("Icons back in place", "Ícones postos no lugar"),
                               msg + ". " + t("Click here to undo.", "Clique aqui para desfazer."))
        elif not automatico:
            self._avisar_ausentes(plano)
        self.atualizar_paginas()

    def _avisar_ausentes(self, plano: I.Plano):
        if not plano.ausentes:
            return
        lista = "\n".join(f"• {n}" for n in plano.ausentes[:15]) + ("\n…" if len(plano.ausentes) > 15 else "")
        messagebox.showinfo(NOME, t("These icons no longer exist on the desktop and were skipped:\n\n{l}",
                                    "Estes ícones não existem mais na área de trabalho e foram ignorados:\n\n{l}", l=lista))

    def desfazer(self):
        d = self.cfg.get("desfazer") or {}
        a = self.colecao.obter(d.get("arranjo"))
        if not a:
            self.status_msg(t("There's nothing to undo.", "Não há nada para desfazer."))
            return
        try:
            plano = I.planejar(a, self.adaptador.ler())
            self.adaptador.mover(plano.mover)
            if d.get("opcoes"):
                self.adaptador.definir_opcoes(*[bool(x) for x in d["opcoes"]][:2])
        except OSError as ex:
            self._erro("desfazer", ex, mostrar=True)
            return
        self.cfg["desfazer"] = None
        self.cfg.salvar()
        self.status_msg(t("⤺ Undone: the icons are back where they were.", "⤺ Desfeito: os ícones voltaram para onde estavam."))
        self.atualizar_paginas()

    def alternar_favorito(self, a: dict):
        a["favorito"] = not a.get("favorito")
        self.colecao.atualizar(a)
        self._definir_normal()
        self.atualizar_paginas()

    def renomear(self, a: dict):
        novo = simpledialog.askstring(NOME, t("New name:", "Novo nome:"), initialvalue=a["nome"], parent=self)
        if novo and novo.strip():
            a["nome"] = novo.strip()[:80]
            self.colecao.atualizar(a)
            self.atualizar_paginas()

    def apagar(self, a: dict):
        if messagebox.askyesno(NOME, t("Delete “{n}”? This can't be undone.", "Apagar “{n}”? Não dá para desfazer.", n=a["nome"])):
            self.colecao.apagar(a["id"])
            self._definir_normal()
            self.atualizar_paginas()

    def definir_auto(self, ligado: bool):
        self.cfg["restaurar_sozinho"] = bool(ligado)
        self.cfg.salvar()
        self.regras.fora, self.regras.prazo = False, None
        if ligado and not self.colecao.principal():
            messagebox.showinfo(NOME, t("Turned on. Now save your icons once (📌 Save) so I know where they go.",
                                        "Ligado. Agora guarde seus ícones uma vez (📌 Guardar) para eu saber onde ficam."))
        self.status_msg(t("Icons will go back in place by themselves after gaming.", "Os ícones vão voltar ao lugar sozinhos depois de jogar.")
                        if ligado else t("Automatic restore turned off.", "Restauração automática desligada."))
        self.atualizar_paginas()

    def definir_avisar_hz(self, ligado: bool):
        self.cfg["avisar_hz"] = bool(ligado)
        self.cfg.salvar()
        self._hz_avisado = frozenset()
        if ligado:
            self.checar_hz()
        self.atualizar_paginas()

    def desligar_organizar(self):
        """Botão da página de dicas: desliga Organizar automaticamente / Alinhar à grade (com confirmação)."""
        try:
            opcoes = self.adaptador.opcoes()
        except OSError as ex:
            self._erro("opções", ex, mostrar=True)
            return
        if opcoes is None:
            messagebox.showinfo(NOME, t("Windows didn't report these options.", "O Windows não informou essas opções."))
            return
        auto, grade = opcoes
        if not auto:
            messagebox.showinfo(NOME, t("“Auto arrange icons” is already off. 👍", "“Organizar ícones automaticamente” já está desligado. 👍"))
            return
        if messagebox.askyesno(NOME, t("Turn off “Auto arrange icons”? You can turn it back on by right-clicking the "
                                       "desktop › View.",
                                       "Desligar “Organizar ícones automaticamente”? Dá para religar clicando com o botão "
                                       "direito na área de trabalho › Exibir.")):
            try:
                self.adaptador.definir_opcoes(False, grade)
                self.status_msg(t("“Auto arrange icons” turned off.", "“Organizar ícones automaticamente” desligado."))
            except OSError as ex:
                self._erro("desligar organizar", ex, mostrar=True)

    # ------------------------------------------------------------ automático (vigia)
    def _persistir_instantaneo(self):
        """A resolução saiu do normal: guarda as últimas posições boas (se mudaram desde o arranjo principal)."""
        if not self._instantaneo:
            return
        itens, monitores = self._instantaneo
        self._instantaneo = None
        p = self.colecao.principal()
        if p and I.comparar(p, itens).igual:
            return
        self.guardar(t("Automatic — before the game ({d})", "Automático — antes do jogo ({d})", d=f"{datetime.now():%d/%m %H:%M}"),
                     tipo="auto", itens=itens, monitores=monitores, silencioso=True)

    def _loop_rapido(self):
        try:
            mudou = acordou = False
            while not self.vigia.eventos.empty():
                e = self.vigia.eventos.get_nowait()
                mudou |= e == "tela"
                acordou |= e == "acordou"
            ligado = bool(self.cfg.get("restaurar_sozinho"))
            agora = time.monotonic()
            if mudou:
                self.layout = self._ler_layout()
                for acao in self.regras.evento(I.layout(self.layout), agora, ligado):
                    if acao == "saiu":
                        self._persistir_instantaneo()
                self._ler_telas()
                self.atualizar_paginas()
                self.after(3500, self.checar_hz)
            for acao in self.regras.tic(I.layout(self.layout), agora, ligado):
                if acao == "restaurar":
                    self.por_no_lugar(automatico=True)
            if acordou:
                self.after(5000, lambda: (self._ler_telas(), self.checar_hz(), self.atualizar_paginas()))
            self._loop_bandeja()
        except Exception as ex:   # o laço nunca pode morrer
            registrar_erro("laço rápido", ex)
        self.after(400, self._loop_rapido)

    def _loop_minuto(self):
        try:
            if self.cfg.get("restaurar_sozinho") and self.regras.no_normal and self.no_layout_normal() and self.colecao.principal():
                itens = self.adaptador.ler()
                self._instantaneo = (itens, list(self.layout))
                hoje = datetime.now().date().isoformat()
                if self.cfg.get("ultimo_auto_diario") != hoje and itens:
                    self.cfg["ultimo_auto_diario"] = hoje
                    self.cfg.salvar()
                    self.guardar(t("Automatic — daily ({d})", "Automático — diário ({d})", d=f"{datetime.now():%d/%m}"),
                                 tipo="auto", itens=itens, monitores=list(self.layout), silencioso=True)
        except OSError:
            pass   # Explorer ocupado/reiniciando: tenta no próximo minuto
        except Exception as ex:
            registrar_erro("laço do minuto", ex)
        self.after(INSTANTANEO_S * 1000, self._loop_minuto)

    # ------------------------------------------------------------ bandeja
    def _atualizar_bandeja(self):
        if not getattr(self, "bandeja", None):
            return
        self.bandeja.itens = [
            (t("📌 Save icon positions now", "📌 Guardar posição dos ícones agora"), "guardar", False),
            (t("↩ Put the icons back in place", "↩ Pôr os ícones no lugar"), "restaurar", False),
            (t("⤺ Undo the last restore", "⤺ Desfazer a última restauração"), "desfazer" if self.pode_desfazer else None, False),
            None,
            (t("Put icons back by themselves after gaming", "Pôr os ícones no lugar sozinho depois do jogo"), "auto",
             bool(self.cfg.get("restaurar_sozinho"))),
            (t("Warn when a monitor drops below its maximum Hz", "Avisar quando um monitor cair abaixo do máximo"), "hz",
             bool(self.cfg.get("avisar_hz", True))),
        ]
        p = self.colecao.principal()
        self.bandeja.atualizar_dica(f"{NOME}\n" + (t("Saved: {q}", "Guardado: {q}", q=quando(p["criado"])) if p
                                                   else t("Nothing saved yet", "Nada guardado ainda")))

    def _loop_bandeja(self):
        if self.bandeja:
            while not self.bandeja.acoes.empty():
                acao = self.bandeja.acoes.get_nowait()
                if acao == "abrir":
                    self.mostrar()
                elif acao == "sair":
                    self.sair()
                    return
                elif acao == "guardar":
                    self.guardar()
                elif acao == "restaurar":
                    self.por_no_lugar()
                elif acao == "desfazer":
                    self.desfazer()
                elif acao == "auto":
                    self.definir_auto(not self.cfg.get("restaurar_sozinho"))
                elif acao == "hz":
                    self.definir_avisar_hz(not self.cfg.get("avisar_hz", True))
                elif acao == "balao":
                    if self._balao == "desfazer" and self.pode_desfazer:
                        self._oferecer_desfazer()
                    elif self._balao == "hz":
                        self.mostrar()
                        self.ir("monitores")
        if SIS.pediram_para_mostrar():
            self.mostrar()

    def _oferecer_desfazer(self):
        if self._janela_desfazer and self._janela_desfazer.winfo_exists():
            self._janela_desfazer.destroy()
        self._janela_desfazer = JanelaAviso(
            self, t("↩ Icons back in place", "↩ Ícones postos no lugar"),
            t("Want them back where they were before?", "Quer que eles voltem para onde estavam antes?"),
            datetime.now() + timedelta(seconds=20),
            [(t("⤺ Undo", "⤺ Desfazer"), self.desfazer), (t("👍 Keep", "👍 Manter"), None)],
            icone_janela=str(self.icone), rotulo_fim=t("to decide", "para decidir"))

    def _fechar(self):
        if not (self.bandeja and self.cfg.get("fechar_para_bandeja", True)):
            self.sair()
            return
        self.withdraw()
        if not self._avisou_bandeja:
            self._avisou_bandeja = True
            self.bandeja.aviso(t("{n} is still running", "{n} continua aberto", n=NOME),
                               t("Click the icon to open it. Right-click: shortcuts or Exit.",
                                 "Clique no ícone para abrir. Botão direito: atalhos ou Sair."))
            self._balao = None

    def mostrar(self):
        self.deiconify()
        self.state("normal")
        self.lift()
        self.focus_force()
        self.attributes("-topmost", True)
        self.after(400, lambda: self.attributes("-topmost", False))

    def sair(self):
        if self.bandeja:
            self.bandeja.remover()
        self.vigia.parar()
        self.destroy()

    # ------------------------------------------------------------ assistente do primeiro uso
    def _assistente(self):
        top = tk.Toplevel(self)
        top.title(NOME)
        top.configure(bg=COR["branco"], padx=26, pady=22)
        top.resizable(False, False)
        top.transient(self)
        try:
            top.iconbitmap(str(self.icone))
        except tk.TclError:
            pass

        def terminar():
            self.cfg["assistente_feito"] = True
            self.cfg.salvar()
            top.destroy()

        top.protocol("WM_DELETE_WINDOW", terminar)
        corpo = tk.Frame(top, bg=COR["branco"])
        corpo.pack(fill="both", expand=True)

        def passo(titulo, texto_, botoes):
            for w in corpo.winfo_children():
                w.destroy()
            tk.Label(corpo, text=titulo, font=(FONTE, 15, "bold"), bg=COR["branco"], fg=COR["texto"]).pack(anchor="w")
            tk.Label(corpo, text=texto_, font=(FONTE, 11), bg=COR["branco"], fg=COR["texto"], wraplength=520,
                     justify="left").pack(anchor="w", pady=(8, 16))
            linha = tk.Frame(corpo, bg=COR["branco"])
            linha.pack(anchor="w")
            for rot, cmd, estilo in botoes:
                ttk.Button(linha, text=rot, command=cmd, style=estilo).pack(side="left", padx=(0, 8))

        def guardar():
            if self.guardar(nome=t("My arrangement", "Meu arranjo"), favorito=True):
                passo(t("2/2 · After gaming", "2/2 · Depois do jogo"),
                      t("Saved! Want me to put everything back in place by myself after you play? "
                        "(When a game changes the resolution and then goes back, I restore your icons and show an Undo.)",
                        "Guardado! Quer que eu ponha tudo no lugar sozinho depois de jogar? "
                        "(Quando um jogo muda a resolução e depois volta, eu restauro seus ícones e mostro um Desfazer.)"),
                      [(t("Yes", "Sim"), lambda: (self.definir_auto(True), terminar()), "Grande.TButton"),
                       (t("Not now", "Agora não"), terminar, "TButton")])

        passo(t("1/2 · Welcome to {n}", "1/2 · Boas-vindas à {n}", n=NOME),
              t("Arrange your desktop icons the way you like, then click “Save”. "
                "Whenever they get scrambled (games, updates, restarts), one click puts them back.",
                "Arrume os ícones da área de trabalho do jeito que você gosta e clique em “Guardar”. "
                "Sempre que eles se embaralharem (jogos, atualizações, reinícios), um clique devolve tudo ao lugar."),
              [(t("📌 Save icon positions now", "📌 Guardar posição dos ícones agora"), guardar, "Grande.TButton"),
               (t("Later", "Depois"), terminar, "TButton")])
        top.update_idletasks()
        top.geometry(f"+{self.winfo_rootx() + 160}+{self.winfo_rooty() + 120}")

    # ------------------------------------------------------------ atualização do programa
    def verificar_atualizacao(self, silencioso: bool):
        if not silencioso:
            self.status_msg(t("Checking the repository…", "Consultando o repositório…"))

        def tarefa():
            s = U.verificar()
            self.after(0, lambda: self._situacao(s, silencioso))
        threading.Thread(target=tarefa, daemon=True).start()

    def _situacao(self, s, silencioso: bool):
        self.lbl_versao.configure(text=t("version {v}", "versão {v}", v=VERSAO) + f" • {s.versao}")
        if s.atras > 0:
            self.lbl_upd.configure(text=t("New version available: {v} ({n} change(s)).", "Nova versão disponível: {v} ({n} mudança(s)).",
                                          v=s.remota, n=s.atras))
            self.faixa_upd.pack(fill="x", before=self.area)
        else:
            self.faixa_upd.pack_forget()
        if silencioso:
            return
        self.status_msg("")
        if s.erro or not s.disponivel:
            messagebox.showwarning(t("Update", "Atualizar"), s.erro or t("Updates are unavailable for this copy.",
                                                                        "Atualização indisponível nesta cópia."))
        elif s.atras == 0:
            messagebox.showinfo(t("Update", "Atualizar"), t("You already have the latest version ({v}).",
                                                            "Você já está na versão mais recente ({v}).", v=s.versao))
        else:
            self.atualizar_programa()

    def atualizar_programa(self):
        if not messagebox.askyesno(t("Update", "Atualizar"), t("Download the new version and restart the program?",
                                                               "Baixar a versão nova e reiniciar o programa?")):
            return
        self.status_msg(t("Downloading the update…", "Baixando atualização…"))

        def tarefa():
            ok, msg = U.atualizar()
            self.after(0, lambda: self._fim_atualizacao(ok, msg))
        threading.Thread(target=tarefa, daemon=True).start()

    def _fim_atualizacao(self, ok: bool, msg: str):
        self.status_msg(msg)
        if not ok:
            messagebox.showwarning(t("Update", "Atualizar"), msg)
            return
        messagebox.showinfo(t("Update", "Atualizar"), msg + t("\n\nThe program will restart now.", "\n\nO programa vai reiniciar agora."))
        self.reiniciar()

    def reiniciar(self):
        """Reinicia o programa (depois de atualizar ou trocar o idioma)."""
        if self.bandeja:
            self.bandeja.remover()
        self.vigia.parar()
        U.reiniciar([a for a in sys.argv[1:] if a not in ("--minimizado", "--ignorar-instancia")] + ["--ignorar-instancia"])


def main() -> int:
    SIS.nitidez_dpi()
    if not SIS.instancia_unica():
        return 0
    from .shell_com import iniciar_com
    try:
        iniciar_com()
    except OSError as ex:
        registrar_erro("COM", ex)
    app = App()
    if "--minimizado" in sys.argv:
        app.after(800, (lambda: app.withdraw()) if app.bandeja else app.iconify)
    app.mainloop()
    return 0

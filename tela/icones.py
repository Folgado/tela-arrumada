"""Arranjos de ícones: guardar, comparar e planejar a restauração.

A parte de cima é lógica pura (testável em qualquer sistema). No fim fica o adaptador do Windows, que fala com a
área de trabalho através de shell_com.

Um arranjo é um dicionário JSON:
    {"id", "nome", "criado" (ISO), "tipo" ("manual" | "auto" | "antes"), "favorito",
     "resolucao": "1920x1080", "monitores": [{"x","y","largura","altura","trabalho":[x,y,l,a],"dpi","principal"}],
     "opcoes": [auto, grade] | None, "itens": [{"id","nome","x","y"}]}"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .dados import ler_json, salvar_json

LIMITE = 10                          # arranjos guardados (favoritos não saem)
LIMITE_POR_TIPO = {"auto": 3, "antes": 3}   # automáticos e "antes da restauração" não empurram os seus para fora
TIPOS = ("manual", "auto", "antes")


# ---------------------------------------------------------------- criação e (de)serialização
def novo_id(agora: datetime) -> str:
    return agora.strftime("%Y%m%d-%H%M%S-") + f"{agora.microsecond // 1000:03d}"


def criar(itens: list[dict], monitores: list[dict], nome: str, agora: datetime, tipo: str = "manual",
          favorito: bool = False, opcoes: tuple[bool, bool] | None = None) -> dict:
    principal = next((m for m in monitores if m.get("principal")), monitores[0] if monitores else None)
    return {
        "id": novo_id(agora),
        "nome": nome,
        "criado": agora.isoformat(timespec="seconds"),
        "tipo": tipo if tipo in TIPOS else "manual",
        "favorito": bool(favorito),
        "resolucao": f"{principal['largura']}x{principal['altura']}" if principal else "",
        "monitores": [dict(m) for m in monitores],
        "opcoes": list(opcoes) if opcoes is not None else None,
        "itens": [{"id": str(i["id"]), "nome": str(i.get("nome") or i["id"]), "x": int(i["x"]), "y": int(i["y"])}
                  for i in itens],
    }


def validar(dados) -> dict | None:
    """Arranjo lido do disco -> arranjo normalizado, ou None se estiver estragado."""
    if not isinstance(dados, dict) or not isinstance(dados.get("itens"), list) or not dados.get("id"):
        return None
    try:
        itens = [{"id": str(i["id"]), "nome": str(i.get("nome") or i["id"]), "x": int(i["x"]), "y": int(i["y"])}
                 for i in dados["itens"]]
        criado = datetime.fromisoformat(str(dados.get("criado"))).isoformat(timespec="seconds")
    except (KeyError, TypeError, ValueError):
        return None
    return {
        "id": str(dados["id"]),
        "nome": str(dados.get("nome") or dados["id"]),
        "criado": criado,
        "tipo": dados.get("tipo") if dados.get("tipo") in TIPOS else "manual",
        "favorito": bool(dados.get("favorito")),
        "resolucao": str(dados.get("resolucao") or ""),
        "monitores": [m for m in dados.get("monitores") or [] if isinstance(m, dict)],
        "opcoes": dados.get("opcoes") if isinstance(dados.get("opcoes"), list) else None,
        "itens": itens,
    }


# ---------------------------------------------------------------- comparação
def layout(monitores: list[dict]) -> tuple:
    """Assinatura do layout de monitores: quantidade, posição e resolução de cada um (ordem não importa)."""
    return tuple(sorted((int(m["x"]), int(m["y"]), int(m["largura"]), int(m["altura"])) for m in monitores))


def mesmo_layout(a: list[dict], b: list[dict]) -> bool:
    return layout(a) == layout(b)


def posicoes(arranjo_ou_itens) -> dict[str, tuple[int, int]]:
    itens = arranjo_ou_itens["itens"] if isinstance(arranjo_ou_itens, dict) else arranjo_ou_itens
    return {i["id"]: (int(i["x"]), int(i["y"])) for i in itens}


@dataclass
class Diferenca:
    mudaram: list[str] = field(default_factory=list)   # existem nos dois, em lugares diferentes
    sumiram: list[str] = field(default_factory=list)   # estavam no arranjo, não existem mais
    novos: list[str] = field(default_factory=list)     # existem agora, não estavam no arranjo

    @property
    def igual(self) -> bool:
        return not (self.mudaram or self.sumiram or self.novos)


def comparar(guardado: dict, atuais: list[dict]) -> Diferenca:
    antes, agora = posicoes(guardado), posicoes(atuais)
    return Diferenca(
        mudaram=sorted(k for k in antes if k in agora and antes[k] != agora[k]),
        sumiram=sorted(k for k in antes if k not in agora),
        novos=sorted(k for k in agora if k not in antes),
    )


@dataclass
class Plano:
    mover: dict[str, tuple[int, int]]   # id -> posição de destino (só os que estão fora do lugar)
    no_lugar: int                        # ícones do arranjo que existem hoje (movidos ou que já estavam certos)
    ausentes: list[str]                  # nomes (para mostrar) dos ícones que não existem mais
    novos: int                           # ícones que não estavam no arranjo (ficam onde estão)


def planejar(guardado: dict, atuais: list[dict]) -> Plano:
    """Decide o que mover. Ícones que sumiram são ignorados; ícones novos ficam onde estão."""
    agora = posicoes(atuais)
    mover, ausentes, existentes = {}, [], 0
    for item in guardado["itens"]:
        destino = (int(item["x"]), int(item["y"]))
        if item["id"] not in agora:
            ausentes.append(item.get("nome") or item["id"])
            continue
        existentes += 1
        if agora[item["id"]] != destino:
            mover[item["id"]] = destino
    ids = {i["id"] for i in guardado["itens"]}
    return Plano(mover, existentes, ausentes, sum(1 for k in agora if k not in ids))


# ---------------------------------------------------------------- escolha e limite
def ordenar(arranjos: list[dict]) -> list[dict]:
    """Mais recentes primeiro."""
    return sorted(arranjos, key=lambda a: (a["criado"], a["id"]), reverse=True)


def principal(arranjos: list[dict]) -> dict | None:
    """O arranjo "normal": o favorito mais recente; sem favorito, o último guardado à mão."""
    lista = ordenar(arranjos)
    return (next((a for a in lista if a.get("favorito")), None)
            or next((a for a in lista if a["tipo"] == "manual"), None))


def excedentes(arranjos: list[dict], limite: int = LIMITE, por_tipo: dict | None = None) -> list[dict]:
    """Arranjos que devem sair: primeiro o excesso de automáticos/"antes", depois os mais antigos — nunca favoritos."""
    por_tipo = LIMITE_POR_TIPO if por_tipo is None else por_tipo
    lista = ordenar(arranjos)
    sair: list[dict] = []
    for tipo, maximo in por_tipo.items():
        do_tipo = [a for a in lista if a["tipo"] == tipo and not a.get("favorito")]
        sair += do_tipo[maximo:]
    ficam = [a for a in lista if a not in sair]
    if len(ficam) > limite:
        removiveis = [a for a in reversed(ficam) if not a.get("favorito")]   # mais antigos primeiro
        sair += removiveis[:len(ficam) - limite]
    return sair


# ---------------------------------------------------------------- coleção em disco
_SEGURO = re.compile(r"^[0-9A-Za-z_-]+$")


class Colecao:
    """Arranjos em <pasta>/<id>.json (um arquivo por arranjo, escrita atômica)."""

    def __init__(self, pasta: Path):
        self.pasta = pasta
        self.lista: list[dict] = []
        self.recarregar()

    def recarregar(self) -> None:
        res = []
        if self.pasta.exists():
            for arq in self.pasta.glob("*.json"):
                a = validar(ler_json(arq, None))
                if a and a["id"] == arq.stem:
                    res.append(a)
        self.lista = ordenar(res)

    def _arquivo(self, ident: str) -> Path:
        if not _SEGURO.match(ident):
            raise ValueError(f"id inválido: {ident!r}")
        return self.pasta / f"{ident}.json"

    def obter(self, ident: str | None) -> dict | None:
        return next((a for a in self.lista if a["id"] == ident), None)

    def principal(self) -> dict | None:
        return principal(self.lista)

    def adicionar(self, arranjo: dict) -> list[dict]:
        """Guarda e aplica o limite. Devolve os arranjos que saíram."""
        salvar_json(self._arquivo(arranjo["id"]), arranjo)
        self.lista = ordenar([a for a in self.lista if a["id"] != arranjo["id"]] + [arranjo])
        sairam = [a for a in excedentes(self.lista) if a["id"] != arranjo["id"]]
        for a in sairam:
            self.apagar(a["id"])
        return sairam

    def atualizar(self, arranjo: dict) -> None:
        salvar_json(self._arquivo(arranjo["id"]), arranjo)
        self.lista = ordenar([a for a in self.lista if a["id"] != arranjo["id"]] + [arranjo])

    def apagar(self, ident: str) -> None:
        try:
            self._arquivo(ident).unlink()
        except FileNotFoundError:
            pass
        self.lista = [a for a in self.lista if a["id"] != ident]


# ---------------------------------------------------------------- adaptador do Windows
class AdaptadorWindows:
    """Lê e move os ícones da área de trabalho de verdade (via shell_com). Cada chamada abre e fecha a conexão."""

    def ler(self) -> list[dict]:
        from . import shell_com as S
        with S.abrir() as area:
            return [{"id": i.id, "nome": i.nome, "x": i.x, "y": i.y} for i in area.itens()]

    def mover(self, destinos: dict[str, tuple[int, int]]) -> int:
        if not destinos:
            return 0
        from . import shell_com as S
        with S.abrir() as area:
            return area.posicionar(destinos)

    def opcoes(self) -> tuple[bool, bool] | None:
        from . import shell_com as S
        with S.abrir() as area:
            return area.opcoes()

    def definir_opcoes(self, auto: bool, grade: bool) -> None:
        from . import shell_com as S
        with S.abrir() as area:
            area.definir_opcoes(auto, grade)

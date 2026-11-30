"""Configurações e registros locais (só no PC de cada pessoa).

Nada aqui é enviado para lugar nenhum: são arquivos JSON legíveis em %LOCALAPPDATA%\\TelaArrumada."""
from __future__ import annotations

import json
import os
import traceback
from datetime import datetime
from pathlib import Path

from . import DADOS

CONFIG = DADOS / "config.json"
PASTA_ARRANJOS = DADOS / "arranjos"
LOG = DADOS / "erros.log"
LOG_MAX = 256 * 1024   # acima disso, o log atual vira erros.log.1 (rotação simples)

PADRAO = {
    "idioma": "en",
    "fechar_para_bandeja": True,       # o X esconde a janela; o programa segue na bandeja
    "restaurar_sozinho": False,        # pôr os ícones no lugar sozinho depois do jogo (desligado por padrão)
    "avisar_hz": True,                 # avisar quando um monitor ficar abaixo do Hz máximo
    "verificar_atualizacoes": False,   # só consulta o GitHub se a pessoa ligar
    "assistente_feito": False,
    "nao_perguntar_grade": False,      # não perguntar de novo sobre "Alinhar ícones à grade"
    "desfazer": None,                  # {"arranjo": id, "flags": [auto, grade] | None}
    "ultimo_auto_diario": "",          # data (AAAA-MM-DD) do último arranjo automático do dia
}


def ler_json(arquivo: Path, padrao):
    try:
        return json.loads(arquivo.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return padrao


def salvar_json(arquivo: Path, dados) -> None:
    """Grava de forma atômica (arquivo temporário + os.replace), para nunca deixar JSON pela metade."""
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    tmp = arquivo.with_name(arquivo.name + ".tmp")
    tmp.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, arquivo)


class Config(dict):
    def __init__(self, arquivo: Path = CONFIG):
        super().__init__(PADRAO)
        self.arquivo = arquivo
        lido = ler_json(arquivo, {})
        if isinstance(lido, dict):
            self.update(lido)

    def salvar(self) -> None:
        salvar_json(self.arquivo, dict(self))


def registrar_erro(contexto: str, ex: BaseException | None = None, arquivo: Path = LOG) -> None:
    """Acrescenta uma linha ao erros.log (com rotação simples). Nunca levanta exceção."""
    try:
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        if arquivo.exists() and arquivo.stat().st_size > LOG_MAX:
            os.replace(arquivo, arquivo.with_name(arquivo.name + ".1"))
        detalhe = "".join(traceback.format_exception(type(ex), ex, ex.__traceback__)) if ex else ""
        with open(arquivo, "a", encoding="utf-8") as f:
            f.write(f"--- {datetime.now():%Y-%m-%d %H:%M:%S} {contexto}\n{detalhe}")
    except OSError:
        pass

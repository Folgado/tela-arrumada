"""Lógica pura dos arranjos (roda em qualquer sistema)."""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tela import icones as I  # noqa: E402

MON = [{"x": 0, "y": 0, "largura": 1920, "altura": 1080, "trabalho": [0, 0, 1920, 1040], "dpi": 96, "principal": True}]
MON2 = MON + [{"x": 1920, "y": 0, "largura": 1280, "altura": 1024, "trabalho": [1920, 0, 1280, 984], "dpi": 96,
               "principal": False}]
T0 = datetime(2026, 11, 30, 20, 0, 0)


def itens(**pos):
    return [{"id": k, "nome": k.replace("_", " "), "x": x, "y": y} for k, (x, y) in pos.items()]


def arranjo(minutos=0, tipo="manual", favorito=False, **pos):
    return I.criar(itens(**pos) or itens(a=(0, 0)), MON, f"a{minutos}", T0 + timedelta(minutes=minutos), tipo, favorito)


class Serializacao(unittest.TestCase):
    def test_ida_e_volta(self):
        a = I.criar(itens(Steam=(10, 20), Lixeira=(10, 120)), MON, "Meu", T0, favorito=True, opcoes=(False, True))
        b = I.validar(json.loads(json.dumps(a)))
        self.assertEqual(a, b)
        self.assertEqual(b["resolucao"], "1920x1080")
        self.assertEqual(b["opcoes"], [False, True])

    def test_estragado_vira_none(self):
        for ruim in (None, [], {"id": "x"}, {"id": "x", "itens": [{"id": "a"}], "criado": "2026-01-01T00:00:00"},
                     {"id": "x", "itens": [], "criado": "ontem"}):
            self.assertIsNone(I.validar(ruim), ruim)

    def test_tipo_desconhecido_vira_manual(self):
        a = arranjo()
        a["tipo"] = "???"
        self.assertEqual(I.validar(a)["tipo"], "manual")


class Comparacao(unittest.TestCase):
    def test_diferenca(self):
        g = arranjo(a=(0, 0), b=(0, 100), c=(0, 200))
        d = I.comparar(g, itens(a=(0, 0), b=(50, 100), novo=(9, 9)))
        self.assertEqual(d.mudaram, ["b"])
        self.assertEqual(d.sumiram, ["c"])
        self.assertEqual(d.novos, ["novo"])
        self.assertFalse(d.igual)
        self.assertTrue(I.comparar(g, itens(a=(0, 0), b=(0, 100), c=(0, 200))).igual)

    def test_planejar_ignora_ausentes_e_mantem_novos(self):
        g = arranjo(a=(0, 0), b=(0, 100), meu_jogo=(0, 200))
        p = I.planejar(g, itens(a=(0, 0), b=(300, 300), novo=(5, 5)))
        self.assertEqual(p.mover, {"b": (0, 100)})          # "a" já está certo; "novo" não é tocado
        self.assertEqual(p.no_lugar, 2)
        self.assertEqual(p.ausentes, ["meu jogo"])           # mostra o nome amigável
        self.assertEqual(p.novos, 1)

    def test_mapeia_pelo_nome_estavel(self):
        g = I.criar([{"id": "::{645FF040}", "nome": "Lixeira", "x": 1, "y": 2}], MON, "x", T0)
        p = I.planejar(g, [{"id": "::{645FF040}", "nome": "Recycle Bin", "x": 50, "y": 60}])
        self.assertEqual(p.mover, {"::{645FF040}": (1, 2)})

    def test_mesmo_layout(self):
        self.assertTrue(I.mesmo_layout(MON2, list(reversed(MON2))))   # ordem não importa
        self.assertFalse(I.mesmo_layout(MON, MON2))
        outro = [dict(MON[0], largura=1280, altura=960)]
        self.assertFalse(I.mesmo_layout(MON, outro))
        self.assertTrue(I.mesmo_layout(MON, [dict(MON[0], dpi=144)]))   # só posição/resolução contam


class Limite(unittest.TestCase):
    def test_limite_de_10_com_favoritos(self):
        lista = [arranjo(i) for i in range(12)]
        lista[0]["favorito"] = True                      # o mais antigo, mas favorito
        sair = {a["nome"] for a in I.excedentes(lista)}
        self.assertEqual(sair, {"a1", "a2"})             # saem os mais antigos não favoritos
        self.assertNotIn("a0", sair)

    def test_favoritos_nunca_saem(self):
        lista = [arranjo(i, favorito=True) for i in range(15)]
        self.assertEqual(I.excedentes(lista), [])

    def test_automaticos_nao_empurram_os_manuais(self):
        lista = [arranjo(i) for i in range(7)] + [arranjo(100 + i, tipo="auto") for i in range(5)]   # 7 + 3 = limite
        sair = I.excedentes(lista)
        self.assertTrue(all(a["tipo"] == "auto" for a in sair))
        self.assertEqual({a["nome"] for a in sair}, {"a100", "a101"})   # ficam os 3 automáticos mais novos

    def test_principal(self):
        a, b, c = arranjo(0, favorito=True), arranjo(5), arranjo(9, tipo="antes")
        self.assertIs(I.principal([a, b, c]), a)          # favorito ganha de mais recente
        self.assertIs(I.principal([b, c]), b)             # sem favorito: último manual
        self.assertIsNone(I.principal([c]))               # "antes" nunca é o principal


class ColecaoEmDisco(unittest.TestCase):
    def test_guardar_ler_e_limitar(self):
        with tempfile.TemporaryDirectory() as d:
            col = I.Colecao(Path(d) / "arranjos")
            for i in range(11):
                col.adicionar(arranjo(i, favorito=(i == 0)))
            self.assertEqual(len(col.lista), 10)
            col2 = I.Colecao(Path(d) / "arranjos")      # relê do disco
            self.assertEqual([a["id"] for a in col.lista], [a["id"] for a in col2.lista])
            self.assertEqual(col2.principal()["nome"], "a0")
            self.assertEqual(len(os.listdir(Path(d) / "arranjos")), 10)   # sem .tmp sobrando

    def test_id_invalido_nao_vira_caminho(self):
        with tempfile.TemporaryDirectory() as d:
            col = I.Colecao(Path(d))
            with self.assertRaises(ValueError):
                col.apagar("..\\..\\config")

    def test_ignora_arquivo_estragado(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "ruim.json").write_text("{", encoding="utf-8")
            self.assertEqual(I.Colecao(Path(d)).lista, [])


if __name__ == "__main__":
    unittest.main()

"""Regras do vigia (máquina de estados) e cálculo do Hz máximo — lógica pura."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tela import telas as T  # noqa: E402
from tela.vigia import Regras  # noqa: E402

NORMAL, JOGO, OUTRO = ("1920x1080",), ("1280x960",), ("1024x768",)


def rodar(r: Regras, eventos, ate: float, ligado=True, passo=0.25):
    """eventos: [(tempo, assinatura)]. Devolve [(tempo, ação)] de evento() e tic()."""
    acoes, atual, i, agora = [], NORMAL, 0, 0.0
    eventos = sorted(eventos)
    while agora <= ate:
        while i < len(eventos) and eventos[i][0] <= agora:
            atual = eventos[i][1]
            acoes += [(agora, a) for a in r.evento(atual, agora, ligado)]
            i += 1
        acoes += [(agora, a) for a in r.tic(atual, agora, ligado)]
        agora += passo
    return acoes


class RegrasDoVigia(unittest.TestCase):
    def novo(self):
        r = Regras(espera_s=3.0)
        r.definir_normal(NORMAL)
        return r

    def test_normal_outra_normal_restaura_uma_vez(self):
        acoes = rodar(self.novo(), [(1, JOGO), (60, NORMAL)], 120)
        self.assertEqual([a for _, a in acoes], ["saiu", "restaurar"])
        quando = dict((a, t) for t, a in acoes)
        self.assertGreaterEqual(quando["restaurar"], 63)   # espera 3 s de estabilidade

    def test_mudancas_rapidas_sao_agrupadas(self):
        # o jogo fecha e a resolução pisca (normal, jogo, normal, outro, normal) em menos de 3 s
        eventos = [(1, JOGO), (60, NORMAL), (60.5, JOGO), (61, NORMAL), (61.5, OUTRO), (62, NORMAL)]
        acoes = rodar(self.novo(), eventos, 120)
        self.assertEqual([a for _, a in acoes], ["saiu", "restaurar"])
        self.assertGreaterEqual(dict((a, t) for t, a in acoes)["restaurar"], 65)

    def test_desligado_nao_faz_nada(self):
        self.assertEqual(rodar(self.novo(), [(1, JOGO), (60, NORMAL)], 120, ligado=False), [])

    def test_sem_normal_nao_faz_nada(self):
        self.assertEqual(rodar(Regras(), [(1, JOGO), (60, NORMAL)], 120), [])

    def test_nao_volta_ao_normal_nao_restaura(self):
        acoes = rodar(self.novo(), [(1, JOGO), (30, OUTRO)], 120)
        self.assertEqual([a for _, a in acoes], ["saiu"])

    def test_eventos_sem_mudanca_nao_restauram(self):
        # WM_DISPLAYCHANGE com a mesma resolução (ex.: mudou só a cor) não dispara nada
        self.assertEqual(rodar(self.novo(), [(1, NORMAL), (5, NORMAL)], 30), [])

    def test_dois_jogos_seguidos_restauram_duas_vezes(self):
        acoes = rodar(self.novo(), [(1, JOGO), (20, NORMAL), (40, JOGO), (60, NORMAL)], 120)
        self.assertEqual([a for _, a in acoes], ["saiu", "restaurar", "saiu", "restaurar"])


class HzMaximo(unittest.TestCase):
    MODOS = [T.Modo(1920, 1080, 32, 60), T.Modo(1920, 1080, 32, 144), T.Modo(1920, 1080, 32, 165),
             T.Modo(2560, 1440, 32, 240),            # outra resolução: não conta
             T.Modo(1920, 1080, 16, 200),            # outra profundidade de cor: não conta
             T.Modo(1920, 1080, 32, 240, entrelacado=True),
             T.Modo(1920, 1080, 32, 1)]              # "padrão do hardware"

    def test_maximo_na_resolucao_atual(self):
        self.assertEqual(T.hz_maximo(self.MODOS, T.Modo(1920, 1080, 32, 60)), 165)

    def test_sem_outros_modos_usa_o_atual(self):
        self.assertEqual(T.hz_maximo([], T.Modo(1280, 720, 32, 75)), 75)

    def test_abaixo_do_maximo(self):
        self.assertTrue(T.abaixo_do_maximo(60, 144))
        self.assertFalse(T.abaixo_do_maximo(144, 144))
        self.assertFalse(T.abaixo_do_maximo(59, 60))     # 59,94 Hz arredondado: é o mesmo modo
        self.assertFalse(T.abaixo_do_maximo(1, 144))     # "padrão do hardware": não dá para comparar


if __name__ == "__main__":
    unittest.main()

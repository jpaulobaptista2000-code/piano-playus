"""Simulação sem ADB, sem relógio real e sem toques no ecrã."""
import unittest
import cv2 as cv
import numpy as np
from ontime import opcoes, pronto, ronda


def imagem(fase=0):
    f = np.full((900, 500, 4), (13, 7, 7, 255), np.uint8)
    cv.circle(f, (250, 466), 166, (22, 22, 22, 255), 27)
    cv.putText(f, 'TOCA AQUI', (108, 500), cv.FONT_HERSHEY_SIMPLEX,
               1.5, (245, 245, 245, 255), 5)
    if fase:
        cv.ellipse(f, (250, 466), (166, 166), -90, 0, fase, (194, 245, 45, 255), 27)
    else:
        cv.circle(f, (250, 708), 29, (75, 75, 75, 255), -1)
    return f


class TestOnTime(unittest.TestCase):
    def setUp(self):
        self.ns = 0
        self.toques = []
        self.pronto = imagem()
        self.meio = imagem(103)
        self.final = imagem(345)

    def relogio(self):
        self.ns += 10_000
        return self.ns

    def dormir(self, segundos):
        self.ns += round(segundos*1e9)

    def capturar(self):
        if not self.toques:
            return self.pronto
        return self.meio if self.ns-self.toques[0][0] < 4e9 else self.final

    def tocar(self, x, y):
        self.toques.append((self.ns, x, y))
        self.dormir(.049)
        return 49.

    def executar(self, ativo=True, ajuste=0, cancelar=lambda _: False):
        return ronda(self.capturar, cancelar, self.tocar if ativo else None,
                     lambda: None, ajuste, relogio=self.relogio, dormir=self.dormir)

    def test_comandos(self):
        self.assertEqual(opcoes('ON'), (True, 0))
        self.assertEqual(opcoes('ON TESTE'), (False, 0))
        self.assertEqual(opcoes('ON -2,4'), (True, -2.4))
        for modo in ('ON TSTE', 'ON 3', 'ON +51', 'ONT'):
            with self.assertRaises(ValueError):
                opcoes(modo)

    def test_reconhece_so_inicio(self):
        self.assertEqual(pronto(self.pronto), (250, 708))
        self.assertIsNone(pronto(self.meio))
        self.assertIsNone(pronto(self.final))
        self.assertIsNone(pronto(np.zeros_like(self.pronto)))

    def test_circulo_sem_anel_nao_basta(self):
        f = self.pronto.copy()
        f[f[:, :, 0] == 22] = (13, 7, 7, 255)
        self.assertIsNone(pronto(f))

    def test_resposta_nao_se_soma_aos_sete_segundos(self):
        self.executar()
        self.assertEqual(len(self.toques), 2)
        a, b = self.toques
        self.assertEqual(a[1:], b[1:])
        self.assertAlmostEqual((b[0]-a[0])/1e9, 7, delta=.0001)

    def test_ajuste(self):
        self.executar(ajuste=-2.4)
        self.assertAlmostEqual((self.toques[1][0]-self.toques[0][0])/1e9, 6.9976, delta=.0001)

    def test_simulacao_sem_toques(self):
        self.assertIn('sem toques', self.executar(ativo=False))
        self.assertFalse(self.toques)

    def test_cancelamento(self):
        self.executar(cancelar=lambda _: self.ns > 1e9)
        self.assertEqual(len(self.toques), 1)

    def test_cronometro_nao_iniciou(self):
        self.meio = self.pronto
        self.assertIn('cancelado', self.executar())
        self.assertEqual(len(self.toques), 1)

    def test_cronometro_parou(self):
        self.final = self.meio
        self.assertIn('cancelado', self.executar())
        self.assertEqual(len(self.toques), 1)


if __name__ == '__main__':
    unittest.main()

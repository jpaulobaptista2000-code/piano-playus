"""Testes de visão e decisão com formas sintéticas. Nenhum acesso a ADB."""
import unittest
import cv2 as cv
import numpy as np
from zig import Zig, localizar


def cena(x, limite, escala=1, canais=3):
    f = np.full((400, 560, 3), (145, 58, 64), np.uint8)
    f[:, :limite] = (87, 222, 255)
    cv.circle(f, (x, 208), 13, (23, 24, 21), -1)
    if escala != 1:
        f = cv.resize(f, None, fx=escala, fy=escala)
    return cv.cvtColor(f, cv.COLOR_BGR2BGRA) if canais == 4 else f


class TestesZig(unittest.TestCase):
    def test_pista_alterada(self):
        for escala in (.7, 1, 1.4):
            for limite, esperado in ((307, True), (460, False)):
                with self.subTest(escala=escala, limite=limite):
                    bot = Zig()
                    for i, x in enumerate([210, 220, 230, 240, 250, 260, 270]):
                        bot.passo(cena(x, limite, escala, 4), i/30)
                    self.assertEqual(bot.total, int(esperado))

    def test_sem_pista_ou_com_duas_bolas(self):
        for limite in (0, 490):
            f = cena(200, limite)
            cv.circle(f, (300, 240), 14, (20, 20, 20), -1)
            self.assertIsNone(localizar(f)[0])

    def test_bola_parada(self):
        bot = Zig()
        f = cena(262, 300)
        for i in range(15):
            self.assertFalse(bot.passo(f, i/30))
        self.assertEqual(bot.total, 0)

    def test_aguarda_inversao(self):
        bot = Zig()
        for i in range(9):
            bot.passo(cena(230+6*i, 300), i/30)
        self.assertEqual(bot.total, 1)
        self.assertIsNotNone(bot.pendente)
        self.assertFalse(bot.passo(cena(270, 300), .3))
        self.assertEqual(bot.viragens, 1)
        self.assertIsNone(bot.pendente)

    def test_sem_resposta_para(self):
        bot = Zig()
        for i in range(7):
            bot.passo(cena(235+7*i, 300), i/30)
        self.assertEqual(bot.total, 1)
        self.assertFalse(bot.passo(cena(280, 300), .55))
        self.assertIn('confirmação', bot.fim)

    def test_perdeu_a_bola(self):
        bot = Zig()
        for i in range(5):
            bot.passo(cena(160+7*i, 490), i/30)
        self.assertFalse(bot.passo(cena(200, 0), .4))
        self.assertTrue(bot.fim)
        self.assertFalse(bot.passo(cena(270, 300), .45))

    def test_curva_para_a_direita(self):
        bot = Zig()
        for i in range(9):
            bot.passo(cv.flip(cena(210+10*i, 310), 1), i/30)
        self.assertEqual(bot.sentido, -1)
        self.assertEqual(bot.total, 1)

    def test_antecipacao(self):
        instantes = []
        for atraso in (.030, .070):
            bot = Zig()
            bot.atraso = atraso
            for i in range(18):
                if bot.passo(cena(180+9*i, 320), i/30):
                    instantes.append(i)
                    break
        self.assertEqual(len(instantes), 2)
        self.assertLess(instantes[1], instantes[0])


if __name__ == '__main__':
    unittest.main()

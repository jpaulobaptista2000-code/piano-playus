"""Sequências de imagens locais sem LDPlayer, ADB ou cliques."""
import unittest
import numpy as np
from piano import Piano


class TestesPiano(unittest.TestCase):
    def setUp(self):
        self.piano = Piano(android=True)

    def passo(self, ms, *teclas):
        frame = np.full((1000, 590, 4), (57, 8, 27, 255), np.uint8)
        for x, base in teclas:
            frame[base-210:base, x:x+126, :3] = 241
        return self.piano.passo(frame, ms / 1000)[1]

    def test_tecla_a_entrar(self):
        self.assertIsNone(self.passo(0, (280, 341)))
        self.assertIsNone(self.passo(33, (280, 366)))
        x, y = self.passo(66, (280, 403))
        self.assertEqual(x, 343)
        self.assertTrue(335 <= y < 403)

    def test_mesma_coluna_duas_teclas(self):
        # A primeira tecla é tocada e sai da imagem. A seguinte surge
        # acima, antes de expirar o bloqueio contra toques repetidos.
        self.passo(0, (280, 475))
        self.assertIsNotNone(self.passo(33, (280, 521)))
        self.passo(70, (280, 383))
        self.assertIsNotNone(self.passo(105, (280, 434)))
        self.assertEqual(self.piano.total, 2)

    def test_atraso_de_resposta_sem_repeticao(self):
        self.passo(0, (280, 438))
        self.assertIsNotNone(self.passo(33, (280, 495)))
        self.assertIsNone(self.passo(123, (280, 650)))
        self.assertIsNone(self.passo(156, (280, 699)))
        self.assertEqual(self.piano.total, 1)

    def test_par_de_teclas(self):
        self.passo(0, (151, 420), (280, 420))
        a = self.passo(33, (151, 450), (280, 450))
        b = self.passo(90, (151, 510), (280, 510))
        self.assertEqual({a[0], b[0]}, {214, 343})
        self.assertIsNone(self.passo(140, (151, 564), (280, 564)))

    def test_sem_movimento(self):
        for tempo in range(0, 300, 33):
            self.assertIsNone(self.passo(tempo, (280, 523)))


if __name__ == '__main__':
    unittest.main()

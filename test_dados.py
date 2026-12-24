"""Ensaios locais de Dice Roll, sem Windows nem ADB."""
import itertools
import unittest
from unittest.mock import patch

import cv2 as cv
import numpy as np

from dados import Sessao, RespostaInterrompida, enviar, ler


def imagem(faces, ronda=1, entrada=False, zero=False, rodar=False):
    """Quatro faces sintéticas, marcas de ronda e teclado em BGRA."""
    f = np.full((640, 360, 4), (22, 16, 10, 255), np.uint8)
    branco = (245, 245, 245, 255)
    preto = (18, 18, 18, 255)
    for i in range(ronda):
        cv.circle(f, (164 + i*16, 164), 4, branco, -1)
    for i, n in enumerate(faces):
        x, y = 126 + (i % 2)*108, 220 + (i // 2)*108
        cv.rectangle(f, (x-36, y-36), (x+35, y+35), branco, -1)
        pontos = []
        if n % 2:
            pontos.append((0, 0))
        if n in (2, 3):
            pontos.extend([(-16, -16), (16, 16)])
        if n in (4, 5, 6):
            pontos.extend(itertools.product((-16, 16), (-19, 0, 19) if n == 6 else (-16, 16)))
        for dx, dy in pontos:
            if rodar:
                dx, dy = -dy, dx
            cv.circle(f, (x+dx, y+dy), 7, preto, -1)
    if entrada:
        cv.rectangle(f, (175, 375), (185, 395), branco, -1)
    for n in range(0 if zero else 1, 10):
        linha, coluna = divmod(n-1, 3) if n else (3, 1)
        x, y = 76 + coluna*104, 440 + linha*54
        cv.rectangle(f, (x-7, y-9), (x+7, y+9), branco, -1)
    return f


class TestDados(unittest.TestCase):
    def test_todas_as_combinacoes(self):
        for faces in itertools.product(range(1, 7), repeat=4):
            leitura = ler(imagem(faces, rodar=faces[0] % 2 == 0))
            self.assertIsNotNone(leitura, faces)
            self.assertEqual(leitura.dados, faces)
            self.assertEqual(leitura.resposta, str(sum(faces)))

    def test_repeticao_entre_rondas_e_fim(self):
        s = Sessao()
        for i in (1, 2, 3):
            r = ler(imagem((4, 4, 4, 4), i))
            self.assertIsNone(s.passo(r, i))
            self.assertIsNone(s.passo(r, i+.03))
            self.assertEqual(s.passo(r, i+.06), r)
            for t in (.1, .2, .3):
                self.assertIsNone(s.passo(r, i+t))
        self.assertEqual(s.proxima, 4)

    def test_instabilidade_e_ronda_errada(self):
        s = Sessao()
        a = ler(imagem((1, 2, 3, 4)))
        b = ler(imagem((4, 3, 2, 1)))
        c = ler(imagem((4, 3, 2, 1), 2))
        d = ler(imagem((4, 3, 2, 1), entrada=True))
        for i, r in enumerate([a, a, b, b, None, b, b, a, c, c, c, d, d, d]):
            self.assertIsNone(s.passo(r, i*.03))
        self.assertIsNone(s.passo(a, 2))
        self.assertIsNone(s.passo(a, 2.01))
        self.assertIsNone(s.passo(a, 2.02))
        self.assertIsNone(s.passo(a, 2.5))
        self.assertIsNone(ler(imagem((1, 2, 3))))
        self.assertIsNone(ler(imagem((1, 2, 3, 0))))

    def test_teclas_e_zero_ativo(self):
        for faces in [(1, 1, 1, 1), (1, 2, 3, 4), (5, 5, 5, 5), (5, 5, 6, 6), (6, 6, 6, 6)]:
            inicial = imagem(faces)
            parcial = imagem(faces, entrada=True)
            confirmado = imagem(faces, entrada=True, zero=True)
            imagens = iter([inicial, parcial, confirmado])
            toques = []
            def tocar(x, y):
                toques.append((x, y))
                return 22
            r = ler(inicial)
            tempos = enviar(r, imagens.__next__, tocar, lambda: None)
            self.assertEqual(toques, [ler(confirmado).teclas[d] for d in str(sum(faces))])
            self.assertEqual(tempos, [22]*len(toques))

    def test_nao_repetir_toque_incerto(self):
        f = imagem((1, 2, 3, 4))
        r = ler(f)
        toques = []
        def tocar(x, y):
            toques.append((x, y))
        with patch('dados.time.perf_counter', side_effect=[0, .01, .02, .55]):
            with self.assertRaises(RespostaInterrompida):
                enviar(r, lambda: f, tocar, lambda: None)
        self.assertEqual(toques, [r.teclas['1']])
        for outro in [imagem(r.dados, entrada=True), imagem(r.dados, 2), imagem((4, 3, 2, 1))]:
            with self.assertRaises(RespostaInterrompida):
                enviar(r, lambda: outro, tocar, lambda: None)
        self.assertEqual(len(toques), 1)


if __name__ == '__main__':
    unittest.main()

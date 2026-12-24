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

    def test_rapido_espera_e_confirma_antes_de_tocar(self):
        f = imagem((2, 2, 3, 6))
        r = ler(f)
        s = Sessao(rapido=True)
        self.assertIsNone(s.passo(r, 0))
        self.assertIsNone(s.passo(r, .019))
        self.assertEqual(s.passo(r, .021), r)
        # O ecrã mudou entre a decisão e a confirmação.
        outro = imagem((2, 3, 2, 6))
        with self.assertRaises(RespostaInterrompida):
            enviar(r, lambda: outro, self.fail, lambda: None, rapido=True)

        # A confirmação da entrada continua a ser obrigatória para enviar o 3.
        parcial = imagem(r.dados, entrada=True)
        completo = imagem(r.dados, entrada=True, zero=True)
        fila = iter([f, parcial, completo])
        toques = []
        enviar(r, fila.__next__, lambda x, y: toques.append((x, y)), lambda: None, rapido=True)
        self.assertEqual(toques, [r.teclas['1'], r.teclas['3']])
        self.assertIsNone(next(fila, None))
        self.assertIsNone(s.passo(r, .25))

    def test_rapido_reinicia_apos_mudanca_ou_interrupcao(self):
        s = Sessao(rapido=True)
        a = ler(imagem((2, 2, 3, 6)))
        b = ler(imagem((2, 3, 2, 6)))
        self.assertIsNone(s.passo(a, 0))
        self.assertIsNone(s.passo(b, .030))
        self.assertIsNone(s.passo(None, .060))
        self.assertIsNone(s.passo(b, .090))
        self.assertIsNone(s.passo(b, .300))
        self.assertEqual(s.passo(b, .324), b)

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

    def test_ldplayer_13_com_teclado_compacto(self):
        # A marca da ronda está 48 px acima dos dados. Com o recorte antigo
        # só sobrava uma parte da marca após o primeiro toque.
        def ecra(numero, escrito):
            f = imagem((2, 2, 3, 6), numero, entrada=escrito, zero=escrito)
            f[150:178] = f[0]
            for i in range(numero):
                cv.circle(f, (164 + 16*i, 136), 4, (245, 245, 245, 255), -1)
            f[410:, :120] = np.roll(f[410:, :120], 18, axis=1)
            f[410:, 240:] = np.roll(f[410:, 240:], -18, axis=1)
            return np.roll(f, -6, axis=1)

        for numero in (1, 2, 3):
            inicial = ecra(numero, False)
            parcial = ecra(numero, True)
            r = ler(inicial)
            self.assertEqual(r.chave, (numero, (2, 2, 3, 6)))
            self.assertFalse(ler(parcial).vazio)
            capturas = iter([inicial, inicial, parcial])
            toques = []
            enviar(r, capturas.__next__, lambda x, y: toques.append((x, y)), lambda: None)
            self.assertEqual(toques, [(88, 440), (260, 440)])

        sem_marca = ecra(1, True)
        sem_marca[120:150] = sem_marca[0]
        self.assertIsNone(ler(sem_marca))
        sem_tecla = ecra(1, True)
        sem_tecla[420:460, 240:285] = sem_tecla[0, 0]
        self.assertIsNone(ler(sem_tecla))

    def test_nao_repetir_toque_incerto(self):
        f = imagem((1, 2, 3, 4))
        r = ler(f)
        toques = []
        def tocar(x, y):
            toques.append((x, y))
        with patch('dados.time.perf_counter', side_effect=[0, .01, .02, .55]):
            with self.assertRaisesRegex(RespostaInterrompida, 'apenas 1 de 10.*toca em 0'):
                enviar(r, lambda: f, tocar, lambda: None)
        self.assertEqual(toques, [r.teclas['1']])
        for outro in [imagem(r.dados, entrada=True), imagem(r.dados, 2), imagem((4, 3, 2, 1))]:
            with self.assertRaises(RespostaInterrompida):
                enviar(r, lambda: outro, tocar, lambda: None)
        self.assertEqual(len(toques), 1)


if __name__ == '__main__':
    unittest.main()

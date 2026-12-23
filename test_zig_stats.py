"""Medições sintéticas e histórico temporário, sem toques."""
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import cv2 as cv
import numpy as np

from zig import Bola, Zig, localizar
from zig_stats import TemposZig, guardar, historico, mostrar, referencia


class TestesAdaptacao(unittest.TestCase):
    def test_pico_isolado(self):
        z = Zig()
        for t in [.050]*8:
            z.atualizar_atraso(t)
        z.atualizar_atraso(.210)
        self.assertAlmostEqual(z.atraso, .050, delta=.002)
        self.assertEqual(z.limite, .075)

    def test_subida_e_recuperacao(self):
        z = Zig()
        for _ in range(4):
            z.atualizar_atraso(.130)
        self.assertLessEqual(z.atraso, .075)
        for _ in range(20):
            z.atualizar_atraso(.130)
        self.assertGreater(z.atraso, .095)
        self.assertLessEqual(z.atraso, .100)
        for _ in range(5):
            z.atualizar_atraso(.040)
        self.assertEqual(z.limite, .075)
        self.assertLess(z.atraso, .075)

    def test_bola_em_janela_pequena(self):
        frame = np.full((270, 360, 4), (86, 215, 245, 255), np.uint8)
        cv.ellipse(frame, (180, 130), (9, 7), 0, 0, 360, (12, 12, 12, 255), -1)
        frame[137, :] = frame[0, 0]
        frame[:, 189] = frame[0, 0]
        bola, _ = localizar(frame)
        self.assertIsNotNone(bola)
        self.assertEqual(bola.diametro, 16)

    def test_conta_uma_inversao_por_envio(self):
        tempos = TemposZig()
        tempos.inversao(.020)
        tempos.enviado(1, 6, 22)
        tempos.inversao(1.088)
        tempos.inversao(1.105)
        tempos.enviado(2, 8, 28)
        linha = tempos.resumo('fim', 1)
        self.assertEqual(linha['comandos'], 2)
        self.assertEqual(linha['confirmados'], 1)
        self.assertEqual(linha['viragem_mediana_ms'], '88.0')
        self.assertEqual(linha['adb_mediana_ms'], '25.0')
        self.assertEqual(linha['captura_mediana_ms'], '7.0')

    def test_sem_inversao(self):
        t = TemposZig()
        t.enviado(0, 12, 42)
        with redirect_stdout(io.StringIO()) as resumo:
            mostrar(t.resumo('Esc', 0))
        self.assertNotIn('Envio até', resumo.getvalue())
        self.assertIn('42.0 ms', resumo.getvalue())

    def test_historico_local(self):
        with tempfile.TemporaryDirectory() as pasta:
            f = Path(pasta)/'treinos.csv'
            for i in range(7):
                t = TemposZig()
                t.enviado(0, 7, 24)
                t.inversao(.08)
                guardar(t.resumo(f'fim {i}', 0), f)
            with redirect_stdout(io.StringIO()) as resumo:
                historico(f)
            self.assertEqual(resumo.getvalue().count('Paragem |'), 5)
            self.assertNotIn('fim 1', resumo.getvalue())
            self.assertIn('fim 6', resumo.getvalue())
            self.assertEqual(f.read_text(encoding='utf-8').count('adb_p95_ms'), 1)


class TestesReferencia(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.csv = Path(tmp.name)/'testes.csv'

    def sessao(self, n, mediana, p95, maximo):
        guardar(dict(comandos=n, confirmados=n-1, viragem_mediana_ms=mediana,
                     viragem_p95_ms=p95, viragem_max_ms=maximo), self.csv)

    def test_duas_sessoes_sem_somar_adb_ou_usar_maximo(self):
        self.assertIsNone(referencia(self.csv))
        self.sessao(221, 92.3, 109.3, 242.)
        self.assertIsNone(referencia(self.csv))
        self.sessao(201, 97.3, 110.4, 201.5)
        self.assertAlmostEqual(referencia(self.csv), .0948)
        self.sessao(3, 41, 46, 46)
        self.sessao(111, 71, 130, 212)
        self.assertAlmostEqual(referencia(self.csv), .0948)

    def test_historico_inconsistente(self):
        self.sessao(100, 50, 60, 75)
        self.sessao(100, 95, 106, 219)
        self.assertIsNone(referencia(self.csv))
        self.csv.write_text('conteúdo inválido', encoding='utf-8')
        self.assertIsNone(referencia(self.csv))

    def test_pico_e_mudanca_de_ritmo(self):
        z = Zig(.0948)
        inicial = z.atraso
        z.atualizar_atraso(.242)
        self.assertEqual(z.atraso, inicial)
        for _ in range(14):
            z.atualizar_atraso(.040)
        self.assertLess(z.atraso, .045)

    def test_curva_rapida_com_e_sem_referencia(self):
        def decidir(base, distancia):
            z = Zig(base)
            for _ in range(15):
                z.atualizar_atraso(.087)
            z.sentido = 1
            z.anterior = (0., Bola(200, 150, 25))
            z.intervalos.extend([.016]*8)
            z.velocidades.extend([450]*8)
            with patch('zig.localizar', return_value=(Bola(207, 150, 25), None)), \
                 patch('zig.borda', return_value=(distancia, 20., 1.)):
                return z.passo(None, .016)
        self.assertFalse(decidir(None, 60))
        self.assertTrue(decidir(.0948, 60))
        self.assertFalse(decidir(.0948, 65))

"""Testes locais. Não requerem LDPlayer nem enviam comandos reais."""
import unittest
from unittest.mock import patch
import cv2 as cv
import numpy as np
from android_piano import calibrar, dispositivo, instância, Ligacao, ErroADB


class TestesAndroid(unittest.TestCase):
    def setUp(self):
        self.android = np.full((800,450,3), (57,8,27), np.uint8)
        self.android[:65,60:360]=140
        self.android[150:320,120:218]=255
        self.android[335:505,230:328]=225
        self.android[700:780,25:425]=(118,122,235)
        self.janela = cv.copyMakeBorder(self.android,40,4,6,46,cv.BORDER_CONSTANT)

    def test_instancia_correta(self):
        linhas='0,A,11,101,1,55,77\n1,B,12,102,1,56,78'
        i=instância(linhas,12,56)
        self.assertEqual(dispositivo('usb device\nemulator-5556 device',i),'emulator-5556')
        with self.assertRaises(ErroADB):
            instância(linhas,99,99)
        with self.assertRaises(ErroADB):
            dispositivo('usb device\nemulator-5556 offline',i)

    def test_area_android(self):
        mapa=calibrar(self.janela,self.android)
        x,y=mapa.converter(231,440)
        self.assertAlmostEqual(x,225,delta=4)
        self.assertAlmostEqual(y,400,delta=4)
        with self.assertRaises(ErroADB):
            mapa.converter(480,350)
        with self.assertRaises(ErroADB):
            calibrar(self.janela,np.flip(self.android,axis=0))

    def test_diagnostico_sem_toques(self):
        ok,png=cv.imencode('.png',self.android)
        self.assertTrue(ok)
        foco=b'mCurrentFocus=Window{f5f u0 club.playus/.MainActivity}'
        respostas=[b'0,A,11,101,1,55,77',b'emulator-5554 device',foco,png.tobytes(),foco]
        with patch('android_piano.Path.is_file',return_value=True), \
             patch('android_piano.executar',side_effect=respostas), \
             patch('android_piano.subprocess.Popen'),patch('android_piano.threading.Thread'), \
             patch.object(Ligacao,'_executar') as enviar:
            adb=Ligacao('.',11,55)
            adb.verificar(lambda:self.janela)
            enviar.assert_called_once_with('command -v input >/dev/null',3)
            adb.tocar(231,440)
            self.assertTrue(enviar.call_args.args[0].startswith('input tap '))
            adb.fechar()

    def test_outra_aplicacao(self):
        with patch('android_piano.Path.is_file',return_value=True), \
             patch('android_piano.executar',side_effect=[
                 b'0,A,11,101,1,55,77',b'emulator-5554 device',
                 b'mCurrentFocus=Window{f5f u0 com.android.settings/.Settings}']):
            adb=Ligacao('.',11,55)
            with self.assertRaises(ErroADB):
                adb.verificar(lambda:self.janela)


if __name__=='__main__':
    unittest.main()

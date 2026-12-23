"""Testes locais. Não requerem LDPlayer nem enviam comandos reais."""
import unittest
from unittest.mock import patch, call
import cv2 as cv
import numpy as np
from android_piano import calibrar, dispositivo, instância, Ligacao, ErroADB, ligar_local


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

    def test_alias_local_e_colunas_extra(self):
        for nome in ('127.0.0.1:5555','localhost:5555','emulator-5554'):
            with self.subTest(nome=nome), patch('android_piano.executar',
                    return_value=f'{nome} device transport_id:5'.encode()) as run:
                self.assertEqual(ligar_local('adb',0),nome)
                run.assert_called_once_with('adb','devices')

    def test_ligacao_local_apos_arranque(self):
        respostas=[b'List of devices attached\n',b'connected to 127.0.0.1:5557',
                   b'127.0.0.1:5557 offline',b'127.0.0.1:5557 device']
        with patch('android_piano.executar',side_effect=respostas) as run, patch('android_piano.time.sleep'):
            self.assertEqual(ligar_local('adb',1),'127.0.0.1:5557')
            self.assertEqual(run.call_args_list, [call('adb','devices'),
                call('adb','connect','127.0.0.1:5557'),call('adb','devices'),call('adb','devices')])

    def test_recusa_outros_dispositivos(self):
        outros=b'usb_id device\n192.168.1.20:5555 device\nemulator-5556 device'
        with patch('android_piano.executar',side_effect=[outros,b'failed',outros,outros,outros]), \
                patch('android_piano.time.sleep'):
            with self.assertRaisesRegex(ErroADB,'instância 0'):
                ligar_local('adb',0)

    def test_nao_autorizado(self):
        with patch('android_piano.executar',return_value=b'emulator-5554 unauthorized') as run:
            with self.assertRaisesRegex(ErroADB,'não autorizada'):
                ligar_local('adb',0)
            run.assert_called_once_with('adb','devices')

    def test_sem_ligacao(self):
        for resposta,motivo in [(b'','Nenhum emulador'),(b'emulator-5554 offline','offline')]:
            with self.subTest(resposta=resposta), patch('android_piano.time.sleep'), \
                 patch('android_piano.executar',return_value=resposta):
                with self.assertRaisesRegex(ErroADB,motivo):
                    ligar_local('adb',0)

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

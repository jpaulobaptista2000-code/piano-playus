"""Toques locais na instância do LDPlayer selecionada. Sem controlo do rato."""
from dataclasses import dataclass
from pathlib import Path
import queue
import re
import subprocess
import threading
import time

import cv2 as cv
import numpy as np


class ErroADB(RuntimeError):
    pass


def executar(exe, *args):
    proc = subprocess.run([str(exe), *args], cwd=str(exe.parent),
                          capture_output=True, timeout=8,
                          creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if proc.returncode:
        erro = proc.stderr.decode(errors='replace').strip()[:180]
        raise ErroADB(erro or f'{exe.name} terminou com erro {proc.returncode}.')
    return proc.stdout


def instância(lista, janela, pid):
    indices = []
    for linha in lista.splitlines():
        dados = linha.split(',')
        if len(dados) < 7 or dados[4] != '1':
            continue
        try:
            indice, hwnd, processo = map(int, (dados[0], dados[2], dados[5]))
        except ValueError:
            continue
        if 0 <= indice < 1000 and (hwnd == janela or (processo == pid and pid > 0)):
            indices.append(indice)
    if len(indices) != 1:
        raise ErroADB('Não consegui associar a janela à instância do LDPlayer. Deixa apenas uma aberta.')
    return indices[0]


def destinos(indice):
    # A numeração do emulador começa em 5554. O transporte TCP começa em 5555.
    porta = 5555 + 2 * indice
    return (f'emulator-{porta-1}', f'127.0.0.1:{porta}', f'localhost:{porta}')


def estados_adb(lista):
    estados = {}
    for linha in lista.splitlines():
        dados = linha.split()
        if len(dados) >= 2 and re.fullmatch(r'(?:emulator-\d+|(?:127\.0\.0\.1|localhost):\d+)', dados[0]):
            estados[dados[0]] = dados[1]
    return estados


def dispositivo(lista, indice):
    estados = estados_adb(lista)
    ids = destinos(indice)
    for serial in ids:
        if estados.get(serial) == 'device':
            return serial
    if any(estados.get(s)=='unauthorized' for s in ids):
        raise ErroADB('Ligação não autorizada. Verifica o pedido de autorização ADB dentro do LDPlayer.')
    if any(estados.get(s)=='offline' for s in ids):
        raise ErroADB('A instância está offline. Espera pelo arranque completo do Android e reinicia apenas o LDPlayer se persistir.')
    if estados:
        raise ErroADB(f'A instância {indice} não está ligada. Fecha outros emuladores, confirma a ligação local e reinicia o LDPlayer.')
    raise ErroADB('Nenhum emulador local reconhecido. Confirma a opção de ligação local ADB, guarda e reinicia o LDPlayer.')


def ligar_local(adb, indice):
    ids = destinos(indice)
    def consultar():
        lista = executar(adb,'devices').decode(errors='replace')
        estados = estados_adb(lista)
        resumo = ', '.join(f'{serial} ({estado})' for serial,estado in estados.items())
        print('ADB local:', resumo or 'nenhum emulador reconhecido', flush=True)
        return lista,estados

    print(f'LDPlayer | instância {indice} | {ids[0]} ou {ids[1]}',flush=True)
    lista,estados = consultar()
    if any(estados.get(s) in ('device','unauthorized') for s in ids):
        return dispositivo(lista,indice)
    # Uma única ligação ao endereço local documentado para esta instância.
    # Nunca escolher outro dispositivo por ser o único disponível.
    print('A tentar ligação local a',ids[1],flush=True)
    try:
        resposta = executar(adb,'connect',ids[1]).decode(errors='replace').strip()
        if resposta:
            print('Resposta ADB:',resposta[:200],flush=True)
    except (ErroADB,subprocess.TimeoutExpired) as erro:
        print('Falha na ligação local:',erro,flush=True)
    # O comando connect pode devolver sucesso antes de o transporte ficar pronto.
    for atraso in (.15,.45,.9):
        time.sleep(atraso)
        lista,estados = consultar()
        if any(estados.get(s) in ('device','unauthorized') for s in ids):
            break
    return dispositivo(lista,indice)


@dataclass(frozen=True)
class Mapa:
    x: int
    y: int
    largura: int
    altura: int
    android_w: int
    android_h: int
    confianca: float

    def converter(self, x, y):
        nx = (x - self.x + .5) / self.largura
        ny = (y - self.y + .5) / self.altura
        if not (.025 < nx < .975 and .16 < ny < .965):
            raise ErroADB('Ponto fora da zona de jogo. Volta a verificar a janela.')
        return int(nx*self.android_w), int(ny*self.android_h)


def calibrar(janela, android):
    """Encontra a imagem Android na captura do Windows, excluindo título e barra lateral."""
    altura, largura = janela.shape[:2]
    h, w = android.shape[:2]
    if not .38 < w/h < .87:
        raise ErroADB('Abre o PlayUs na vertical antes de calibrar.')
    # Reduz as imagens só para procurar a escala. Nenhuma imagem é guardada.
    escala = min(1., 400 / altura)
    mini = cv.resize(cv.cvtColor(janela[:,:,:3], cv.COLOR_BGR2GRAY), None,
                     fx=escala, fy=escala, interpolation=cv.INTER_AREA)
    origem = cv.cvtColor(android, cv.COLOR_BGR2GRAY)
    if origem.std() < 5 or mini.std() < 5:
        raise ErroADB('Captura sem conteúdo. Confirma que o Piano está visível.')
    H, W = mini.shape
    limite = min(H, int(W*h/w))
    melhor = None
    for a in range(limite, int(.78*H), -2):
        l = round(a*w/h)
        if l > W or l < .70*W:
            continue
        modelo = cv.resize(origem, (l,a), interpolation=cv.INTER_LINEAR)
        res = cv.matchTemplate(mini, modelo, cv.TM_CCOEFF_NORMED)
        _, valor, _, (x,y) = cv.minMaxLoc(res)
        if melhor is None or valor > melhor[0]:
            melhor = valor,x,y,l,a
    if melhor is None or melhor[0] < .83:
        raise ErroADB('As imagens do Android e Windows não coincidem. Deixa o Piano destapado e parado.')
    valor,x,y,l,a = melhor
    return Mapa(round(x*largura/W),round(y*altura/H),round(l*largura/W),
                round(a*altura/H),w,h,valor)


class Ligacao:
    """Uma sessão local, sem fila de toques. Espera pela resposta de cada comando."""
    def __init__(self, pasta, janela, pid):
        self.adb = Path(pasta)/'adb.exe'
        console = Path(pasta)/'ldconsole.exe'
        if not self.adb.is_file() or not console.is_file():
            raise ErroADB('Faltam adb.exe ou ldconsole.exe na pasta do LDPlayer.')
        lista = executar(console,'list2').decode(errors='replace')
        indice = instância(lista, janela, pid)
        self.serial = ligar_local(self.adb, indice)
        self.processo = None
        self.respostas = queue.Queue()
        self.mapa = None

    def verificar_app(self):
        foco = executar(self.adb,'-s',self.serial,'shell','dumpsys','window')
        if not re.search(rb'mCurrentFocus=[^\r\n]*\bclub\.playus/', foco):
            raise ErroADB('O PlayUs não está em primeiro plano no Android. Fecha outros menus e tenta de novo.')

    def verificar(self, capturar):
        self.verificar_app()
        png = executar(self.adb,'-s',self.serial,'exec-out','screencap','-p')
        if not png.startswith(b'\x89PNG\r\n\x1a\n'):
            raise ErroADB('O Android não devolveu uma imagem PNG válida.')
        imagem = cv.imdecode(np.frombuffer(png,np.uint8),cv.IMREAD_COLOR)
        if imagem is None:
            raise ErroADB('Falha ao ler a imagem do emulador.')
        self.mapa = calibrar(capturar(),imagem)
        self.processo = subprocess.Popen([str(self.adb),'-s',self.serial,'shell'],
            cwd=str(self.adb.parent), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        threading.Thread(target=self._ler, args=(self.processo.stdout,), daemon=True).start()
        self._executar('command -v input >/dev/null', 3)
        self.verificar_app()
        m = self.mapa
        print(f'{self.serial} | PlayUs | Android {m.android_w} x {m.android_h} | '
              f'Área {m.largura} x {m.altura} em ({m.x}, {m.y}) | Correlação {m.confianca:.3f}',flush=True)

    def _ler(self, saida):
        try:
            for linha in saida:
                self.respostas.put(linha.strip())
        finally:
            self.respostas.put(None)

    def _executar(self, comando, timeout):
        self.processo.stdin.write((comando+'; echo PIANO_RC_$?\n').encode('ascii'))
        self.processo.stdin.flush()
        fim = time.monotonic()+timeout
        erro = False
        while True:
            try:
                linha = self.respostas.get(timeout=max(0.,fim-time.monotonic()))
            except queue.Empty:
                raise ErroADB('O Android não respondeu a tempo. Sessão interrompida.') from None
            if linha is None:
                raise ErroADB('O Android fechou a ligação ADB.')
            if re.search(rb'error|exception|denied|not found|failed',linha,re.I):
                erro = True
            match = re.search(rb'PIANO_RC_(\d+)$',linha)
            if match:
                if erro or match.group(1)!=b'0':
                    raise ErroADB('O Android recusou o comando. Não foram enviados novos toques.')
                return

    def tocar(self, x, y):
        ax,ay = self.mapa.converter(x,y)
        inicio = time.perf_counter()
        self._executar(f'input tap {ax} {ay}', .6)
        return (time.perf_counter()-inicio)*1000

    def fechar(self):
        if self.processo is not None:
            try:
                self.processo.stdin.close()
                self.processo.wait(timeout=.4)
            except (OSError,subprocess.TimeoutExpired):
                self.processo.terminate()
                self.processo.wait(timeout=1)
            finally:
                self.processo.stdout.close()

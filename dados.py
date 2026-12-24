"""Dice Roll para o projeto piano-playus. O modo de vídeo não abre o ADB."""
import sys
import time
from dataclasses import dataclass

import cv2 as cv

# Coordenadas numa grelha 3x3, com as duas orientações das diagonais.
PADROES = {1: ['4'], 2: ['08', '26'], 3: ['048', '246'], 4: ['0268'],
           5: ['02468'], 6: ['023568', '012678']}


class RespostaInterrompida(RuntimeError):
    """Não há confirmação suficiente para enviar o próximo toque."""


def contornos(mask):
    return cv.findContours(mask, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0]


def face(gray, box):
    x, y, w, h = box
    d = gray[y:y+h, x:x+w]
    mask = cv.threshold(d, 113, 255, cv.THRESH_BINARY_INV)[1]
    pontos = []
    for c in contornos(mask):
        area = cv.contourArea(c)/(w*h)
        if area < .006:
            continue
        a, b, largura, altura = cv.boundingRect(c)
        if not (.016 < area < .049 and .70 < largura/altura < 1.40 and
                .135 < largura/w < .265 and .135 < altura/h < .265):
            return
        pontos.append(((a+largura/2)/w, (b+altura/2)/h))
    n = len(pontos)
    for padrao in PADROES.get(n, []):
        # A face com seis pintas tem três filas ligeiramente mais afastadas.
        for p in padrao:
            j, i = divmod(int(p), 3)
            sx = .27 if n == 6 and padrao == '012678' else .22
            sy = .27 if n == 6 and padrao == '023568' else .22
            if not any(abs(u-.5-(i-1)*sx)<.087 and abs(v-.5-(j-1)*sy)<.087
                       for u, v in pontos):
                break
        else:
            return n


def ronda(mask, topo, lado, centro):
    # No LDPlayer 16:9 a marca pode ficar 0,7 lados acima da primeira face.
    ini = max(0, round(topo-.90*lado))
    fim = round(topo-.025*lado)
    if fim <= ini:
        return
    marcas = []
    for c in contornos(mask[ini:fim]):
        x, y, a, b = cv.boundingRect(c)
        if (.063*lado<a<.18*lado and .063*lado<b<.18*lado and
            abs(x+a/2-centro)<.39*lado and cv.contourArea(c)>.40*a*b):
            marcas.append((x+a/2, y+b/2))
    # A marca esquerda está sempre acesa. Ignorar o ponto decimal do relógio.
    primeira = [y for x, y in marcas if abs(x-centro+.23*lado) <= .085*lado]
    if len(primeira) != 1:
        return
    marcas = sorted((x, y) for x, y in marcas if abs(y-primeira[0]) <= .06*lado)
    if not 1 <= len(marcas) <= 3:
        return
    for i, (x, y) in enumerate(marcas):
        if abs(x-centro-(i-1)*.23*lado)>.085*lado:
            return
    return len(marcas)


def teclado(mask, base, centro):
    h, w = mask.shape
    digitos = []
    for c in contornos(mask[base:]):
        x, y, a, b = cv.boundingRect(c)
        if .012*w<a<.078*w and .026*w<b<.079*w:
            digitos.append((x+a/2, base+y+b/2))
    # Os centros de 2, 5 e 8 definem a distância vertical entre linhas.
    meio = sorted(y for x, y in digitos if abs(x-centro)<.035*w)
    for y0, y1, y2 in zip(meio, meio[1:], meio[2:]):
        dy = (y2-y0)/2
        if not (.085*w<dy<.225*w and abs(y1-y0-dy)<.12*dy and
                y0>h*.54 and y2+dy<h):
            continue
        # A distância entre colunas varia de 25% a 29% da largura nos dois formatos.
        laterais = sorted(x for x, y in digitos
                          if abs(y-y0) < .25*dy and .21*w < abs(x-centro) < .34*w)
        if len(laterais) != 2 or abs(sum(laterais)/2-centro) > .025*w:
            continue
        dx = (laterais[1]-laterais[0])/2
        teclas = {}
        for i in range(10):
            linha, col = divmod(i-1, 3) if i else (3, 1)
            px = centro+(col-1)*dx
            py = y0+linha*dy
            alvos = [(x, y) for x, y in digitos if abs(x-px)<.025*w and abs(y-py)<.25*dy]
            if len(alvos)==1:
                teclas[str(i)] = tuple(round(v) for v in alvos[0])
        if all(str(i) in teclas for i in range(1, 10)):
            return teclas, round(y0-.47*dy)


@dataclass
class Leitura:
    numero: int
    dados: tuple
    teclas: dict
    vazio: bool

    @property
    def chave(self):
        return self.numero, self.dados

    @property
    def resposta(self):
        return str(sum(self.dados))


def ler(frame):
    gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
    h, w = gray.shape
    mask = cv.threshold(gray, 166, 255, cv.THRESH_BINARY)[1]
    # Exigir quatro quadrados alinhados, sem contar faces laterais do lançamento.
    caixas = []
    for c in contornos(mask):
        x, y, a, b = cv.boundingRect(c)
        if (.12*w<a<.244*w and .91<a/b<1.10 and .19*h<y and y+b<.69*h
            and abs(x+a/2-w/2)<.29*w and cv.contourArea(c)>.914*a*b):
            caixas.append((x, y, a, b))
    if len(caixas) != 4:
        return
    caixas.sort(key=lambda q: q[1])
    caixas = sorted(caixas[:2])+sorted(caixas[2:])
    lado = sum(a+b for x, y, a, b in caixas)/8
    centros = [(x+a/2, y+b/2) for x, y, a, b in caixas]
    centro = sum(x for x, y in centros)/4
    if abs(centro-w/2) > .035*w:
        return
    for i, (x, y) in enumerate(centros):
        a, b = caixas[i][2:]
        if (max(abs(a-lado), abs(b-lado))>.088*lado or
            abs(x-centro-(i%2-.5)*1.5*lado)>.15*lado or
            abs(y-centros[0][1]-(i//2)*1.5*lado)>.16*lado):
            return
    dados = tuple(face(gray, q) for q in caixas)
    if not all(dados):
        return
    numero = ronda(mask, min(q[1] for q in caixas), lado, centro)
    base = max(y+b for x, y, a, b in caixas)+round(.04*lado)
    pad = teclado(mask, base, centro)
    if not numero or not pad:
        return
    teclas, fim = pad
    if fim-base<.27*lado:
        return
    entrada = gray[base:fim, int(.29*w):int(.71*w)]
    vazio = cv.countNonZero(cv.threshold(entrada, 104, 255, 0)[1])<.009*lado**2
    return Leitura(numero, dados, teclas, vazio)


class Sessao:
    def __init__(self, rapido=False):
        # Em modo rápido, enviar() faz a terceira leitura antes do primeiro toque.
        self.min_leituras, self.min_tempo = (2, .020) if rapido else (3, .046)
        self.proxima = 1
        self.anterior = None
        self.inicio = 0
        self.ultima = 0
        self.n = 0

    def passo(self, leitura, t):
        # A mesma combinação pode voltar a sair. A marca da ronda distingue os lançamentos.
        if not leitura or not leitura.vazio or leitura.numero != self.proxima or self.proxima > 3:
            self.anterior = None
            return
        if leitura.chave != self.anterior or t-self.ultima > .14:
            self.anterior = leitura.chave
            self.inicio = t
            self.n = 0
        self.ultima = t
        self.n += 1
        if self.n >= self.min_leituras and t-self.inicio >= self.min_tempo:
            self.proxima += 1
            self.anterior = None
            return leitura


def mostrar(r):
    return f"{r.numero}/3   " + ' + '.join(map(str, r.dados)) + ' = ' + r.resposta


def video(path):
    cap = cv.VideoCapture(str(path))
    if not cap.isOpened():
        raise ValueError('Não foi possível abrir o vídeo.')
    estado = Sessao()
    fps = cap.get(cv.CAP_PROP_FPS) or 30
    i = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            r = estado.passo(ler(frame), i/fps)
            if r:
                print(f'{i/fps:.2f} s   {mostrar(r)}')
            i += 1
    finally:
        cap.release()
    print(f'{estado.proxima-1}/3 rondas reconhecidas. Sem toques.')
    return 0 if estado.proxima == 4 else 1


def enviar(r, capturar, tocar, verificar, *, rapido=False):
    tempos = []
    # Confirmar a mesma ronda antes de cada toque. Nunca repetir um envio incerto.
    for i, digito in enumerate(r.resposta):
        limite = time.perf_counter()+(.50 if i else .15)
        while True:
            verificar()
            atual = ler(capturar())
            if time.perf_counter() > limite:
                if not i:
                    raise RespostaInterrompida('Não confirmei o ecrã a tempo. Nenhum toque nesta ronda.')
                if not atual:
                    motivo = 'perdi a leitura da ronda, dos dados ou do teclado'
                elif atual.vazio:
                    motivo = 'campo ainda vazio'
                elif '0' not in atual.teclas:
                    motivo = 'tecla 0 ainda inativa'
                else:
                    motivo = 'confirmação tardia'
                raise RespostaInterrompida(
                    f'Enviei apenas {r.resposta[0]} de {r.resposta} ({motivo}). '
                    f'Se vês só o {r.resposta[0]} na mesma ronda, toca em {digito}.')
            if atual and atual.chave != r.chave:
                raise RespostaInterrompida('Os dados ou a ronda mudaram. Parei.')
            if atual and not i and not atual.vazio:
                raise RespostaInterrompida('Já há uma resposta no ecrã. Parei.')
            if (atual and digito in atual.teclas and
                    (not i or (not atual.vazio and '0' in atual.teclas))):
                x, y = atual.teclas[digito]
                verificar()
                tempos.append(tocar(x, y))
                break
            time.sleep(.001 if rapido else .005)
    return tempos


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Usa Iniciar.cmd para jogar ou python dados.py ficheiro.mp4 para analisar um vídeo.')
    cv.setNumThreads(2)
    try:
        sys.exit(video(sys.argv[1]))
    except (OSError, ValueError, cv.error) as erro:
        sys.exit(str(erro))

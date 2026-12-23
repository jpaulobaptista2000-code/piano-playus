"""Decisões do Zig a partir de imagens. Não envia toques."""
from collections import deque
from dataclasses import dataclass
from statistics import median
import cv2 as cv
import numpy as np


FAIXA = (.42, .84)


@dataclass(frozen=True)
class Bola:
    x: float
    y: float
    diametro: float


def localizar(frame):
    """Recebe a faixa de 42 a 84% da altura Android em BGR ou BGRA."""
    h, w, canais = frame.shape
    preto = cv.inRange(frame, (0,) * canais, (65, 65, 70, 255)[:canais])
    pista = cv.inRange(frame, (0, 166, 182, 0)[:canais], (165, 255, 255, 255)[:canais])
    if cv.countNonZero(pista) < .02 * w * h:
        return None, None
    candidatos = []
    for c in cv.findContours(preto, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0]:
        x, y, a, b = cv.boundingRect(c)
        if not (.025*w <= a <= .081*w and .78*a <= b <= 1.24*a and .15*h < y+b/2 < .87*h):
            continue
        if cv.contourArea(cv.convexHull(c)) < .55*a*b:
            continue
        # A bola deve estar rodeada pela face superior amarela, não só pela sombra.
        zona = pista[max(0,y-b//2):y+b+b//2, max(0,x-a//2):x+a+a//2]
        if cv.countNonZero(zona) >= .20*zona.size:
            candidatos.append(Bola(x+a/2, y+b/2, (a+b)/2))
    if len(candidatos) != 1:
        return None, None
    return candidatos[0], pista


def borda(pista, bola, sentido):
    """Distância horizontal à borda na direção atual e velocidade relativa."""
    x, y, d = bola.x, bola.y, bola.diametro
    h, w = pista.shape
    # Perspetiva estimada das duas famílias de retas no vídeo. As unidades
    # são diâmetros da bola. A inclinação varia com a posição na janela.
    lateral = (x - w/2) / d
    if sentido < 0:
        horizontal = 37 + lateral
        meio = .0205 * horizontal * d
        fator = .91 * horizontal / 37
    else:
        horizontal = 64 - lateral
        meio = .016 * horizontal * d
        fator = 1.05 * horizontal / 64
    passos = np.arange(0, round(5*d))
    xs = round(x) + sentido*passos
    ys = np.rint(y+.43*d-passos*31.5/horizontal).astype(int)
    validos = (xs>=0) & (xs<w) & (ys>=0) & (ys<h)
    xs, ys = xs[validos], ys[validos]
    # Preencher só a zona ocultada pela bola e ignorar fissuras de 1-2 px.
    trajeto = pista[ys, xs] == 0
    trajeto[(xs-x)**2 + (ys-y)**2 < (.58*d)**2] = False
    faltas = np.flatnonzero(trajeto[:-2] & trajeto[1:-1] & trajeto[2:])
    if not len(faltas):
        return None
    return float(faltas[0]), meio, fator


class Zig:
    def __init__(self):
        self.anterior = None
        self.velocidades = deque(maxlen=13)
        self.sentido = 0
        self.pendente = None
        self.ultima_bola = None
        self.atraso = .042
        self.intervalos = deque(maxlen=13)
        self.total = 0
        self.viragens = 0
        self.fim = ''
        self.dados = ''

    def passo(self, frame, agora):
        bola, pista = localizar(frame)
        if self.fim:
            return False
        if self.pendente is not None and agora-self.pendente > .32:
            self.fim = 'Sem confirmação da mudança de direção.'
            return False
        if self.ultima_bola is not None and agora-self.ultima_bola > .23:
            if self.sentido:
                self.fim = 'Perdi a bola ou a pista.'
                return False
            self.anterior = None
        if bola is None:
            return False
        self.ultima_bola = agora
        if self.anterior is None:
            self.anterior = (agora, bola)
            return False
        t, ant = self.anterior
        dx = bola.x-ant.x
        dt = agora-t
        d = bola.diametro
        if abs(dx)<max(1.4, .055*d) or dt <= .003:
            if self.sentido and dt > .25:
                self.fim = 'Bola parada.'
            elif not self.sentido and dt > .12:
                self.anterior = (agora, bola)
            return False
        self.anterior = (agora, bola)
        if abs(bola.y-ant.y) > .6*d or abs(dx)>max(1.6*d,55*d*dt) or abs(ant.diametro-d)>.25*d:
            return False
        sentido = 1 if dx>0 else -1
        if dt < .1 or not self.intervalos:
            self.intervalos.append(dt)
        if sentido != self.sentido:
            if self.sentido:
                self.viragens += 1
                if self.pendente is not None:
                    # Intervalo até à inversão visível, não o tempo total do comando.
                    observado = agora-self.pendente-.5*median(self.intervalos)
                    self.atraso = .8*self.atraso+.2*min(.075,max(.030,observado))
                    self.pendente = None
            self.sentido = sentido
        else:
            if 1 < abs(dx)/dt/d < 55:
                self.velocidades.append(abs(dx)/dt)
        if self.pendente is not None or len(self.velocidades)<2:
            return False
        leitura = borda(pista, bola, sentido)
        if leitura is None:
            return False
        distancia, meio, fator = leitura
        velocidade = median(self.velocidades)
        # Compensar também a espera entre duas imagens diferentes.
        horizonte = self.atraso + .5*median(self.intervalos)
        antecedencia = min(meio*1.65, velocidade*fator*horizonte)
        if distancia > 1.11*meio + antecedencia:
            return False
        self.pendente = agora
        self.total += 1
        self.dados = (f'{"D" if sentido>0 else "E"} | borda {distancia:.0f} px | '
                      f'{velocidade:.0f} px/s | previsão {self.atraso*1000:.0f} ms')
        return True

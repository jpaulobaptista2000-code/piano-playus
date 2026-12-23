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
        if not (.025*w <= a <= .081*w and round(.78*a) <= b <= round(1.24*a) and .15*h < y+b/2 < .87*h):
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
    def __init__(self, referencia=None):
        self.referencia = referencia
        self.anterior = None
        self.velocidades = deque(maxlen=13)
        self.sentido = 0
        self.pendente = None
        self.ultima_bola = None
        self.atraso = .042
        self.recentes = deque(maxlen=5)
        self.limite = .075
        if referencia is not None:
            # A viragem observada inclui a espera pela imagem seguinte.
            # No arranque presumir 60 FPS até medir os intervalos reais.
            self.atraso = min(.100, max(.030, referencia - .5/60))
            self.limite = .100 if self.atraso > .075 else .075
        self.acima_75 = 0
        self.intervalos = deque(maxlen=13)
        self.total = 0
        self.viragens = 0
        self.fim = ''
        self.dados = ''

    def atualizar_atraso(self, observado):
        # O tempo inclui a captura e a deteção da inversão. O ADB faz parte
        # deste intervalo, por isso não se soma a duração da resposta.
        if observado > .150:
            return  # Uma pausa longa não representa o atraso normal.
        self.recentes.append(observado)
        # Exigir lentidão persistente antes de ultrapassar o antigo teto.
        if len(self.recentes) == 5:
            lentas = sum(t > .075 for t in self.recentes)
            if lentas >= 4:
                self.limite = .100
            elif lentas <= 1:
                self.limite = .075
        # Uma única imagem atrasada não deve desviar as próximas curvas.
        amostra = median(self.recentes) if len(self.recentes) >= 3 else observado
        alvo = min(self.limite, max(.030, amostra))
        self.atraso = min(self.limite, .75*self.atraso + .25*alvo)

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
                    self.atualizar_atraso(observado)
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
        # A referência já inclui a resposta ADB. Deixar prevalecer a
        # sessão atual se o ritmo do emulador mudar.
        if self.referencia is not None:
            if len(self.recentes) < 5:
                horizonte = (horizonte + self.referencia)/2
            elif abs(horizonte-self.referencia) < .020:
                horizonte += .25*(self.referencia-horizonte)
        # Aumentar gradualmente a margem apenas com atraso confirmado.
        extra = min(.20, max(0., self.atraso-.075)*8)
        if self.referencia and len(self.recentes) == 5 and self.limite > .075:
            # Nas sequências rápidas, o antigo teto podia cortar a previsão
            # antes da curva. Manter a antecipação abaixo de uma casa.
            extra = max(extra, min(.30, max(0., horizonte-.075)*15))
        antecedencia = min(meio*(1.65+extra), velocidade*fator*horizonte)
        if distancia > 1.11*meio + antecedencia:
            return False
        self.pendente = agora
        self.total += 1
        if self.atraso > .075:
            self.acima_75 += 1
        self.dados = (f'{"D" if sentido>0 else "E"} | borda {distancia:.0f} px | '
                      f'{velocidade:.0f} px/s | previsão {self.atraso*1000:.0f} ms')
        return True

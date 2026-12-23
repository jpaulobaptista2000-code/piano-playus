"""On Time! Um único par de toques, com relógio monotónico no PC."""
import math
import re
import time

import cv2 as cv
import numpy as np


def opcoes(modo):
    """Devolve (ativo, ajuste em ms). Nunca ativa um modo desconhecido."""
    if modo == 'ON TESTE':
        return False, 0.
    m = re.fullmatch(r'(?:ON|ONTIME|ON TIME)(?: ([+-]\d{1,2}(?:[.,]\d{1,3})?))?', modo)
    if m:
        ajuste = float((m.group(1) or '0').replace(',', '.'))
        if abs(ajuste) <= 50:
            return True, ajuste
    raise ValueError('Usa ON, ON TESTE ou ON seguido de um ajuste entre -50 e +50 ms.')


def pronto(imagem):
    """Reconhece o círculo cinzento, o texto claro e o fundo escuro."""
    h, w = imagem.shape[:2]
    cinza = cv.cvtColor(imagem, cv.COLOR_BGR2GRAY)
    inicio = int(.59*h)
    regiao = cinza[inicio:int(.94*h), :]
    mascara = cv.inRange(regiao, 36, 185)
    for contorno in cv.findContours(mascara, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0]:
        x, y, a, b = cv.boundingRect(contorno)
        y += inicio
        cx, cy = x+a//2, y+b//2
        if not (.068*w < a < .165*w and .84*a < b < 1.18*a and abs(cx-w/2) < .035*w):
            continue
        if not (.65*h < cy < .91*h and .65 < cv.contourArea(contorno)/(a*b) < .86):
            continue
        miolo = imagem[cy-b//5:cy+b//5, cx-a//5:cx+a//5, :3]
        if np.ptp(miolo.mean(axis=(0, 1))) > 18:
            continue
        texto = cinza[max(0,cy-int(.73*w)):cy-int(.16*w), int(.14*w):int(.86*w)]
        # O Piano também mostra um círculo e instruções. Exigir as duas
        # laterais do anel cinzento do cronómetro antes de aceitar o alvo.
        faixa = texto.shape[1]//4
        if any(((lado >= 12) & (lado <= 34)).mean() < .08
               for lado in (texto[:, :faixa], texto[:, -faixa:])):
            continue
        if (texto < 35).mean() > .70 and .012 < (texto > 200).mean() < .32:
            return cx, cy
    return None


def anel(imagem):
    """Área do arco verde em unidades de largura ao quadrado."""
    h, w = imagem.shape[:2]
    recorte = imagem[round(.26*h):round(.89*h), :, :3]
    verde = cv.inRange(recorte, (100, 160, 0), (255, 255, 115))
    return cv.countNonZero(verde)/(w*w)


def ronda(capturar, interromper, tocar, avisar, ajuste=0., *,
          relogio=time.perf_counter_ns, dormir=time.sleep):
    """tocar=None simula o intervalo. Não há retentativas depois do primeiro toque."""
    if not math.isfinite(ajuste) or abs(ajuste) > 50:
        raise ValueError('Ajuste inválido.')
    segundo = 1_000_000_000
    intervalo = 7*segundo + round(ajuste*1_000_000)
    prazo = relogio() + 90*segundo
    desde = None
    anterior = None
    while relogio() < prazo:
        if interromper(False):
            return 'Cancelado antes de iniciar.'
        alvo = pronto(capturar())
        if alvo is None or anterior is None or math.dist(alvo, anterior) > 5:
            desde = relogio()
        elif relogio()-desde >= 450_000_000:
            break
        anterior = alvo
        dormir(.025)
    else:
        return 'Não encontrei o círculo de início. Nenhum toque enviado.'

    # A referência é a chamada de envio e nunca o retorno do primeiro comando.
    if interromper(True):
        return 'Cancelado antes de iniciar.'
    inicio = relogio()
    ida = tocar(*alvo) if tocar else None
    meta = inicio + intervalo
    avisar()
    parcial = None
    confirmado = False
    while True:
        if interromper(True):
            return 'Cancelado durante a contagem.'
        agora = relogio()
        restante = meta-agora
        if restante <= 45_000_000:
            break
        # Validar a progressão antes da fase crítica. Não usamos o valor
        # desenhado no mostrador para determinar o instante do segundo toque.
        if tocar and parcial is None and agora-inicio >= 2*segundo:
            parcial = anel(capturar())
            if not .007 < parcial < .095:
                return 'Cronómetro em movimento não confirmado. Segundo toque cancelado.'
        if tocar and not confirmado and restante < 250_000_000:
            final = anel(capturar())
            if parcial is None or not (.034 < final < .215 and final > 1.55*parcial):
                return 'O anel não progrediu como esperado. Segundo toque cancelado.'
            confirmado = True
        dormir(.008)
    if tocar and not confirmado:
        return 'Não consegui validar a contagem a tempo. Segundo toque cancelado.'
    # Deixar de capturar e de desenhar. Só os últimos 3 ms usam espera ativa.
    while True:
        if interromper(True):
            return 'Cancelado antes do segundo toque.'
        falta = meta-relogio()
        if falta <= 3_000_000:
            break
        dormir(min(.006, (falta-3_000_000)/segundo))
    while relogio() < meta:
        pass
    if interromper(True):
        return 'Cancelado antes do segundo toque.'
    fim = relogio()
    if fim-meta > 100_000_000:
        return 'O PC interrompeu a contagem. Segundo toque cancelado.'
    volta = tocar(*alvo) if tocar else None
    resultado = f'Intervalo no PC {(fim-inicio)/segundo:.6f} s | desvio do agendamento {(fim-meta)/1e6:+.3f} ms'
    if tocar:
        return f'{resultado} | respostas ADB {ida:.1f} e {volta:.1f} ms. Confirma o resultado no jogo.'
    return f'{resultado} | TESTE sem toques.'

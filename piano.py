"""Piano para LDPlayer no Windows. Sem envio de dados. Ver README.md."""
import sys
import time
from pathlib import Path
from collections import deque
import cv2 as cv
import numpy as np

def encontrar(frame):
    # A janela inclui por vezes o título e a barra lateral do emulador.
    h, w = frame.shape[:2]
    if not .40 < w/h < .86:
        return []
    b,g,r = cv.split(frame[::12,::12,:3])
    roxo = (b>32)&(b<108)&(g<50)&(r<80)&(b.astype(int)-r>9)&(b.astype(int)-g>20)
    if roxo.mean()<.33:
        return []
    mask = cv.inRange(frame,(189,189,189,0)[:frame.shape[2]],(255,)*frame.shape[2])
    mask[:int(.235*h)] = 0
    mask[int(.962*h):] = 0
    # As teclas podem tocar-se nos cantos. Usar conectividade 4 e
    # descartar a pontuação no topo antes de procurar os retângulos.
    stats=cv.connectedComponentsWithStats(mask,connectivity=4)[2]
    saida=[]
    for x,y,a,b,area in stats[1:].tolist():
        if not (.146*w<a<.272*w and .102*h<b<.29*h and .68*a<b<2.35*a):
            continue
        if area < .86*a*b or y+b >= int(.962*h):
            continue
        cx=x+a//2
        if not (.042*w<cx<.954*w) or not mask[y+b//2,cx]:
            continue
        saida.append((x,y,a,b))
    return sorted(saida,key=lambda t:-(t[1]+t[3]))

def comparar(atual,antes):
    x,y,a,b=atual
    X,Y,A,B=antes
    return (abs(x-X)<.09*a and abs(a-A)<.08*a and
            abs((y+b)-(Y+B))<=.65*max(b,B) and
            abs(y-Y)<.68*max(b,B))

class Piano:
    def __init__(self, android=False):
        self.android=android
        self.hist=deque(maxlen=32)
        self.bloqueios=[]
        self.ultimo=-10.
        self.total=0

    def continua(self, atual, anterior, dt, altura):
        if not self.android:
            return comparar(atual,anterior)
        # A base da mesma tecla desce, mesmo quando o topo está cortado.
        # Um salto para cima indica outra tecla na mesma coluna. Tolerar
        # pequenas oscilações e o intervalo maior durante uma resposta ADB.
        x,y,a,b=atual
        X,Y,A,B=anterior
        deslocamento=(y+b)-(Y+B)
        limite=min(.92*max(b,B), max(.65*max(b,B),2.25*dt*altura))
        return (abs(x-X)<.09*a and abs(a-A)<.08*a
                and -3<=deslocamento<=limite)

    def passo(self,frame,t):
        caixas=encontrar(frame)
        self.hist.append((t,caixas))
        while self.hist and t-self.hist[0][0]>.112:
            self.hist.popleft()
        retidos=[]
        for quando,anterior in self.bloqueios:
            iguais=[c for c in caixas if self.continua(c,anterior,t-quando,len(frame))]
            if iguais:
                retidos.append((t,iguais[0]))
            elif t-quando<.085:
                retidos.append((quando,anterior))
        self.bloqueios=retidos
        if t-self.ultimo<.043:
            return caixas,None
        for c in caixas:
            x,y,a,b=c
            # Uma tecla inteira tem cerca de 1,68 vezes a largura.
            # Esperar por mais área visível evita tocar junto ao marcador.
            if self.android and b < 1.28*a:
                continue
            if any(self.continua(c,old,t-quando,len(frame)) for quando,old in retidos):
                continue
            # Exigir movimento descendente, mesmo se o topo estiver cortado.
            for ts,hist in reversed(self.hist):
                dt=t-ts
                if dt<.024:
                    continue
                for ant in hist:
                    if not comparar(c,ant):
                        continue
                    d=(y+b)-(ant[1]+ant[3])
                    if not max(2,.035*dt*len(frame))<=d<=2.25*dt*len(frame):
                        continue
                    cx=x+a//2
                    cy=y+b//2+min(round(d*.022/dt),b//5)
                    if self.android:
                        cy=max(cy,y+round(.60*b))
                    if frame[cy,cx,:3].min()<189:
                        continue
                    self.bloqueios.append((t,c))
                    self.ultimo=t
                    self.total+=1
                    return caixas,(cx,cy)
        return caixas,None

def marcar(frame,caixas,ponto):
    for x,y,w,h in caixas:
        cv.rectangle(frame,(x+1,y+1),(x+w-2,y+h-2),(30,176,248),3)
    if ponto:
        cv.circle(frame,ponto,16,(40,45,20),-1)
        cv.circle(frame,ponto,13,(64,233,69),-1)
        cv.circle(frame,ponto,5,(28,46,19),-1)
    return frame

def video(path):
    cap=cv.VideoCapture(str(path))
    fps=cap.get(cv.CAP_PROP_FPS)
    if not cap.isOpened() or not 1<=fps<=240:
        raise ValueError('Não consegui ler o vídeo.')
    saida=path.with_name(path.stem+'_analise_'+str(time.time_ns())+'.mp4')
    w,h=[int(cap.get(k))//2*2 for k in (3,4)]
    writer=cv.VideoWriter(str(saida),cv.VideoWriter_fourcc(*'mp4v'),fps,(w,h))
    if not writer.isOpened():
        raise ValueError('Não consegui guardar o vídeo.')
    bot=Piano()
    i=0
    try:
        while True:
            ok,frame=cap.read()
            if not ok: break
            caixas,ponto=bot.passo(frame,i/fps)
            if ponto:
                print(f'{i/fps:.3f}',ponto[0],ponto[1])
            writer.write(marcar(frame,caixas,ponto)[:h,:w])
            i+=1
    finally:
        writer.release()
        cap.release()
    print('Sugestões de toque:',bot.total,'| Ficheiro:',saida)

if __name__=='__main__':
    args = sys.argv[1:]
    if args and args[0].upper() not in ('DADOS', 'DADOS TESTE', 'DADOS RAPIDO', 'DADOS RÁPIDO'):
        video(Path(args[0]))
    elif len(args) == 3 and args[1].upper() == 'TESTE':
        from dados import video as video_dados
        try:
            sys.exit(video_dados(args[2]))
        except (ValueError, OSError, cv.error) as erro:
            sys.exit(str(erro))
    else:
        from janela import executar
        executar(Piano, marcar, ' '.join(args).upper() or None)

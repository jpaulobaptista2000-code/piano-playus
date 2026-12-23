"""Interação local com uma única janela do LDPlayer, em primeiro plano."""
import ctypes as c
from ctypes import wintypes as wt
from pathlib import Path
import time
import cv2 as cv
import mss
import numpy as np

u=c.WinDLL('user32',use_last_error=True)
k=c.WinDLL('kernel32',use_last_error=True)
try:
    u.SetProcessDpiAwarenessContext(c.c_void_p(-4))
except AttributeError:
    u.SetProcessDPIAware()
def func(lib,name,ret,*args):
    f=getattr(lib,name)
    f.restype=ret
    f.argtypes=args
    return f

hw=wt.HWND
p=wt.POINT
fg=func(u,'GetForegroundWindow',hw)
at=func(u,'WindowFromPoint',hw,p)
ancestor=func(u,'GetAncestor',hw,hw,wt.UINT)
key=func(u,'GetAsyncKeyState',c.c_short,c.c_int)
getrect=func(u,'GetWindowRect',wt.BOOL,hw,c.POINTER(wt.RECT))
getpid=func(u,'GetWindowThreadProcessId',wt.DWORD,hw,c.POINTER(wt.DWORD))
openp=func(k,'OpenProcess',wt.HANDLE,wt.DWORD,wt.BOOL,wt.DWORD)
close=func(k,'CloseHandle',wt.BOOL,wt.HANDLE)
namep=func(k,'QueryFullProcessImageNameW',wt.BOOL,wt.HANDLE,wt.DWORD,wt.LPWSTR,c.POINTER(wt.DWORD))
getmouse=func(u,'GetCursorPos',wt.BOOL,c.POINTER(p))
setmouse=func(u,'SetCursorPos',wt.BOOL,c.c_int,c.c_int)
mouse=func(u,'mouse_event',None,wt.DWORD,wt.DWORD,wt.DWORD,wt.DWORD,c.c_size_t)
def processo(win):
    pid=wt.DWORD()
    getpid(win,c.byref(pid))
    handle=openp(0x1000,False,pid.value)
    if not handle: return ''
    try:
        n=wt.DWORD(2048)
        text=c.create_unicode_buffer(n.value)
        if namep(handle,0,text,c.byref(n)):
            return Path(text.value).name.lower()
        return ''
    finally:
        close(handle)

def rect(win):
    r=wt.RECT()
    if not getrect(win,c.byref(r)): return None
    return r.left,r.top,r.right-r.left,r.bottom-r.top

def down(v):
    return bool(key(v)&0x8000)

def pertence(win,x,y):
    return ancestor(at(p(x,y)),2)==win

def tocar(win,area,x,y):
    if not pertence(win,x,y) or down(1) or down(27) or fg()!=win: return False
    if not setmouse(x,y): return False
    pos=p()
    if (not getmouse(c.byref(pos)) or (pos.x,pos.y)!=(x,y) or not pertence(win,x,y)
        or fg()!=win or rect(win)!=area or down(27) or down(1)):
        return False
    mouse(2,0,0,0,0)
    try: time.sleep(.012)
    finally: mouse(4,0,0,0,0)
    return True

EMULADORES = {'dnplayer.exe','ldplayer.exe','ldplayer9.exe','ldplayer14.exe'}

TITULO = 'Piano | Observacao sem cliques'


def mensagem(estado, instrucao):
    fundo = np.full((480, 300, 3), (49, 29, 32), np.uint8)
    for y, texto, tamanho, cor in (
        (50, 'PIANO    /    SEM CLIQUES', .54, (194, 192, 255)),
        (222, estado, .75, (243, 244, 255)),
        (260, instrucao, .48, (234, 224, 222)),
        (445, 'Esc para fechar', .45, (186, 168, 188)),
    ):
        cv.putText(fundo, texto, (14,y), cv.FONT_HERSHEY_SIMPLEX, tamanho, cor, 1, cv.LINE_AA)
    cv.imshow(TITULO, fundo)


def fechou(ms):
    if cv.waitKey(ms) == 27 or down(27):
        return True
    try:
        return cv.getWindowProperty(TITULO, cv.WND_PROP_VISIBLE) < 1
    except cv.error:
        return True


def posicionar(area, monitores):
    # Deixar espaço para o título e a moldura e evitar recapturar a própria janela.
    x,y,w,h = area
    largura = max(300, round(480*w/h)) + 40
    for m in monitores:
        esq, topo = m['left'], m['top']
        direita = esq + m['width']
        if not (esq <= x+w//2 < direita and topo <= y+h//2 < topo+m['height']):
            continue
        if x-esq >= largura+16:
            destino = x-largura-12
        elif direita-x-w >= largura+16:
            destino = x+w+12
        else:
            return False
        cv.moveWindow(TITULO, destino, topo+max(8,(m['height']-550)//2))
        return True
    return False


def observar(s, Piano, marcar):
    mensagem('A aguardar', 'Clica na barra do LDPlayer')
    cv.moveWindow(TITULO,25,65)
    try:
        cv.setWindowProperty(TITULO,cv.WND_PROP_TOPMOST,1)
    except cv.error:
        pass
    estado = 'aguardar'
    alvo = None
    ultima_area = None
    anterior = None
    nome = ''
    total = 0
    while not fechou(1 if estado=='captura' else 35):
        win = fg()
        if win != anterior:
            nome = processo(win) if win else ''
            anterior = win
        area = rect(win) if nome in EMULADORES else None
        if not area or (down(1) and estado != 'captura'):
            if estado not in ('aguardar','pausa'):
                mensagem('Em pausa', 'Volta a clicar no LDPlayer')
                print('Observação em pausa. Volta ao LDPlayer.',flush=True)
                estado = 'pausa'
            alvo = None
            continue
        x,y,w,h = area
        if h<=0 or not .40<w/h<.86 or w<240:
            if estado!='formato':
                mensagem('Ajusta a janela', 'Usa o LDPlayer na vertical')
                estado='formato'
            alvo = None
            continue
        agora = time.perf_counter()
        if alvo != (win,area):
            alvo = (win,area)
            desde = agora
            estado = 'ajustar'
            mensagem('A preparar', 'Mantem o LDPlayer visivel')
            continue
        if estado!='captura':
            if agora-desde<.35:
                continue
            if area != ultima_area:
                if not posicionar(area,s.monitors[1:]):
                    if estado!='espaco':
                        mensagem('Falta espaco', 'Move o LDPlayer para o lado')
                        estado='espaco'
                    continue
                ultima_area = area
            bot = Piano()
            instante = -1
            marca = None
            estado = 'captura'
            print('Captura iniciada. Sem cliques. Esc para fechar.',flush=True)
            continue
        frame = np.asarray(s.grab(dict(left=x,top=y,width=w,height=h)))
        if fg()!=win or rect(win)!=area:
            alvo = None
            continue
        caixas,ponto = bot.passo(frame,agora)
        if ponto:
            total += 1
            marca,instante = ponto,agora
        imagem = marcar(frame[:,:,:3].copy(),caixas,marca if agora-instante<.1 else None)
        cv.imshow(TITULO,cv.resize(imagem,(round(w*480/h),480)))
        time.sleep(.008)
    print('Sugestões de toque:',total)


def esperar_emulador():
    # O modo de cliques requer confirmação com o Shift esquerdo.
    alvo=None
    desde=0
    armado=False
    anterior=None
    nome=''
    while True:
        if down(27): return None
        time.sleep(.04)
        win=fg()
        area=rect(win) if win else None
        if win!=anterior:
            nome=processo(win) if win else ''
            anterior=win
        pos=p()
        if (not area or nome not in EMULADORES or down(1) or
                not getmouse(c.byref(pos)) or not pertence(win,pos.x,pos.y)):
            alvo=None
            armado=False
            continue
        if not down(0xA0):
            if armado and alvo==(win,area): return win,area
            alvo=None
            armado=False
            continue
        if alvo!=(win,area):
            alvo=(win,area)
            desde=time.perf_counter()
            armado=False
        elif time.perf_counter()-desde>=.65 and not armado:
            print('Solta o Shift esquerdo para continuar.',flush=True)
            armado=True


def executar(Piano,marcar):
    cv.setNumThreads(2)
    print('Piano | LDPlayer em modo vertical, com a janela toda visível.')
    print('Enter = observar sem clicar  |  Escreve JOGAR para permitir cliques reais.')
    ativo=input('Modo: ').strip().upper()=='JOGAR'
    print('À espera do Shift esquerdo. Cliques ainda desligados.' if ativo else 'Modo de observação. Não há cliques.')
    if ativo:
        print('Com o rato sobre o Piano em primeiro plano, mantém o Shift esquerdo 1 segundo e solta.')
    else:
        print('Clica na barra de título do LDPlayer. A imagem aparece automaticamente.')
    print('ESC para parar.')
    with mss.mss() as s:
        if not ativo:
            try:
                observar(s, Piano, marcar)
            finally:
                cv.destroyAllWindows()
            return
        resultado=esperar_emulador()
        if not resultado: return
        win,area=resultado
        left,top,w,h=area
        if not .40<w/h<.86 or w<240:
            print('Usa uma janela vertical sem maximizar, com pelo menos 240 px de largura.')
            return
        monitor=dict(left=left,top=top,width=w,height=h)
        bot=Piano()
        inicio=time.perf_counter()
        anterior=None
        vermelho=0
        total=0
        print('Cliques ativos. ESC para parar.',flush=True)
        print('Se vires Jogar, clica uma vez nesse botão.',flush=True)
        print('Em «Toca nas teclas», clica uma vez no círculo inferior e larga o rato.',flush=True)
        print('À espera das teclas brancas em movimento (até 90 segundos).',flush=True)
        # O emulador costuma tapar a consola. O som confirma que o Shift foi reconhecido.
        if hasattr(u, 'MessageBeep'):
            u.MessageBeep(0x40)
        while True:
            agora=time.perf_counter()
            if down(27) or fg()!=win or rect(win)!=area:
                print('Paragem por Esc, mudança de foco ou alteração da janela.')
                break
            if agora-inicio>90:
                print('Tempo esgotado. Cliques desligados.')
                break
            if anterior is not None and agora-anterior>1.6:
                print('Sem novos alvos. Cliques desligados.')
                break
            # Durante os dois cliques manuais não registar alvos nem tentar mover o rato.
            if anterior is None and down(1):
                time.sleep(.005)
                continue
            frame=np.asarray(s.grab(monitor))
            if anterior is not None:
                centro=frame[h//3:3*h//4:10,w//5:4*w//5:10]
                azul,verde,r,_=cv.split(centro)
                vermelho=((r.astype(int)>azul.astype(int)+15)&(verde<50)&(r>55)).mean()
                if vermelho>.25:
                    print('Fundo vermelho detetado. Paragem.')
                    break
            caixas,ponto=bot.passo(frame,agora)
            if ponto:
                x,y=ponto
                if time.perf_counter()-agora>.06:
                    print('Captura lenta. A parar por precaução.')
                    break
                if anterior is None and down(1):
                    bot=Piano()
                    continue
                if not tocar(win,area,left+x,top+y):
                    print('Toque cancelado. Verifica se a janela está desimpedida.')
                    break
                if anterior is None:
                    print('Primeira tecla detetada. Primeiro clique enviado.',flush=True)
                anterior=agora
                total+=1
                print(f'{total:3d}  {agora-inicio:5.2f}s   ({x}, {y})',flush=True)
            time.sleep(.005)
        print('Cliques enviados:',total)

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

def esperar_emulador(ativo):
    # Em observação basta deixar a janela do LDPlayer à frente. No modo
    # de cliques é preciso manter o Shift esquerdo e, depois, soltá-lo.
    alvo=None
    desde=0
    armado=False
    anterior=None
    while True:
        if down(27): return None
        if ativo: time.sleep(.04)
        elif cv.waitKey(40)==27: return None
        win=fg()
        area=rect(win) if win else None
        if not area or win!=anterior:
            nome=processo(win) if area else ''
            anterior=win if area else None
            if nome and nome not in EMULADORES:
                print('À espera do LDPlayer. Janela atual:',nome,flush=True)
        if not area or nome not in EMULADORES or down(1):
            alvo=None
            armado=False
            continue
        if ativo:
            pos=p()
            if not getmouse(c.byref(pos)) or not pertence(win,pos.x,pos.y):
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
        elif time.perf_counter()-desde>=.65:
            if not ativo: return win,area
            if not armado:
                print('Solta o Shift esquerdo para continuar.',flush=True)
                armado=True


def executar(Piano,marcar):
    cv.setNumThreads(2)
    print('Piano | LDPlayer em modo vertical, com a janela toda visível.')
    print('Enter = observar sem clicar  |  Escreve JOGAR para permitir cliques reais.')
    ativo=input('Modo: ').strip().upper()=='JOGAR'
    print('Cliques reais ativados. O rato vai mover-se.'.upper() if ativo else 'Modo de observação. Não há cliques.')
    if ativo:
        print('Com o rato sobre o Piano em primeiro plano, mantém o Shift esquerdo 1 segundo e solta.')
    else:
        print('Clica na barra de título do LDPlayer. A imagem aparece automaticamente.')
    print('ESC para parar.')
    if not ativo:
        cv.imshow('Observacao | sem cliques',np.zeros((480,270,3),np.uint8))
        cv.moveWindow('Observacao | sem cliques',25,65)
        print('Coloca a pré-visualização ao lado do emulador, sem o tapar.')
        cv.waitKey(60)
    with mss.mss() as s:
        resultado=esperar_emulador(ativo)
        if not resultado:
            if not ativo: cv.destroyAllWindows()
            return
        win,area=resultado
        left,top,w,h=area
        if not .40<w/h<.86 or w<240:
            print('Usa uma janela vertical sem maximizar, com pelo menos 240 px de largura.')
            return
        monitor=dict(left=left,top=top,width=w,height=h)
        bot=Piano()
        inicio=time.perf_counter()
        anterior=None
        ultima_marca=None
        vermelho=0
        total=0
        print('Cliques ativos. ESC para parar.' if ativo else 'Captura iniciada. Sem cliques. ESC para parar.',flush=True)
        while True:
            agora=time.perf_counter()
            if down(27) or fg()!=win or rect(win)!=area:
                print('Paragem por Esc, mudança de foco ou alteração da janela.')
                break
            if ativo and (agora-inicio>90 or (anterior is not None and agora-anterior>1.6)):
                print('Fim por tempo ou ausência de novos alvos.')
                break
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
                if ativo:
                    if time.perf_counter()-agora>.06:
                        print('Captura lenta. A parar por precaução.')
                        break
                    if not tocar(win,area,left+x,top+y):
                        print('Toque cancelado. Verifica se a janela está desimpedida.')
                        break
                anterior=agora
                ultima_marca=ponto
                total+=1
                print(f'{total:3d}  {agora-inicio:5.2f}s   ({x}, {y})',flush=True)
            if not ativo:
                preview=marcar(frame[:,:,:3].copy(),caixas,ultima_marca if anterior and agora-anterior<.1 else None)
                cv.imshow('Observacao | sem cliques',cv.resize(preview,(int(w*480/h),480)))
                if cv.waitKey(1)==27: break
            time.sleep(.005)
        if not ativo: cv.destroyAllWindows()
        print('Cliques enviados:' if ativo else 'Sugestões de toque:',total)

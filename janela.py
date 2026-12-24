"""Interação local com uma única janela do LDPlayer, em primeiro plano."""
import os
import subprocess
from android_piano import Ligacao, ErroADB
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

def caminho_processo(win):
    pid=wt.DWORD()
    getpid(win,c.byref(pid))
    handle=openp(0x1000,False,pid.value)
    if not handle: return ''
    try:
        n=wt.DWORD(2048)
        text=c.create_unicode_buffer(n.value)
        if namep(handle,0,text,c.byref(n)):
            return text.value
        return ''
    finally:
        close(handle)

def processo(win):
    return Path(caminho_processo(win)).name.lower()

def rect(win):
    r=wt.RECT()
    if not getrect(win,c.byref(r)): return None
    return r.left,r.top,r.right-r.left,r.bottom-r.top

def down(v):
    return bool(key(v)&0x8000)

def pertence(win,x,y):
    return ancestor(at(p(x,y)),2)==win

def tocar(win,area,x,y):
    def cancelar(motivo):
        print('Rato bloqueado.',motivo,flush=True)
        return False

    if fg()!=win or rect(win)!=area or down(27):
        return cancelar('Foco ou posição da janela alterados, ou Esc premido.')
    if down(1):
        return cancelar('O botão esquerdo ainda está premido.')
    if not pertence(win,x,y):
        return cancelar('O ponto detetado pertence a outra janela.')
    if not setmouse(x,y):
        return cancelar('O Windows recusou mover o cursor.')
    pos=p()
    if not getmouse(c.byref(pos)) or (pos.x,pos.y)!=(x,y):
        return cancelar('O ponteiro não chegou ao ponto pedido.')
    if (not pertence(win,x,y) or fg()!=win or rect(win)!=area or down(27) or down(1)):
        return cancelar('O estado da janela ou do rato mudou antes do clique.')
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


def posicionar(area, monitores, titulo=TITULO, largura=None):
    # Deixar espaço para o título e a moldura e evitar recapturar a própria janela.
    x,y,w,h = area
    largura = largura or max(300, round(480*w/h)) + 40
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
        cv.moveWindow(titulo, destino, topo+max(8,(m['height']-550)//2))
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


class Shift:
    """Só confirma uma pressão completa, seguida de libertação."""
    def __init__(self):
        self.desde = None

    def passo(self, premido, agora):
        if premido:
            if self.desde is None:
                self.desde = agora
            return 'soltar' if agora-self.desde >= .65 else 'manter'
        chegou = self.desde is not None and agora-self.desde >= .65
        self.desde = None
        return 'confirmado' if chegou else 'esperar'


class Painel:
    def __init__(self, teste=False, zig=False, on=False, dados=False):
        self.teste = teste
        jogo = 'Dice Roll' if dados else 'On Time' if on else 'Zig' if zig else 'Piano'
        self.jogo = jogo.upper()
        self.titulo = jogo + (' | Teste local ' if teste else ' | Estado ') + str(os.getpid())
        self.ultimo = None
        cv.namedWindow(self.titulo,cv.WINDOW_AUTOSIZE)
        self.mostrar('A preparar', 'Esc para fechar')
        cv.moveWindow(self.titulo,25,65)
        try:
            cv.setWindowProperty(self.titulo,cv.WND_PROP_TOPMOST,1)
        except cv.error:
            pass
        cv.waitKey(20)

    def mostrar(self, estado, detalhe, ok=False, y=None):
        chave = (estado,detalhe,ok,y)
        if chave == self.ultimo:
            return
        self.ultimo = chave
        img = np.full((500 if self.teste else 154,320,3),(57,8,27),np.uint8)
        cor = (160,232,92) if ok else (86,195,255)
        rotulo = 'TESTE LOCAL' if self.teste else self.jogo + '    /    LDPLAYER'
        cv.rectangle(img,(0,0),(319,5),cor,-1)
        for linha,txt,tam,tinta in [(33,rotulo,.46,(220,200,198)),
                (72,estado,.75,cor),(101,detalhe,.5,(245,235,238)),
                (136 if not self.teste else 478,'Esc para fechar',.43,(206,175,195))]:
            font = cv.FONT_HERSHEY_SIMPLEX
            tam = min(tam,288/max(1,cv.getTextSize(txt,font,1,1)[0][0]))
            cv.putText(img,txt,(15,linha),font,tam,tinta,1,cv.LINE_AA)
        if y is not None:
            cv.rectangle(img,(128,y),(191,y+103),(245,245,245),-1)
        cv.imshow(self.titulo,img)

    def parar(self, ms=1):
        if down(27) or (cv.pollKey() if ms == 0 else cv.waitKey(ms)) == 27:
            return True
        try:
            return cv.getWindowProperty(self.titulo,cv.WND_PROP_VISIBLE)<1
        except cv.error:
            return True

    def shift(self, estado):
        mensagens = {'esperar':('Shift esquerdo','Mantem premido por 1 segundo'),
                     'manter':('Shift detetado','Continua a pressionar'),
                     'soltar':('Solta o Shift','Agora larga a tecla')}
        if estado in mensagens:
            self.mostrar(*mensagens[estado])


def testar_rato(s, Piano, painel):
    """O único clique de teste é limitado ao alvo da própria janela."""
    procurar = func(u,'FindWindowW',hw,wt.LPCWSTR,wt.LPCWSTR)
    win = procurar(None,painel.titulo)
    pid = wt.DWORD()
    if not win or not getpid(win,c.byref(pid)) or pid.value!=os.getpid():
        print('Não consegui identificar a janela de teste. Sem cliques.')
        return
    recebido = False
    enviado = False
    y = 150
    def verificar(evento,x,linha,flags,param):
        nonlocal recebido
        if enviado and evento==cv.EVENT_LBUTTONDOWN and 128<=x<=191 and y<=linha<=y+103:
            recebido = True
    cv.setMouseCallback(painel.titulo,verificar)
    shift = Shift()
    while not painel.parar(20):
        if fg()!=win:
            shift = Shift()
            painel.mostrar('Ativa esta janela','Clica no titulo do teste')
            continue
        estado=shift.passo(down(0xA0),time.perf_counter())
        painel.shift(estado)
        if estado=='confirmado':
            break
    else:
        return
    bot=Piano()
    area=rect(win)
    inicio=time.perf_counter()
    motivo='Sem alvo. Mantem o teste visivel.'
    while True:
        t=time.perf_counter()
        if t-inicio>3:
            break
        if fg()!=win or rect(win)!=area or down(1):
            motivo='Janela movida ou rato ocupado.'
            break
        y=150+min(160,int((t-inicio)*100))
        painel.mostrar('A testar','Nao mexas no rato',y=y)
        if painel.parar(18):
            return
        if fg()!=win or rect(win)!=area:
            motivo='O teste perdeu o foco.'
            break
        x0,y0,w,h=cv.getWindowImageRect(painel.titulo)
        if w<100 or h<150 or not pertence(win,x0+w//2,y0+h//2):
            motivo='Janela de teste tapada.'
            break
        frame=np.asarray(s.grab(dict(left=x0,top=y0,width=w,height=h)))
        _,ponto=bot.passo(frame,time.perf_counter())
        if not ponto:
            continue
        px,py=ponto
        if not (134<=px*320/w<=185 and y+8<=py*500/h<=y+95):
            continue
        enviado=True
        if not tocar(win,area,x0+px,y0+py):
            motivo='Clique cancelado por seguranca.'
            break
        fim=time.perf_counter()+.75
        while not recebido and time.perf_counter()<fim:
            if painel.parar(10):
                return
        motivo='O clique nao chegou ao alvo.'
        break
    if recebido:
        painel.mostrar('TESTE OK','Shift, imagem e clique recebidos',True)
        print('TESTE OK. Clique recebido na janela de teste.')
    else:
        painel.mostrar('Teste incompleto',motivo)
        print('Teste incompleto.',motivo)
    while not painel.parar(40):
        pass


def esperar_emulador(painel,s,exigir_rato=True):
    # JOGAR já foi confirmado na consola. Evitar depender das teclas do emulador.
    desde=None
    anterior=None
    nome=''
    ultima_area=None
    while not painel.parar(25):
        win=fg()
        area=rect(win) if win else None
        if win!=anterior:
            nome=processo(win) if win else ''
            anterior=win
            desde=None
        if not area or nome not in EMULADORES:
            painel.mostrar('Abre o LDPlayer','Clica na barra do emulador')
            continue
        if area!=ultima_area:
            desde=None
            if area[3]<=0 or not .40<area[2]/area[3]<.86 or area[2]<240:
                painel.mostrar('Janela vertical','Ajusta o tamanho do LDPlayer')
                continue
            if not posicionar(area,s.monitors[1:],painel.titulo,360):
                painel.mostrar('Falta espaco','Move o emulador para o lado')
                continue
            ultima_area=area
        pos=p()
        if down(1) or (exigir_rato and (not getmouse(c.byref(pos)) or not pertence(win,pos.x,pos.y))):
            desde=None
            painel.mostrar('Rato fora do jogo','Poe o cursor sobre o Piano')
            continue
        agora=time.perf_counter()
        if desde is None:
            desde=agora
        if agora-desde>=1.0:
            return win,area
        painel.mostrar('A preparar','Espera pelo sinal verde')
    return None


def executar(Piano,marcar,modo=None):
    cv.setNumThreads(2)
    print('PlayUs | LDPlayer em modo vertical, com a janela toda visível.')
    print('DADOS = ADB  |  DADOS RAPIDO = ADB com menor espera  |  DADOS TESTE = sem toques')
    print('ON = 7 s  |  ON AUTO = compensação experimental  |  ON TESTE = sem toques')
    print('ZIG = toques Android no Zig  |  ZIG TESTE = sugestões sem tocar')
    print('ZIG STATS = últimas cinco sessões guardadas neste PC')
    print('PIANO')
    print('Enter = observar  |  TESTE = um clique na janela de teste  |  JOGAR = cliques no LDPlayer')
    print('VERIFICAR = testar ADB sem tocar  |  ADB = toques Android sem mover o rato')
    if modo is None:
        modo=input('Modo: ').strip().upper()
    else:
        print('Modo:', modo)
    if modo=='ZIG STATS':
        from zig_stats import historico
        historico()
        return
    if modo=='TESTE':
        print('Mantém o Shift esquerdo na janela de teste. Solta-o quando indicado. Não mexas no rato.')
        try:
            with mss.mss() as s:
                testar_rato(s,Piano,Painel(teste=True))
        finally:
            cv.destroyAllWindows()
        return
    opcoes_on = None
    if modo.startswith('ON'):
        from ontime import opcoes
        try:
            opcoes_on = opcoes(modo)
        except ValueError as erro:
            print(erro)
            return
    if modo == 'DADOS RÁPIDO':
        modo = 'DADOS RAPIDO'
    dados = modo in ('DADOS', 'DADOS RAPIDO', 'DADOS TESTE')
    if modo.startswith('DADOS') and not dados:
        print('Usa DADOS, DADOS RAPIDO ou DADOS TESTE. Nenhum toque enviado.')
        return
    if dados or opcoes_on or modo in ('VERIFICAR','ADB','ZIG','ZIG TESTE'):
        zig = modo in ('ZIG','ZIG TESTE')
        jogo = 'Dice Roll' if dados else 'On Time' if opcoes_on else 'Zig' if zig else 'Piano'
        print(f'Deixa o {jogo} nas instruções e clica na barra de título do LDPlayer.')
        if modo in ('VERIFICAR','ZIG TESTE','ON TESTE','DADOS TESTE'):
            print('Sem toques.')
        else:
            print('Espera pelo painel verde antes de jogar.')
        try:
            with mss.mss() as s:
                if dados:
                    usar_android(s,Piano,Painel(dados=True),False,modo_dados=modo)
                elif opcoes_on:
                    usar_android(s,Piano,Painel(on=True),False,opcoes_on=opcoes_on)
                elif zig:
                    usar_android(s,Piano,Painel(zig=True),False,modo)
                else:
                    usar_android(s,Piano,Painel(),modo=='VERIFICAR')
        except (ErroADB,OSError,subprocess.TimeoutExpired,cv.error) as erro:
            print('ADB interrompido.',erro,flush=True)
            print('O programa não muda para o rato. Vê o diagnóstico acima.')
        finally:
            cv.destroyAllWindows()
        return
    ativo=modo=='JOGAR'
    print('À espera do LDPlayer. Cliques ainda desligados.' if ativo else 'Modo de observação. Não há cliques.')
    if ativo:
        print('Clica na barra do LDPlayer. Coloca o ponteiro no Piano sem clicar e espera pelo painel verde.')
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
        try:
            jogar(s,Piano,Painel())
        finally:
            cv.destroyAllWindows()


def usar_android(s,Piano,painel,verificar,modo_zig=None,opcoes_on=None,modo_dados=None):
    resultado=esperar_emulador(painel,s,exigir_rato=False)
    if not resultado: return
    win,area=resultado
    pid=wt.DWORD()
    getpid(win,c.byref(pid))
    exe=Path(caminho_processo(win))
    if not exe.is_absolute() or exe.name.lower() not in EMULADORES:
        raise ErroADB('Não consegui localizar a pasta do LDPlayer.')
    x,y,w,h=area
    def capturar():
        if fg()!=win or rect(win)!=area or down(27):
            raise ErroADB('Mudou a janela ativa ou foi pedido o fim da captura.')
        return np.asarray(s.grab(dict(left=x,top=y,width=w,height=h)))
    painel.mostrar('A verificar ADB','Deixa o jogo parado')
    if painel.parar(20): return
    ligacao=Ligacao(exe.parent,win,pid.value)
    try:
        ligacao.verificar(capturar)
        if painel.parar(5) or fg()!=win or rect(win)!=area:
            return
        if verificar:
            print('ADB OK. Android, PlayUs e coordenadas verificados. Nenhum toque enviado.',flush=True)
            painel.mostrar('ADB OK','Sem toques. Esc para sair.',True)
            while not painel.parar(40): pass
            return
        if modo_dados:
            partida_dados(s, painel, win, area, ligacao, modo_dados)
            return
        if opcoes_on:
            partida_on(s,painel,win,area,ligacao,*opcoes_on)
            return
        if modo_zig:
            partida_zig(s,painel,win,area,ligacao,modo_zig=='ZIG')
            return
        partida(s,Piano,painel,win,area,ligacao)
    finally:
        ligacao.fechar()


def jogar(s,Piano,painel):
    resultado=esperar_emulador(painel,s)
    if resultado:
        partida(s,Piano,painel,*resultado)


def partida(s,Piano,painel,win,area,ligacao=None):
    left,top,w,h=area
    if not .40<w/h<.86 or w<240:
        print('Usa uma janela vertical sem maximizar, com pelo menos 240 px de largura.')
        return
    monitor=dict(left=left,top=top,width=w,height=h)
    bot=Piano(android=True) if ligacao else Piano()
    inicio=time.perf_counter()
    anterior=None
    confirmado=False
    total=0
    tempos_adb=[]
    ultimo_alvo=None
    ultima_deteccao=None
    print('LDPlayer detetado. A verificar a captura.',flush=True)
    while True:
        agora=time.perf_counter()
        if painel.parar() or fg()!=win or rect(win)!=area:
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
        if not confirmado:
            centro=frame[h//4:3*h//4:10,w//5:4*w//5:10,:3]
            if centro.max()<45 or centro.std()<3:
                painel.mostrar('Sem imagem','Nao inicies a partida')
                time.sleep(.04)
                continue
            confirmado=True
            estado='ADB ATIVO' if ligacao else 'CLIQUES ATIVOS'
            painel.mostrar(estado,'A aguardar teclas em movimento',True)
            print(estado+'. ESC para parar.',flush=True)
            print('Se vires Jogar, clica uma vez nesse botão.',flush=True)
            print('Em «Toca nas teclas», clica uma vez no círculo inferior e larga o rato.',flush=True)
            print('À espera das teclas brancas em movimento (até 90 segundos).',flush=True)
            if hasattr(u, 'MessageBeep'):
                u.MessageBeep(0x40)
        if anterior is not None:
            centro=frame[h//3:3*h//4:10,w//5:4*w//5:10]
            azul,verde,r,_=cv.split(centro)
            vermelho=((r.astype(int)>azul.astype(int)+15)&(verde<50)&(r>55)).mean()
            if vermelho>.25:
                print('Fundo vermelho detetado. Paragem.')
                break
        caixas,ponto=bot.passo(frame,agora)
        if ligacao and caixas:
            ultima_deteccao=agora
        if ponto:
            x,y=ponto
            if time.perf_counter()-agora>.06:
                print('Captura lenta. A parar por precaução.')
                break
            if anterior is None and down(1):
                bot=Piano(android=True) if ligacao else Piano()
                continue
            if ligacao:
                if down(27) or fg()!=win or rect(win)!=area or down(1):
                    print('ADB parado antes do toque. A janela ou o estado do rato mudou.')
                    break
                alvo=next(c for c in caixas if c[0]<=x<c[0]+c[2] and c[1]<=y<c[1]+c[3])
                captura_ms=(time.perf_counter()-agora)*1000
                atraso=ligacao.tocar(x,y)
                tempos_adb.append(atraso)
                ultimo_alvo=(alvo,captura_ms)
            elif not tocar(win,area,left+x,top+y):
                break
            if anterior is None:
                painel.mostrar('A JOGAR','Primeiro clique enviado',True)
                print('Primeira tecla detetada. Primeiro clique enviado.',flush=True)
            anterior=agora
            total+=1
            detalhe=f'  ADB {atraso:.0f} ms' if ligacao else ''
            print(f'{total:3d}  {agora-inicio:5.2f}s   ({x}, {y}){detalhe}',flush=True)
        time.sleep(.005)
    print('Comandos de toque ADB concluídos:' if ligacao else 'Cliques enviados:',total)

    if tempos_adb:
        (_,_,largura,altura),captura_ms=ultimo_alvo
        print(f'Último alvo {largura} x {altura} px | captura e decisão {captura_ms:.0f} ms | '
              f'resposta ADB {tempos_adb[-1]:.0f} ms')
        print(f'ADB mediana {np.median(tempos_adb):.0f} ms | máximo {max(tempos_adb):.0f} ms | '
              f'última deteção de retângulo {(ultima_deteccao-anterior)*1000:.0f} ms após a última decisão')


def partida_zig(s, painel, win, area, ligacao, ativo):
    from zig import Zig, FAIXA
    from zig_stats import TemposZig, guardar, mostrar, referencia
    mapa = ligacao.mapa
    x, y, _, _ = area
    inicio, fim = (round(mapa.altura*p) for p in FAIXA)
    monitor = dict(left=x+mapa.x, top=y+mapa.y+inicio,
                   width=mapa.largura, height=fim-inicio)
    # O Zig aceita toques em qualquer ponto. Usar sempre o interior do jogo.
    alvo = (mapa.x + mapa.largura//2, mapa.y + round(.76*mapa.altura))
    base = referencia() if ativo else None
    if base is not None:
        print(f'Zig | referência local de viragem {base*1000:.1f} ms', flush=True)
    elif ativo:
        print('Zig | adaptação apenas à partida atual.', flush=True)
    bot = Zig(base)
    titulo = 'ZIG ATIVO' if ativo else 'ZIG SEM TOQUES'
    painel.mostrar(titulo, 'Clica em Jogar no modo treino', True)
    print(titulo + ' | Inicia o treino manualmente. Esc para parar.', flush=True)
    inicio = time.perf_counter()
    tempos = TemposZig()
    visto = False
    ultimo = None
    while time.perf_counter()-inicio < 120:
        if painel.parar(0) or fg()!=win or rect(win)!=area:
            bot.fim = 'Esc, painel fechado ou janela alterada.'
            break
        if down(1) and ativo and bot.total:
            bot.fim = 'Interrompido por clique manual.'
            break
        agora = time.perf_counter()
        frame = np.asarray(s.grab(monitor))
        if ativo and not bot.total and down(1):
            bot = Zig(base)
            time.sleep(.005)
            continue
        antes = bot.viragens
        tocar_agora = bot.passo(frame, agora)
        if ativo and bot.viragens > antes:
            tempos.inversao(time.perf_counter())
        if bot.fim:
            break
        if bot.sentido and not visto:
            painel.mostrar(titulo, 'A seguir a bola', True)
            visto = True
        if tocar_agora:
            ms = (time.perf_counter()-agora)*1000
            if ativo:
                if down(27) or down(1) or fg()!=win or rect(win)!=area or ms > 45:
                    bot.fim = 'Toque cancelado por captura lenta, tecla ou janela alterada.'
                    break
                envio = time.perf_counter()
                resposta = ligacao.tocar(*alvo)
                tempos.enviado(envio, ms, resposta)
            # Evitar bloquear o ciclo a escrever no terminal após cada toque.
            estado = f'ADB {resposta:.0f} ms' if ativo else 'sugestão'
            ultimo = f'{bot.total:3d} | {bot.dados} | captura e cálculo {ms:.0f} ms | {estado}'
            if not ativo or bot.total == 1 or bot.total % 25 == 0:
                print(ultimo, flush=True)
        else:
            time.sleep(.001 if visto else .006)
    motivo = bot.fim or 'Tempo esgotado.'
    if ativo and tempos.adb:
        if ultimo and bot.total > 1 and bot.total % 25:
            print(ultimo)
        resumo = tempos.resumo(motivo, bot.acima_75)
        mostrar(resumo)
        try:
            guardar(resumo)
        except OSError as erro:
            print('Não consegui guardar o resumo do Zig.', erro)
    else:
        print(motivo)
        print(f'Zig | {bot.total} decisões | 0 comandos ADB | {bot.viragens} inversões observadas')


def partida_on(s, painel, win, area, ligacao, ativo, ajuste):
    from ontime import ronda
    mapa = ligacao.mapa
    monitor = dict(left=area[0]+mapa.x, top=area[1]+mapa.y,
                   width=mapa.largura, height=mapa.altura)

    def capturar():
        return np.asarray(s.grab(monitor))

    def interromper(contando):
        return (down(27) or fg()!=win or rect(win)!=area or
                (contando and down(1)) or painel.parar(0))

    def tocar(x, y):
        return ligacao.tocar(mapa.x+x, mapa.y+y)

    def avisar():
        painel.mostrar('A contar 7 s' if ativo else 'A simular 7 s',
                       'Nao cliques. Esc cancela.', True)

    titulo = 'ON ATIVO' if ativo else 'ON SEM TOQUES'
    painel.mostrar(titulo, 'Clica so em Jogar e larga o rato', True)
    detalhe = 'automático experimental' if ajuste is None else f'{ajuste:+.3f} ms'
    print(f'{titulo} | Ajuste {detalhe} | Clica só em Jogar. Não toques no círculo.', flush=True)
    print(ronda(capturar, interromper, tocar if ativo else None, avisar, ajuste), flush=True)


def partida_dados(s, painel, win, area, ligacao, modo):
    from dados import Sessao, ler, mostrar, enviar, RespostaInterrompida

    m = ligacao.mapa
    if m.largura < 340:
        raise ErroADB('Aumenta a largura da imagem do LDPlayer para pelo menos 340 px.')
    x, y, _, _ = area
    monitor = dict(left=x+m.x, top=y+m.y, width=m.largura, height=m.altura)

    def capturar():
        return np.asarray(s.grab(monitor))

    def verificar():
        if painel.parar(0) or fg() != win or rect(win) != area:
            raise RespostaInterrompida('Esc, painel fechado ou janela alterada.')

    def vigiar():
        verificar()
        if down(1):
            raise RespostaInterrompida('Clique manual durante a resposta.')

    def tocar(px, py):
        if not pertence(win, x+m.x+px, y+m.y+py):
            raise RespostaInterrompida('Teclado tapado por outra janela.')
        return ligacao.tocar(m.x+px, m.y+py)

    rapido = modo == 'DADOS RAPIDO'
    ativo = modo in ('DADOS', 'DADOS RAPIDO')
    titulo = 'DADOS RAPIDO ATIVO' if rapido else 'DADOS ATIVO' if ativo else 'DADOS TESTE'
    acao = 'larga o rato' if ativo else 'introduz tu as respostas'
    painel.mostrar(titulo, 'Clica em Jogar no treino', True)
    print(f'{titulo} | Clica em Jogar no treino e {acao}. Esc para parar.', flush=True)
    estado = Sessao(rapido=rapido)
    fim = time.perf_counter() + 75
    try:
        while time.perf_counter() < fim:
            verificar()
            t = time.perf_counter()
            r = estado.passo(ler(capturar()), t)
            if rapido and estado.anterior is not None and estado.n == 1:
                # A validação Android ocupa parte do intervalo entre leituras.
                # Uma alteração de faces ou uma interrupção reinicia a sequência.
                vigiar()
                ligacao.verificar_app()
                vigiar()
                # Uma consulta lenta não deve provocar consultas em ciclo.
                estado.ultima = time.perf_counter()
                continue
            if r:
                if ativo:
                    vigiar()
                    if not rapido:
                        ligacao.verificar_app()
                    tempos = enviar(r, capturar, tocar, vigiar, rapido=rapido)
                    ms = (time.perf_counter() - estado.inicio) * 1000
                print(mostrar(r), flush=True)
                painel.mostrar(f'{titulo}   |   Soma {r.resposta}',
                               f'Ronda {r.numero}/3     ' + ' + '.join(map(str, r.dados)), True)
                if ativo:
                    adb = ' e '.join(f'{valor:.1f}' for valor in tempos)
                    print(f'Da primeira leitura ao fim do envio {ms:.1f} ms | ADB {adb} ms', flush=True)
                if r.numero == 3:
                    print('3/3 rondas lidas. ' + ('Confirma o resultado no jogo.' if ativo
                                                else 'Nenhum toque enviado.'), flush=True)
                    # Manter a soma à vista enquanto o utilizador responde em modo de teste.
                    final = time.perf_counter() + (1 if ativo else 6)
                    while time.perf_counter() < final and not painel.parar(30):
                        pass
                    return
            time.sleep(.001 if rapido else .006)
        print(f'Tempo esgotado. Rondas lidas: {estado.proxima-1}/3.')
    except RespostaInterrompida as erro:
        print('Dice Roll interrompido.', erro, flush=True)

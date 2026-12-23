"""Resumos locais do Zig. Sem imagens ou identificadores do dispositivo."""
import csv
from collections import deque
from datetime import datetime
from pathlib import Path
from statistics import median

import numpy as np


FICHEIRO = Path(__file__).with_name('zig_sessoes.csv')
SERIES = ('captura', 'adb', 'viragem')
CAMPOS = ('data', 'comandos', 'confirmados', 'previsao_acima_75', 'fim') + tuple(
    f'{serie}_{estatistica}_ms' for serie in SERIES for estatistica in ('mediana', 'p95', 'max')
)


class TemposZig:
    def __init__(self):
        self.captura = []
        self.adb = []
        self.viragem = []
        self.envio = None

    def enviado(self, instante, captura_ms, adb_ms):
        self.envio = instante
        self.captura.append(captura_ms)
        self.adb.append(adb_ms)

    def inversao(self, agora):
        if self.envio is not None:
            self.viragem.append((agora - self.envio)*1000)
            self.envio = None

    def resumo(self, fim, acima):
        linha = dict(data=datetime.now().isoformat(timespec='seconds'),
                     comandos=len(self.adb), confirmados=len(self.viragem),
                     previsao_acima_75=acima, fim=fim)
        for nome in SERIES:
            dados = getattr(self, nome)
            if dados:
                valores = median(dados), np.percentile(dados, 95), max(dados)
                for k, valor in zip(('mediana', 'p95', 'max'), valores):
                    linha[f'{nome}_{k}_ms'] = f'{valor:.1f}'
        return linha


def mostrar(linha):
    print(f"Zig | {linha['data']} | {linha['comandos']} comandos | "
          f"{linha['confirmados']} inversões após envio | "
          f"{linha['previsao_acima_75']} previsões acima de 75 ms")
    for nome, rotulo in zip(SERIES, ('Captura e cálculo', 'Resposta ADB', 'Envio até detetar viragem')):
        if linha.get(nome+'_mediana_ms'):
            print(f"{rotulo} | mediana {linha[nome+'_mediana_ms']} ms | "
                  f"P95 {linha[nome+'_p95_ms']} ms | máximo {linha[nome+'_max_ms']} ms")
    print(f"Paragem | {linha['fim']}")


def guardar(linha, caminho=FICHEIRO):
    with caminho.open('a', encoding='utf-8', newline='') as f:
        csv_out = csv.DictWriter(f, fieldnames=CAMPOS, delimiter=';')
        if not f.tell():
            csv_out.writeheader()
        csv_out.writerow(linha)


def referencia(caminho=FICHEIRO):
    """Mediana das medianas de sessões longas, recentes e consistentes."""
    try:
        with caminho.open(encoding='utf-8', newline='') as f:
            leitor = csv.DictReader(f, delimiter=';')
            if leitor.fieldnames != list(CAMPOS):
                return None
            linhas = deque(leitor, maxlen=5)
    except (OSError, UnicodeError, csv.Error):
        return None
    amostras = []
    for linha in linhas:
        try:
            n = int(linha['comandos'])
            ok = int(linha['confirmados'])
            ms = float(linha['viragem_mediana_ms'])
            p95 = float(linha['viragem_p95_ms'])
        except (ValueError, TypeError, KeyError):
            continue
        if n >= 50 and .95*n <= ok <= n and 40 <= ms <= 110 and ms <= p95 <= ms+45:
            amostras.append(ms)
    if len(amostras) < 2 or max(amostras)-min(amostras) > 20:
        return None
    return median(amostras)/1000


def historico(caminho=FICHEIRO):
    if not caminho.is_file():
        print('Ainda não há sessões de Zig guardadas neste PC.')
        return
    try:
        with caminho.open(encoding='utf-8', newline='') as f:
            leitor = csv.DictReader(f, delimiter=';')
            if leitor.fieldnames != list(CAMPOS):
                print('Cabeçalho do histórico inválido.')
                return
            ultimas = deque(leitor, maxlen=5)
        for linha in ultimas:
            mostrar(linha)
    except (OSError, UnicodeError, csv.Error) as erro:
        print('Não consegui ler o histórico do Zig.', erro)

# PlayUs · Piano, Zig, On Time! e Dice Roll

Ferramenta experimental para Windows e LDPlayer. Requer Python 3.11 a 3.13 de 64 bits.
O menu permite escolher Piano, Zig, On Time! ou Dice Roll. Premir Enter sem escrever nada abre a observação do Piano. A contagem de sugestões ou comandos pode diferir da pontuação.

## Dice Roll · três rondas

1. Abre o Dice Roll em **Modo treino**. Deixa **Jogar** visível na janela vertical do LDPlayer, com pelo menos 340 px de largura de imagem e espaço para o painel ao lado.
2. Abre **Iniciar.cmd** e escreve **DADOS TESTE**. Clica na barra de título do emulador e espera pelo painel verde. Ambos os modos usam a ligação ADB local para confirmar o PlayUs e calibrar a janela.
3. Clica em **Jogar**. Se aparecer uma instrução para começar, confirma-a. Em **DADOS TESTE**, lê as somas no painel e introduz tu os números para avançar nas três rondas. O programa não envia toques. Iniciar uma partida fora do treino pode consumir uma tentativa.
4. Para responder automaticamente onde for permitido, volta às instruções e escolhe **DADOS**. Quando vires **DADOS ATIVO**, inicia o treino e deixa o teclado numérico para o programa. Mantém o LDPlayer em primeiro plano. **Esc** interrompe os envios seguintes.
5. Cada execução trata até três rondas durante 75 segundos. O programa não inicia outra partida nem confirma o resultado.

Podes arrancar diretamente no PowerShell com `.\Iniciar.cmd DADOS TESTE` ou `.\Iniciar.cmd DADOS`. Para analisar um MP4 sem emulador, usa `.\Iniciar.cmd DADOS TESTE "C:\Videos\treino.mp4"`. Os tempos indicam a posição no vídeo.

### Modo rápido

Usa `.\Iniciar.cmd DADOS RAPIDO` ou escreve **DADOS RAPIDO** no menu. Espera por **DADOS RAPIDO ATIVO** antes de iniciar o treino. Este modo envia toques reais e pode ser mais sensível à animação dos dados. Para voltar ao ritmo anterior, usa **DADOS**.

O programa procura quatro faces alinhadas, conta as pintas e calcula a soma entre 4 e 24. Em **DADOS** e **DADOS TESTE**, aguarda pelo menos 46 ms e três leituras iguais. Em **DADOS RAPIDO**, verifica o PlayUs na primeira leitura, exige uma segunda leitura igual passados pelo menos 20 ms e volta a ler o ecrã imediatamente antes de enviar o primeiro toque. O terminal mede o tempo desde o início da primeira captura da sequência estável até à resposta do último comando ADB da ronda. O cronómetro do jogo pode dar outro valor.

Todos os modos exigem uma marca de ronda válida, o campo vazio e as nove teclas de 1 a 9. A combinação pode repetir-se entre rondas. Antes do segundo algarismo, confirma que apareceu conteúdo no campo e que a tecla 0 ficou ativa. Se perder a confirmação, para sem repetir o toque. O tempo ADB mede a resposta ao comando, não a aceitação pelo jogo.

## On Time! · 7 segundos

1. Deixa o On Time! nas instruções com **Jogar** visível e o LDPlayer em modo vertical. Usa a ligação ADB local, com o root desligado.
2. Executa **Iniciar.cmd** e escreve **ON** para enviar os dois toques. **ON TESTE** reconhece o início e simula o intervalo sem tocar. O clique manual em **Jogar** pode consumir uma tentativa, por isso usa o treino se estiver disponível.
3. Carrega em Enter, clica na barra de título do LDPlayer e espera por **ON ATIVO** ou **ON SEM TOQUES**. Clica uma vez em **Jogar** e larga o rato. Deixa o círculo cinzento para o programa.
4. Mantém o LDPlayer em primeiro plano. Esc, mudar de janela ou clicar durante a contagem cancela o segundo toque. Um toque enviado não pode ser anulado. O programa trata uma ronda por execução e não aceita resultados nem inicia outra ronda.
5. O programa procura o círculo e o anel no ecrã de início. Em **ON**, confirma a progressão do arco verde antes de enviar o segundo toque. Se não o reconhecer, interrompe a execução. Alterações de cor ou enquadramento podem afetar a deteção.

O terminal mostra o intervalo entre chamadas no PC. O resultado exato no jogo inclui a diferença entre os atrasos dos dois toques. O tempo de resposta ADB inclui também o regresso da resposta ao PC. Um intervalo de 7 segundos no PC não garante 7 segundos no jogo.

Começa sem ajuste. Se vários treinos mostrarem um desvio consistente, podes escrever **ON +2,4** para atrasar a paragem 2,4 ms ou **ON -2,4** para a adiantar. O limite é de 250 ms em cada sentido. Usa o resultado exato para determinar o sinal. O erro absoluto, sozinho, não indica se paraste cedo ou tarde.

### Compensação experimental

**ON AUTO** mede a posição da ponta do arco verde durante o último quarto da contagem. Compara o tempo visível com o relógio do PC em várias imagens. A leitura inclui o atraso de apresentação da imagem no emulador. Usa uma referência provisória de 75 ms inspirada nos tempos de reação observados no Zig. Esta referência pode ser diferente no On Time.

Se a mediana do atraso visível ultrapassar 90 ms e as amostras forem consistentes, o programa atrasa a paragem pelo excesso acima dos 75 ms, até 250 ms. Quando a leitura é inconclusiva, mantém os 7 segundos. Em qualquer modo com toques, a progressão do anel continua a ser necessária para enviar o segundo toque.

**ON** e os ajustes manuais mostram as mesmas medições sem compensação automática. Por exemplo, **ON +140** envia o segundo comando 7,140 s depois do primeiro. Usa um ajuste fixo apenas se o erro se repetir no mesmo sentido em treino. Não combines um ajuste manual com ON AUTO.

## Zig no modo treino

1. Abre o PlayUs no LDPlayer vertical, entra no treino do Zig e deixa o jogo nas instruções com **Jogar** visível. Mantém a janela toda visível. Usa apenas a depuração ADB local, com o root desligado.
2. Executa **Iniciar.cmd**. Escreve **ZIG** para permitir toques ou **ZIG TESTE** para veres as sugestões no terminal enquanto jogas manualmente. Os dois modos verificam a ligação ADB e alinham as coordenadas.
3. Carrega em Enter, clica na barra de título do LDPlayer e espera por **ZIG ATIVO** ou **ZIG SEM TOQUES**. Clica em **Jogar** e confirma o início se o jogo o pedir. Em **ZIG**, deixa o bot controlar as viragens assim que a bola se mover. Não é preciso Shift.
4. Esc fecha a sessão. Mudar o foco, mover a janela, perder a bola em movimento ou não observar uma inversão após um toque interrompe a execução. Um comando em curso pode terminar. O programa não inicia outra partida.
5. O terminal indica distância à borda, velocidade, previsão da latência, tempo de captura e cálculo, e tempo de resposta ADB. Para repetir, volta às instruções e executa **Iniciar.cmd** outra vez.

### Comparar treinos do Zig

Em **ZIG**, o terminal mostra o primeiro toque, depois um em cada 25 e o último. No final, cada sessão com comandos concluídos guarda um resumo no ficheiro local `zig_sessoes.csv`, ignorado pelo Git. Para rever as últimas cinco sessões, executa **Iniciar.cmd** e escreve **ZIG STATS**. Este comando funciona sem o LDPlayer. **ZIG TESTE** fica fora do histórico.

Para comparar sessões, mantém a mesma janela e os mesmos FPS. Regista a pontuação do jogo à parte. O programa mede três intervalos em milissegundos.

- **Captura e cálculo** mede o tempo desde o pedido de imagem até à decisão de tocar.
- **Resposta ADB** mede a duração do comando, incluindo a resposta.
- **Envio até detetar viragem** mede o tempo desde o envio até o programa observar movimento no sentido oposto. Inclui os atrasos do emulador e da captura. Um toque sem inversão observada fica fora desta estatística.

A mediana mostra o tempo típico. O P95 ajuda a ver os atrasos que ocorrem nos 5% de casos mais lentos. Os três intervalos sobrepõem-se parcialmente. Não os somes nem apliques estes valores diretamente ao On Time.

Se pelo menos quatro das últimas cinco estimativas de atraso ultrapassarem 75 ms, a previsão pode subir até 100 ms. Quando quatro das cinco voltam a ficar em 75 ms ou menos, o limite regressa aos 75 ms. A estimativa usa a mediana recente para reduzir o efeito de um pico isolado. O programa exclui estimativas superiores a 150 ms do ajuste, mas inclui as medições brutas no resumo.

Em **ZIG**, o programa procura uma referência de arranque nas últimas cinco sessões locais. Considera sessões com pelo menos 50 comandos, 95% de inversões confirmadas, mediana de 40 a 110 ms e P95 até 45 ms acima da mediana. Se encontrar pelo menos duas sessões válidas e as medianas não divergirem mais de 20 ms, mostra a mediana dessas medianas antes de jogar. Caso contrário, usa apenas a partida atual.

Nas primeiras viragens, a previsão combina essa referência com as imagens da partida. Após cinco medições válidas, o histórico pesa 25% quando a diferença é inferior a 20 ms. Fora dessa margem, prevalecem as medições atuais. Em curvas rápidas, a antecipação pode aumentar ligeiramente quando o atraso persiste. Cada toque continua a exigir uma borda detetada e a confirmação da viragem anterior.

O Zig analisa uma faixa da imagem. Localiza uma bola preta sobre a pista amarela e procura a borda na direção do movimento. Usa a velocidade e o tempo até à inversão visível para antecipar o toque. Não precisa de uma sequência de curvas guardada. A projeção foi estimada a partir de uma gravação. Alterações nas cores, na perspetiva ou no enquadramento, curvas fora do ecrã e atrasos do emulador podem causar falhas. Testa primeiro em treino e usa apenas onde a automatização for permitida.

Os modos **ADB** e **JOGAR** e os MP4 arrastados diretamente para **Iniciar.cmd** continuam a usar o Piano.

## Abrir o Piano

1. Deixa o Piano aberto nas instruções, numa janela vertical visível sem maximizar.
2. Abre **Iniciar.cmd**. No primeiro arranque, o programa cria um ambiente Python local em .venv e instala OpenCV, MSS e NumPy pelo pip.
3. Carrega em **Enter** para observar sem clicar. A pré-visualização tenta posicionar-se ao lado do emulador. Se faltar espaço, arrasta o LDPlayer para um dos lados do ecrã.
4. Clica na barra de título do LDPlayer e espera cerca de um segundo. A captura começa automaticamente. O F8 pertence ao gravador do LDPlayer.
5. Em observação, a captura fica em pausa quando mudas de aplicação. Clica de novo na barra do LDPlayer para retomar. Podes mover a janela. **Esc** ou o **X** da pré-visualização terminam a observação.

Para analisar um vídeo vertical, arrasta o MP4 para Iniciar.cmd. O programa escreve um novo MP4 anotado, sem som, junto ao original. Os retângulos laranja marcam teclas candidatas. Os pontos verdes assinalam sugestões de toque. A captura ao vivo não grava imagens em disco.

## Testar antes de jogar

1. Mantém o LDPlayer minimizado ou fechado. Abre **Iniciar.cmd**, escreve **TESTE** e carrega em Enter.
2. Na janela **Teste local**, mantém o **Shift esquerdo** premido até aparecer **Solta o Shift**. Solta e deixa o rato livre. Se a janela pedir foco, clica na barra de título dela antes de usar o Shift.
3. O programa tenta detetar um retângulo branco em movimento e enviar um único clique dentro da sua própria janela. Só mostra **TESTE OK** se essa janela receber o clique no alvo. **Esc** fecha o teste.

O teste verifica o teclado, a captura, a deteção e o envio de um clique no Windows. A aceitação de cliques pelo LDPlayer e a velocidade do jogo precisam de validação à parte.

## Toques no Android sem mover o rato

O modo **ADB** é experimental. Usa-o apenas se for permitido. A aplicação no Android pode ignorar um comando e uma tentativa pode ser perdida. Mantém o LDPlayer em primeiro plano.

1. Nas definições do LDPlayer, em **Outras** ou **Other**, escolhe apenas a ligação local em **ADB debugging**. Deixa o root desligado. Guarda e reinicia o emulador se alteraste a definição. Desliga a depuração quando terminares se já não precisares dela.
2. Deixa o Piano na página de instruções ou em «Toca nas teclas», sem iniciar a partida. Abre **Iniciar.cmd**, escreve **VERIFICAR**, carrega em Enter e clica na barra de título do LDPlayer. Não precisas do Shift.
3. **ADB OK** confirma a instância, a aplicação em primeiro plano, o alinhamento das imagens e a disponibilidade do comando de entrada. Este teste não toca no ecrã nem confirma a aceitação de um toque pelo jogo. Carrega em Esc para sair.
4. Para jogar, abre novamente **Iniciar.cmd**, escreve **ADB**, carrega em Enter e volta à barra do LDPlayer. Espera por **ADB ATIVO**. Se estiveres nas instruções, clica em **Jogar**. Quando vires «Toca nas teclas», clica uma vez no círculo inferior e larga o rato. A deteção de teclas em movimento inicia os toques.
5. Esc ou perda de foco interrompem a sessão. O programa pode terminar um comando em curso. Nunca muda automaticamente para o modo de rato.

O programa usa os executáveis do LDPlayer para identificar a instância selecionada, confirmar que o PlayUs está aberto e obter uma captura do Android. Compara-a com a imagem do Windows para excluir as barras do emulador. Não grava as imagens em disco. A janela tem de ficar destapada e imóvel. Se surgir um erro, consulta a mensagem no terminal antes de jogar.

No modo ADB, o programa espera que a maior parte da tecla esteja visível e acompanha a margem inferior para distinguir teclas sucessivas na mesma coluna. Isto pode atrasar o primeiro toque em cada tecla. No fim, o terminal mostra o tamanho do último alvo e os tempos de captura e resposta. O número de comandos concluídos é independente da pontuação atribuída pelo jogo.

### Se a ligação ADB falhar

O programa consulta os identificadores locais de `adb devices`. Se faltar a ligação da instância selecionada, faz uma tentativa no endereço local correspondente e volta a consultar a lista. A instância 0 pode aparecer como `emulator-5554` ou `127.0.0.1:5555`. O diagnóstico omite números de série USB e endereços de rede externos.

- **Sem emulador** — Confirma a ligação local nas definições. Fecha o LDPlayer 9 se estiveres a usar o 14 e reinicia apenas a versão pretendida.
- **offline** — Aguarda que o Android acabe de arrancar e volta a verificar.
- **unauthorized** — Confirma o pedido de autorização no emulador se reconheces a ligação do teu computador.

Para executar os testes locais sem o emulador, corre `.venv\Scripts\python.exe -m unittest discover` depois da instalação.

## Cliques experimentais com o rato

Usa apenas quando permitido pelas regras do jogo e do grupo. Uma tentativa real pode ser perdida.

1. Escreve **JOGAR** no PowerShell e carrega em Enter.
2. Clica na barra superior do LDPlayer. Coloca o ponteiro sobre o Piano sem clicar e mantém a janela em primeiro plano durante um segundo. Espera pelo indicador verde **CLIQUES ATIVOS**. O Shift só é usado no modo **TESTE**. Se o painel indicar **Sem imagem**, interrompe com Esc e confirma que a janela do Piano está visível.
3. Se ainda estiveres nas instruções, clica no botão roxo **Jogar**. Se já vires «Toca nas teclas», passa diretamente ao passo seguinte.
4. Em **Toca nas teclas**, clica uma vez no **círculo inferior** para confirmar que estás pronto. Larga o rato. O bot só começa a enviar cliques quando detetar teclas brancas a descer.

O programa usa o ponteiro real do Windows. Esc, mudar de aplicação ou mover o emulador interrompe o modo de cliques. O limite é de 90 segundos a partir do reconhecimento da janela do LDPlayer. Se o programa parar antes do arranque, volta a executá-lo com o jogo aberto no ecrã de preparação.

A deteção depende das cores, do tamanho da janela e da latência. Falhas de captura e teclas sobrepostas podem levar a toques errados. Não é preciso ativar ADB ou root.

## Atualizar

Fecha o programa e abre **Atualizar.cmd**. O comando equivalente na pasta do projeto é `git pull --ff-only origin main`. Requer uma cópia ligada ao GitHub e uma sessão com acesso ao repositório. O comando não força a substituição do histórico local.

Se recebeste um pacote Git offline, o remoto inicial chama-se pacote. Para criar um repositório privado a partir desta pasta com o GitHub CLI, confirma a conta com `gh auth status` e executa `gh repo create piano-playus --private --source=. --remote=origin --push` uma única vez. Se necessário, define o seguimento com `git branch --set-upstream-to=origin/main main`. Se já existir um repositório com esse nome, confirma o respetivo conteúdo antes de o ligares.

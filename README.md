# Piano PlayUs

Ferramenta experimental para Windows e LDPlayer. Requer Python 3.11 a 3.13 de 64 bits.
O programa observa retângulos brancos em movimento num fundo roxo.
O modo de observação é a opção predefinida. A contagem de sugestões não equivale à pontuação.

## Abrir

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

## Cliques experimentais

Usa apenas quando permitido pelas regras do jogo e do grupo. Uma tentativa real pode ser perdida.

1. Escreve **JOGAR** no PowerShell e carrega em Enter.
2. Clica na barra de título do LDPlayer e coloca o rato sobre o Piano. Mantém o **Shift esquerdo** premido até o painel indicar **Solta o Shift**. Solta e espera pelo indicador verde **CLIQUES ATIVOS** antes de começar. A ativação não depende do som. Se o painel indicar **Sem imagem**, interrompe com Esc e confirma que a janela do Piano está visível.
3. Se ainda estiveres nas instruções, clica no botão roxo **Jogar**. Se já vires «Toca nas teclas», passa diretamente ao passo seguinte.
4. Em **Toca nas teclas**, clica uma vez no **círculo inferior** para confirmar que estás pronto. Larga o rato. O bot só começa a enviar cliques quando detetar teclas brancas a descer.

O programa usa o ponteiro real do Windows. Esc, mudar de aplicação ou mover o emulador interrompe o modo de cliques. O limite é de 90 segundos a partir da ativação pelo Shift. Se o programa parar antes do arranque, volta a executá-lo com o jogo aberto no ecrã de preparação.

A deteção depende das cores, do tamanho da janela e da latência. Falhas de captura e teclas sobrepostas podem levar a toques errados. Não é preciso ativar ADB ou root.

## Atualizar

Fecha o programa e abre **Atualizar.cmd**. O comando equivalente na pasta do projeto é `git pull --ff-only origin main`. Requer uma cópia ligada ao GitHub e uma sessão com acesso ao repositório. O comando não força a substituição do histórico local.

Se recebeste um pacote Git offline, o remoto inicial chama-se pacote. Para criar um repositório privado a partir desta pasta com o GitHub CLI, confirma a conta com `gh auth status` e executa `gh repo create piano-playus --private --source=. --remote=origin --push` uma única vez. Se necessário, define o seguimento com `git branch --set-upstream-to=origin/main main`. Se já existir um repositório com esse nome, confirma o respetivo conteúdo antes de o ligares.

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

## Cliques experimentais

Usa apenas quando permitido pelas regras do jogo e do grupo. Uma tentativa real pode ser perdida.
Escreve JOGAR na consola e carrega em Enter. Com o Piano em primeiro plano e o rato sobre o jogo, mantém o Shift esquerdo premido durante um segundo e solta-o. Inicia a partida manualmente e larga o rato. O programa usa o ponteiro real do Windows. Esc, mudar de aplicação ou mover o emulador interrompe o modo de cliques.
A deteção depende das cores, do tamanho da janela e da latência. Falhas de captura e teclas sobrepostas podem levar a toques errados. Não é preciso ativar ADB ou root.

## Atualizar

Fecha o programa e abre **Atualizar.cmd**. O comando equivalente na pasta do projeto é `git pull --ff-only origin main`. Requer uma cópia ligada ao GitHub e uma sessão com acesso ao repositório. O comando não força a substituição do histórico local.

Se recebeste um pacote Git offline, o remoto inicial chama-se pacote. Para criar um repositório privado a partir desta pasta com o GitHub CLI, confirma a conta com `gh auth status` e executa `gh repo create piano-playus --private --source=. --remote=origin --push` uma única vez. Se necessário, define o seguimento com `git branch --set-upstream-to=origin/main main`. Se já existir um repositório com esse nome, confirma o respetivo conteúdo antes de o ligares.

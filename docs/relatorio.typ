// =============================================================================
// Relatorio Academico - Central de Impressao (Sistemas Operacionais)
// Compilavel em Typst (Web App em typst.app ou CLI: typst compile relatorio.typ)
// =============================================================================

// --- DADOS EDITAVEIS DO GRUPO (preencha antes de gerar o PDF final) ---
#let instituicao = "Universidade Estadual do Tocantins (UNITINS)"
#let curso       = "Sistemas de Informação — 4º Período"
#let disciplina  = "Sistemas Operacionais"
#let titulo      = "Central de Impressão: Simulação Prática de Conceitos de Sistemas Operacionais"
#let professor   = "Nome do(a) Professor(a)"
#let integrantes = (
  "Integrante 1",
  "Integrante 2",
  "Integrante 3",
)
#let cidade_ano  = "Palmas — TO, 2026"

// --- CONFIGURACAO DA PAGINA E TIPOGRAFIA ---
#set page(
  paper: "a4",
  margin: (x: 2.2cm, y: 2.4cm),
  header: context {
    if counter(page).get().first() > 1 {
      set text(size: 8.5pt, fill: luma(110))
      grid(
        columns: (1fr, auto),
        align(left)[#disciplina — Central de Impressão],
        align(right)[Relatório Técnico],
      )
      line(length: 100%, stroke: 0.4pt + luma(200))
    }
  },
  footer: context {
    if counter(page).get().first() > 1 {
      set text(size: 8.5pt, fill: luma(110))
      line(length: 100%, stroke: 0.4pt + luma(200))
      v(2pt)
      grid(
        columns: (1fr, auto),
        align(left)[#instituicao],
        align(right)[Página #counter(page).display("1 de 1", both: true)],
      )
    }
  },
)

#set text(lang: "pt", region: "BR", size: 10.5pt)
#set par(justify: true, leading: 0.65em)
#set heading(numbering: "1.1.")

#show heading.where(level: 1): it => {
  v(10pt)
  set text(size: 13.5pt, weight: "bold", fill: rgb("#1e3a8a"))
  block(below: 7pt)[#it]
  line(length: 100%, stroke: 0.8pt + rgb("#bfdbfe"))
  v(4pt)
}

#show heading.where(level: 2): it => {
  v(8pt)
  set text(size: 11.5pt, weight: "bold", fill: rgb("#1e293b"))
  block(below: 5pt)[#it]
}

// Blocos de codigo e saida de terminal
#show raw.where(block: true): it => block(
  fill: rgb("#f8fafc"),
  stroke: 0.6pt + rgb("#cbd5e1"),
  inset: 9pt,
  radius: 4pt,
  width: 100%,
  breakable: true,
)[#set text(size: 8.5pt); #it]

#show raw.where(block: false): box.with(
  fill: rgb("#f1f5f9"),
  inset: (x: 3pt, y: 0pt),
  outset: (y: 2.5pt),
  radius: 2pt,
)

// Funcao auxiliar para caixas de destaque didatico
#let caixa(titulo_box, cor_borda, cor_fundo, corpo) = block(
  width: 100%,
  fill: cor_fundo,
  stroke: (left: 3pt + cor_borda, rest: 0.5pt + cor_borda.lighten(60%)),
  inset: 9pt,
  radius: 4pt,
  breakable: true,
)[
  #text(weight: "bold", fill: cor_borda)[#titulo_box]
  #v(3pt)
  #corpo
]

// =============================================================================
// CAPA
// =============================================================================
#align(center)[
  #v(1.2cm)
  #text(size: 12pt, weight: "bold", fill: rgb("#1e3a8a"))[#upper(instituicao)] \
  #v(4pt)
  #text(size: 11pt, fill: luma(80))[#curso] \
  #text(size: 11pt, fill: luma(80))[Disciplina: #disciplina]

  #v(3.2cm)
  #block(
    width: 92%,
    fill: rgb("#eff6ff"),
    stroke: 1pt + rgb("#93c5fd"),
    inset: 20pt,
    radius: 8pt,
  )[
    #text(size: 18pt, weight: "bold", fill: rgb("#0f172a"))[#titulo]
    #v(10pt)
    #text(size: 11pt, fill: rgb("#334155"))[
      Documentação da Arquitetura, Instruções de Execução e Relatório dos Experimentos
    ]
  ]

  #v(2.8cm)
  #align(left)[
    #pad(left: 1.5cm)[
      #text(weight: "bold", fill: rgb("#1e3a8a"))[Integrantes do Grupo:] \
      #for aluno in integrantes [ — #aluno \ ]
      #v(8pt)
      #text(weight: "bold", fill: rgb("#1e3a8a"))[Professor(a):] #professor
    ]
  ]

  #v(1fr)
  #text(size: 10.5pt, fill: luma(90))[#cidade_ano]
]

#pagebreak()

// Sumario automatico
#outline(title: "Sumário", indent: auto)
#v(10pt)

// =============================================================================
// 1. INTRODUCAO
// =============================================================================
= Introdução e Objetivo

Em Sistemas Operacionais modernos, múltiplos programas competem simultaneamente por processador, memória e dispositivos de entrada e saída. Para observar esses mecanismos de forma concreta e didática, este trabalho implementa uma *Central de Impressão* em Python utilizando exclusivamente a biblioteca padrão da linguagem (`multiprocessing`, `threading` e `time`).

O sistema foi estruturado de maneira modular e direta, permitindo executar todas as etapas em sequência através de um único script (`central_impressao_completa.py`) ou isoladamente por meio de cinco arquivos independentes (`01_ipc.py` a `05_entrada_saida.py`). Os cinco conceitos fundamentais abordados são:

+ *Comunicação entre Processos (IPC):* troca de mensagens entre processos com espaços de memória isolados via `multiprocessing.Queue`.
+ *Semáforos:* controle de acesso concorrente a um conjunto limitado de impressoras com `threading.Semaphore(2)`.
+ *Deadlock:* reprodução controlada de espera circular com dois `threading.Lock()` adquiridos em ordem inversa.
+ *Gerência de Memória:* controle de alocação e liberação em um buffer limitado de 64 MB.
+ *Gerência de Entrada e Saída (E/S):* simulação do tempo de espera imposto por um dispositivo de saída físico (impressora).

// =============================================================================
// 2. ARQUITETURA IMPLEMENTADA
// =============================================================================
= Arquitetura Implementada

A aplicação utiliza o cenário unificado de uma Central de Impressão coordenada por um processo principal que orquestra as cinco etapas. Na Etapa 1 são criados *processos reais* do sistema operacional com memória isolada; nas Etapas 2 e 3 são criadas *threads concorrentes* disputando recursos compartilhados; e nas Etapas 4 e 5 são exercitados o controle de buffer de memória e o envio para o dispositivo de saída.

#figure(
  image("arquitetura.svg", width: 100%),
  caption: [Diagrama da arquitetura da Central de Impressão, identificando processos, threads, canal IPC e recursos compartilhados.],
) <fig-arquitetura>

A @tab-componentes resume o mapeamento exato de cada elemento presente na @fig-arquitetura.

#figure(
  table(
    columns: (auto, 1fr, 1fr, 1.1fr),
    inset: 7pt,
    stroke: 0.5pt + rgb("#cbd5e1"),
    fill: (_, y) => if y == 0 { rgb("#dbeafe") } else if calc.odd(y) { white } else { rgb("#f8fafc") },
    align: left,
    [*Etapa*], [*Processos / Threads*], [*Comunicação / Sincronização*], [*Recurso Compartilhado*],
    [1 — IPC],
    [2 processos (`computador` e `fila_impressao`)],
    [`multiprocessing.Queue` (`put` / `get` + sentinela `"FIM"`)],
    [Canal de fila gerenciado pelo SO],

    [2 — Semáforos],
    [5 threads (`doc_1.pdf` a `doc_5.pdf`)],
    [`threading.Semaphore(2)` (`acquire` / `release`)],
    [2 impressoras disponíveis simultaneamente],

    [3 — Deadlock],
    [2 threads (`tarefa_impressao` e `tarefa_auditoria`)],
    [2 `threading.Lock()` em ordem inversa (`timeout=1.5`)],
    [`recurso_fila` e `recurso_log`],

    [4 — Memória],
    [Fluxo principal (`alocar_memoria` / `liberar_memoria`)],
    [Controle sequencial de saldo livre],
    [Variável `memoria_livre` (buffer de 64 MB)],

    [5 — E/S],
    [Fluxo principal (`enviar_para_impressora`)],
    [Espera síncrona simulada (`time.sleep`)],
    [Dispositivo físico de saída (impressora)],
  ),
  caption: [Mapeamento de processos, threads, comunicação e recursos compartilhados por etapa.],
) <tab-componentes>

// =============================================================================
// 3. INSTRUCOES PARA EXECUCAO
// =============================================================================
= Instruções para Execução

== Requisitos de Ambiente
- *Python:* versão 3.8 ou superior (testado em Python 3.14 no Linux; compatível também com Windows e macOS).
- *Dependências externas:* nenhuma. Todo o projeto utiliza apenas módulos nativos da biblioteca padrão do Python (`multiprocessing`, `threading` e `time`).

== Estrutura de Arquivos Entregues
O repositório `central_impressao_so/` está organizado da seguinte forma:

```text
central_impressao_so/
├── .gitignore                     # Ignora caches Python e arquivos temporarios
├── README.md                      # Documentacao e guia rapido do repositorio
├── central_impressao_completa.py  # Executa todas as 5 etapas em sequencia
├── etapas/
│   ├── 01_ipc.py                  # Etapa 1: Comunicacao entre Processos (IPC)
│   ├── 02_semaforo.py             # Etapa 2: Semaforos (2 impressoras)
│   ├── 03_deadlock.py             # Etapa 3: Deadlock (espera circular)
│   ├── 04_memoria.py              # Etapa 4: Gerencia de Memoria (64 MB)
│   └── 05_entrada_saida.py        # Etapa 5: Gerencia de E/S (impressora)
└── docs/
    ├── arquitetura.svg            # Diagrama vetorial da arquitetura
    └── relatorio.typ              # Codigo-fonte deste relatorio em Typst
```

== Comandos de Execução
A partir da raiz do repositório (`central_impressao_so/`), para executar *todas as cinco etapas em sequência* (modo recomendado para apresentação):

```bash
python3 central_impressao_completa.py
```

Caso deseje executar e demonstrar *cada conceito isoladamente*:

```bash
python3 etapas/01_ipc.py
python3 etapas/02_semaforo.py
python3 etapas/03_deadlock.py
python3 etapas/04_memoria.py
python3 etapas/05_entrada_saida.py
```

#pagebreak()

// =============================================================================
// 4. RELATORIO DOS EXPERIMENTOS REALIZADOS
// =============================================================================
= Relatório dos Experimentos Realizados

Cada experimento abaixo foi executado diretamente no terminal com o código entregue, registrando-se a configuração utilizada, a saída real obtida e a análise do comportamento à luz da teoria de Sistemas Operacionais.

// --- EXPERIMENTO 1 ---
== Experimento 1 — Comunicação entre Processos (IPC)

*Objetivo:* Demonstrar que processos distintos possuem espaços de endereçamento isolados e que a troca de dados depende de um mecanismo de IPC provido pelo sistema operacional.

*Configuração:* Criação de dois processos independentes com `multiprocessing.Process`: o processo `computador` insere `"prova.pdf"`, `"trabalho.docx"`, `"slides.pdf"` e a sentinela `"FIM"` em uma `multiprocessing.Queue`, enquanto o processo `fila_impressao` consome cada item com `fila.get()`.

*Saída real obtida:*
```text
============================================================
=== ETAPA 1: COMUNICACAO ENTRE PROCESSOS (IPC) ===
============================================================
[Computador] Enviando 'prova.pdf' para a fila...
[Central] Recebeu 'prova.pdf' e mandou imprimir!
[Computador] Enviando 'trabalho.docx' para a fila...
[Central] Recebeu 'trabalho.docx' e mandou imprimir!
[Computador] Enviando 'slides.pdf' para a fila...
[Central] Recebeu 'slides.pdf' e mandou imprimir!
[Computador] Todos os arquivos enviados. Avisando FIM.
[Central] Sinal de FIM recebido. Encerrando processo.
```

#caixa("Análise Técnica (IPC)", rgb("#b45309"), rgb("#fffbeb"))[
  Observa-se que todos os documentos enviados pelo processo `Computador` foram entregues na ordem correta (FIFO) ao processo `Central`. A chamada bloqueante `fila.get()` suspende o processo consumidor enquanto não há mensagens disponíveis, evitando desperdício de CPU. O envio da mensagem `"FIM"` garante o encerramento limpo do processo receptor antes de `p1.join()` e `p2.join()`.
]

// --- EXPERIMENTO 2 ---
== Experimento 2 — Sincronização com Semáforos

*Objetivo:* Controlar o acesso concorrente a um recurso finito (2 impressoras físicas) quando há mais tarefas solicitantes (5 documentos) do que recursos disponíveis.

*Configuração:* Instanciação de `threading.Semaphore(2)` compartilhado entre 5 threads (`doc_1.pdf` a `doc_5.pdf`). Cada thread chama `acquire()`, simula 0,8 s de impressão com `time.sleep(0.8)` e chama `release()`.

*Saída real obtida:*
```text
============================================================
=== ETAPA 2: SEMAFOROS (LIMITE DE 2 IMPRESSORAS) ===
============================================================
[doc_1.pdf] Aguardando uma impressora livre...
[doc_1.pdf] >>> IMPRIMINDO agora (ocupou 1 impressora).
[doc_2.pdf] Aguardando uma impressora livre...
[doc_2.pdf] >>> IMPRIMINDO agora (ocupou 1 impressora).
[doc_3.pdf] Aguardando uma impressora livre...
[doc_4.pdf] Aguardando uma impressora livre...
[doc_5.pdf] Aguardando uma impressora livre...
[doc_1.pdf] <<< Terminou e liberou a impressora.
[doc_3.pdf] >>> IMPRIMINDO agora (ocupou 1 impressora).
[doc_2.pdf] <<< Terminou e liberou a impressora.
[doc_4.pdf] >>> IMPRIMINDO agora (ocupou 1 impressora).
[doc_3.pdf] <<< Terminou e liberou a impressora.
[doc_5.pdf] >>> IMPRIMINDO agora (ocupou 1 impressora).
[doc_4.pdf] <<< Terminou e liberou a impressora.
[doc_5.pdf] <<< Terminou e liberou a impressora.
```

#caixa("Análise Técnica (Semáforos)", rgb("#6d28d9"), rgb("#f5f3ff"))[
  Logo no início, apenas `doc_1.pdf` e `doc_2.pdf` conseguem entrar na seção crítica (decrementando o contador do semáforo de 2 para 0). As threads `doc_3.pdf`, `doc_4.pdf` e `doc_5.pdf` permanecem bloqueadas em `acquire()` até que uma das duas primeiras execute `release()`. Em nenhum instante houve mais de 2 impressões simultâneas, comprovando a eficácia do semáforo contador na limitação de concorrência.
]

// --- EXPERIMENTO 3 ---
== Experimento 3 — Deadlock (Impasse)

*Objetivo:* Provocar um cenário real de deadlock entre duas threads disputando dois recursos exclusivos em ordem inversa, demonstrando as quatro condições de Coffman sem travar permanentemente o terminal.

*Configuração:* Criação de dois locks (`recurso_fila` e `recurso_log`). A thread `Impressao` adquire `recurso_fila` e, após 0,3 s, tenta adquirir `recurso_log`; simultaneamente, a thread `Auditoria` adquire `recurso_log` e tenta adquirir `recurso_fila`. Ambos os pedidos do segundo recurso usam `acquire(timeout=1.5)`.

*Saída real obtida:*
```text
============================================================
=== ETAPA 3: DEADLOCK (IMPASSE ENTRE DOIS RECURSOS) ===
============================================================
[Impressao] Travou 'recurso_fila'.
[Auditoria] Travou 'recurso_log'.
[Impressao] Tentando pegar 'recurso_log'...
[Auditoria] Tentando pegar 'recurso_fila'...
[Impressao] DEADLOCK! Nao conseguiu 'recurso_log' (esta com Auditoria).
[Auditoria] DEADLOCK! Nao conseguiu 'recurso_fila' (esta com Impressao).
[Resumo] Motivo do impasse: cada tarefa travou um recurso e pediu o outro em ordem inversa.
```

#caixa("Análise Técnica (Deadlock)", rgb("#b91c1c"), rgb("#fef2f2"))[
  O experimento confirma a ocorrência simultânea das *quatro condições de Coffman*:
  + *Exclusão mútua:* cada `Lock` só pode pertencer a uma thread por vez.
  + *Posse e espera:* cada thread mantém o primeiro recurso enquanto aguarda o segundo.
  + *Não preempção:* nenhuma thread toma à força o recurso da outra.
  + *Espera circular:* `Impressao` espera `Auditoria`, que simultaneamente espera `Impressao`.

  O parâmetro `timeout=1.5` atua como mecanismo de detecção e recuperação por tempo limite, evitando o travamento indefinido. Em sistemas de produção, esse deadlock seria prevenido exigindo que ambas as threads adquirissem os recursos na *mesma ordem global* (`recurso_fila` sempre antes de `recurso_log`).
]

// --- EXPERIMENTO 4 ---
== Experimento 4 — Gerência de Memória

*Objetivo:* Demonstrar o controle de alocação em um buffer de memória limitado, o tratamento de falta de espaço e o reaproveitamento de memória após liberação.

*Configuração:* Buffer inicial `memoria_livre = 64` MB. São solicitadas alocações sequenciais de `"prova.pdf"` (20 MB), `"apostila.pdf"` (30 MB) e `"tcc.pdf"` (25 MB). Em seguida, `"prova.pdf"` é liberado e `"tcc.pdf"` tenta alocar novamente.

*Saída real obtida:*
```text
============================================================
=== ETAPA 4: GERENCIA DE MEMORIA (BUFFER DE 64 MB) ===
============================================================
[Alocar] 'prova.pdf' precisa de 20 MB (livre: 64 MB).
  -> OK! 'prova.pdf' entrou na memoria. Espaco restante: 44 MB.
[Alocar] 'apostila.pdf' precisa de 30 MB (livre: 44 MB).
  -> OK! 'apostila.pdf' entrou na memoria. Espaco restante: 14 MB.
[Alocar] 'tcc.pdf' precisa de 25 MB (livre: 14 MB).
  -> FALHOU! Nao ha memoria suficiente para 'tcc.pdf'.
[Liberar] 'prova.pdf' terminou e devolveu 20 MB. Espaco livre: 34 MB.
[Alocar] 'tcc.pdf' precisa de 25 MB (livre: 34 MB).
  -> OK! 'tcc.pdf' entrou na memoria. Espaco restante: 9 MB.
[Resumo] Memoria livre final no buffer: 9 MB.
```

#caixa("Análise Técnica (Gerência de Memória)", rgb("#047857"), rgb("#ecfdf5"))[
  Após alocar 20 MB e 30 MB (50 MB ocupados), restam apenas 14 MB livres. Quando `"tcc.pdf"` solicita 25 MB, o gerenciador rejeita a alocação para preservar a integridade do limite físico de 64 MB. Somente após `liberar_memoria("prova.pdf", 20)` elevar o saldo livre para 34 MB é que `"tcc.pdf"` consegue ser alocado, restando 9 MB disponíveis. Esse ciclo ilustra a importância da liberação correta de memória para evitar esgotamento (*memory leak*).
]

// --- EXPERIMENTO 5 ---
== Experimento 5 — Gerência de Entrada e Saída (E/S)

*Objetivo:* Evidenciar o comportamento de espera imposto por dispositivos de saída físicos (mais lentos que o processador) durante o envio de documentos.

*Configuração:* Chamadas à função `enviar_para_impressora(arquivo, tempo_io)` para três arquivos com latências distintas: `"bilhete.txt"` (0,5 s), `"relatorio.pdf"` (1,2 s) e `"contrato.docx"` (0,8 s).

*Saída real obtida:*
```text
============================================================
=== ETAPA 5: GERENCIA DE ENTRADA E SAIDA (E/S) ===
============================================================
[E/S] Iniciando envio de 'bilhete.txt' para a impressora...
[E/S] Aguardando dispositivo de saida (0.5s de espera de E/S)...
[E/S] Concluido! 'bilhete.txt' impresso com sucesso.

[E/S] Iniciando envio de 'relatorio.pdf' para a impressora...
[E/S] Aguardando dispositivo de saida (1.2s de espera de E/S)...
[E/S] Concluido! 'relatorio.pdf' impresso com sucesso.

[E/S] Iniciando envio de 'contrato.docx' para a impressora...
[E/S] Aguardando dispositivo de saida (0.8s de espera de E/S)...
[E/S] Concluido! 'contrato.docx' impresso com sucesso.
```

#caixa("Análise Técnica (Entrada e Saída)", rgb("#334155"), rgb("#f1f5f9"))[
  Durante cada `time.sleep(tempo_io)`, o fluxo fica suspenso aguardando a conclusão da operação no dispositivo de saída. Na prática dos Sistemas Operacionais, enquanto um processo aguarda E/S (estado *bloqueado*), o escalonador pode ceder a CPU para outros processos prontos, maximizando o aproveitamento do processador apesar da lentidão dos periféricos.
]

// =============================================================================
// 5. CONCLUSAO
// =============================================================================
= Conclusão

A construção da Central de Impressão permitiu materializar, em um código conciso e fácil de inspecionar, cinco pilares essenciais de Sistemas Operacionais. Os experimentos demonstraram na prática:

- como processos isolados trocam dados de forma ordenada usando canais IPC (`Queue`);
- como semáforos impedem sobrecarga de recursos limitados bloqueando tarefas excedentes;
- como a inversão na ordem de aquisição de locks gera impasses reais (deadlock) e como timeouts permitem detectá-los;
- como o gerenciamento de alocação e liberação de memória controla o uso de buffers finitos; e
- como operações de E/S introduzem tempos de espera que justificam o escalonamento de processos no sistema operacional.

Dessa forma, o projeto cumpre integralmente os requisitos propostos, aliando clareza didática, execução reproduzível e documentação completa da arquitetura e dos resultados experimentais.

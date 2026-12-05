# Central de Impressão — Sistemas Operacionais

> Simulação didática de uma **Central de Impressão** em Python demonstrando, de forma simples e prática, cinco conceitos fundamentais de Sistemas Operacionais: **IPC**, **Semáforos**, **Deadlock**, **Gerência de Memória** e **Entrada e Saída (E/S)**.

![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Dependências](https://img.shields.io/badge/Depend%C3%AAncias-Apenas%20stdlib-2EA043?style=flat-square)
![Disciplina](https://img.shields.io/badge/Disciplina-Sistemas%20Operacionais-1E3A8A?style=flat-square)

---

## Sumário
1. [Sobre o Projeto](#sobre-o-projeto)
2. [Arquitetura](#arquitetura)
3. [Tópicos Demonstrados](#tópicos-demonstrados)
4. [Estrutura do Repositório](#estrutura-do-repositório)
5. [Pré-requisitos e Execução](#pré-requisitos-e-execução)
6. [Relatório Técnico (Typst)](#relatório-técnico-typst)
7. [Equipe](#equipe)

---

## Sobre o Projeto

Este repositório reúne a implementação prática de uma **Central de Impressão** para o trabalho da disciplina de **Sistemas Operacionais**. Todo o código foi escrito com funções curtas, nomes em português e comentários explicativos, utilizando exclusivamente a biblioteca padrão do Python (`multiprocessing`, `threading` e `time`), sem necessidade de instalar pacotes externos.

O projeto pode ser executado de duas maneiras:
- **Fluxo completo em sequência:** rodando `central_impressao_completa.py`, que executa todas as 5 etapas com divisões claras no terminal.
- **Execução por módulo isolado:** rodando cada script individual dentro da pasta `etapas/`.

---

## Arquitetura

O diagrama abaixo apresenta os **processos**, **threads**, **mecanismos de comunicação (IPC)** e **recursos compartilhados** presentes em cada etapa da aplicação:

![Arquitetura da Central de Impressão](docs/arquitetura.svg)

---

## Tópicos Demonstrados

| Etapa | Conceito de SO | Recurso Python Utilizado | Script Isolado | O que é demonstrado |
| :---: | :--- | :--- | :--- | :--- |
| **1** | **Comunicação entre Processos (IPC)** | `multiprocessing.Process` e `Queue` | [`etapas/01_ipc.py`](etapas/01_ipc.py) | Dois processos isolados trocando arquivos de impressão até o sinal `"FIM"`. |
| **2** | **Semáforos (Problema e Solução)** | `threading.Semaphore(2)` | [`etapas/02_sem_semaforo.py`](etapas/02_sem_semaforo.py) / [`02_semaforo.py`](etapas/02_semaforo.py) | Mostra a sobrecarga sem controle (5 docs em 2 impressoras) e a solução com `Semaphore(2)`. |
| **3** | **Deadlock e Solução** | `threading.Lock()` (ordem inversa vs. global) | [`etapas/03_deadlock.py`](etapas/03_deadlock.py) / [`03_deadlock_resolvido.py`](etapas/03_deadlock_resolvido.py) | Demonstra o impasse por espera circular (`timeout=1.5`) e a prevenção usando ordem global (`fila -> log`). |
| **4** | **Gerência de Memória** | Controle de buffer (`64 MB`) | [`etapas/04_memoria.py`](etapas/04_memoria.py) | Alocação, recusa por falta de espaço, liberação e reaproveitamento de memória. |
| **5** | **Gerência de Entrada e Saída (E/S)** | `time.sleep(tempo_io)` | [`etapas/05_entrada_saida.py`](etapas/05_entrada_saida.py) | Simulação do tempo de espera imposto pelo dispositivo de saída (impressora). |

---

## Estrutura do Repositório

```text
central_impressao_so/
├── .gitignore                     # Ignora caches Python e arquivos temporários
├── README.md                      # Documentação principal do repositório
├── central_impressao_completa.py  # Executa as 5 etapas em sequência
├── etapas/
│   ├── 01_ipc.py                  # Etapa 1: Comunicação entre Processos (IPC)
│   ├── 02_sem_semaforo.py         # Etapa 2A: Problema sem semáforo (sobrecarga)
│   ├── 02_semaforo.py             # Etapa 2B: Solução com semáforo (2 impressoras)
│   ├── 03_deadlock.py             # Etapa 3A: Deadlock (espera circular)
│   ├── 03_deadlock_resolvido.py   # Etapa 3B: Solução do Deadlock (ordem global)
│   ├── 04_memoria.py              # Etapa 4: Gerência de Memória (buffer de 64 MB)
│   └── 05_entrada_saida.py        # Etapa 5: Gerência de Entrada e Saída (E/S)
└── docs/
    ├── arquitetura.svg            # Diagrama vetorial da arquitetura
    ├── relatorio.typ              # Código-fonte do relatório em Typst
    └── relatorio.pdf              # Relatório técnico compilado em PDF
```

---

## Pré-requisitos e Execução

### Pré-requisitos
- **Python 3.8 ou superior** instalado (`python3 --version`).
- Compatível com **Linux**, **Windows** e **macOS**.

### 1. Clonar o repositório
```bash
git clone <URL_DO_REPOSITORIO>
cd central_impressao_so
```

### 2. Executar o programa completo (todas as 5 etapas)
```bash
python3 central_impressao_completa.py
```

### 3. Executar cada etapa separadamente
```bash
python3 etapas/01_ipc.py
python3 etapas/02_sem_semaforo.py
python3 etapas/02_semaforo.py
python3 etapas/03_deadlock.py
python3 etapas/03_deadlock_resolvido.py
python3 etapas/04_memoria.py
python3 etapas/05_entrada_saida.py
```

> No Windows, substitua `python3` por `python` ou `py`, caso necessário.

---

## Relatório Técnico (Typst / PDF)

O relatório completo dos experimentos (com capa, arquitetura, instruções de execução, saídas reais do terminal e análise técnica de cada etapa) está disponível em PDF em [`docs/relatorio.pdf`](docs/relatorio.pdf) e seu código-fonte Typst em [`docs/relatorio.typ`](docs/relatorio.typ).

### Como gerar o PDF
1. Atualize os nomes dos integrantes e do(a) professor(a) no início de `docs/relatorio.typ`.
2. **Pela Web (sem instalar nada):** acesse [typst.app](https://typst.app), crie um projeto, envie `docs/relatorio.typ` e `docs/arquitetura.svg` na mesma pasta e exporte em PDF.
3. **Via CLI (com Typst instalado localmente):**
   ```bash
   cd docs
   typst compile relatorio.typ relatorio.pdf
   ```

---

## Equipe

- **Instituição:** Universidade Estadual do Tocantins (UNITINS)
- **Disciplina:** Sistemas Operacionais — 4º Período
- **Professor(a):** Napoleão
- **Integrantes:**
  - Leonardo Soares da Mota
  - Samuel Araujo De Almeida
  - João Bosco Neto Justo Vaz
  - Ryan Rodrigues Nascimento
  - Gustavo Da Silva Oliveira

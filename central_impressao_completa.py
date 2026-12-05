# central_impressao_completa.py
# Demonstracao completa e simples dos 5 topicos de Sistemas Operacionais
# usando o cenario de uma Central de Impressao:
#   1. Comunicacao entre Processos (IPC)
#   2. Semaforos
#   3. Deadlock
#   4. Gerencia de Memoria
#   5. Gerencia de Entrada e Saida (E/S)

import multiprocessing
import threading
import time


# =====================================================================
# ETAPA 1: COMUNICACAO ENTRE PROCESSOS (IPC)
# Em Sistemas Operacionais, processos diferentes tem memorias separadas.
# Para um processo mandar dados para outro, usamos IPC (aqui, uma Queue).
# =====================================================================

def computador(fila):
    # Processo remetente: envia documentos para a fila compartilhada.
    arquivos = ["prova.pdf", "trabalho.docx", "slides.pdf"]
    for arquivo in arquivos:
        print(f"[Computador] Enviando '{arquivo}' para a fila...")
        fila.put(arquivo)  # Coloca o arquivo na fila para o outro processo ler
        time.sleep(0.4)

    print("[Computador] Todos os arquivos enviados. Avisando FIM.")
    fila.put("FIM")  # Mensagem especial para avisar que acabou


def fila_impressao(fila):
    # Processo destinatario: le os arquivos enviados pelo outro processo.
    while True:
        arquivo = fila.get()  # Espera chegar um arquivo enviado pelo outro processo
        if arquivo == "FIM":
            print("[Central] Sinal de FIM recebido. Encerrando processo.")
            break
        print(f"[Central] Recebeu '{arquivo}' e mandou imprimir!")
        time.sleep(0.2)


def etapa_1_ipc():
    print("\n============================================================")
    print("=== ETAPA 1: COMUNICACAO ENTRE PROCESSOS (IPC) ===")
    print("============================================================")
    # A Queue e o canal gerenciado pelo SO para trocar dados entre processos.
    fila = multiprocessing.Queue()

    p1 = multiprocessing.Process(target=computador, args=(fila,))
    p2 = multiprocessing.Process(target=fila_impressao, args=(fila,))

    p1.start()
    p2.start()

    p1.join()
    p2.join()


# =====================================================================
# ETAPA 2: SEMAFOROS (PROBLEMA SEM SEMAFORO vs. SOLUCAO COM SEMAFORO)
# Um semaforo controla quantas tarefas podem usar um recurso limitado ao
# mesmo tempo. Aqui, Semaphore(2) representa 2 impressoras disponiveis.
# =====================================================================

LIMITE_IMPRESSORAS = 2
impressoras_em_uso = 0


def imprimir_sem_semaforo(nome):
    global impressoras_em_uso

    # Sem semaforo, todas as tarefas entram ao mesmo tempo sem respeitar o limite!
    impressoras_em_uso = impressoras_em_uso + 1
    atual = impressoras_em_uso
    aviso = ""
    if atual > LIMITE_IMPRESSORAS:
        aviso = "  <-- ERRO! Passou do limite de 2 impressoras!"

    print(f"[{nome}] >>> IMPRIMINDO sem controle (em uso: {atual}/{LIMITE_IMPRESSORAS}){aviso}")
    time.sleep(0.6)

    impressoras_em_uso = impressoras_em_uso - 1
    print(f"[{nome}] <<< Terminou.")


def imprimir_documento(nome, semaforo):
    print(f"[{nome}] Aguardando uma impressora livre...")
    semaforo.acquire()  # Pega 1 das 2 vagas (se estiver cheio, espera)

    print(f"[{nome}] >>> IMPRIMINDO agora (ocupou 1 impressora).")
    time.sleep(0.8)  # Simula o tempo que o documento leva para imprimir

    print(f"[{nome}] <<< Terminou e liberou a impressora.")
    semaforo.release()  # Devolve a vaga para o proximo documento usar


def etapa_2_semaforo():
    global impressoras_em_uso
    impressoras_em_uso = 0

    print("\n============================================================")
    print("=== ETAPA 2: SEMAFOROS (LIMITE DE 2 IMPRESSORAS) ===")
    print("============================================================")
    documentos = ["doc_1.pdf", "doc_2.pdf", "doc_3.pdf", "doc_4.pdf", "doc_5.pdf"]

    print("\n--- Parte A: Sem Semaforo (o problema: sobrecarga das 2 impressoras) ---")
    threads_sem = []
    for doc in documentos:
        t = threading.Thread(target=imprimir_sem_semaforo, args=(doc,))
        threads_sem.append(t)
        t.start()
    for t in threads_sem:
        t.join()
    print("[Resumo] Sem semaforo, os 5 documentos tentaram usar 2 impressoras ao mesmo tempo!")

    print("\n--- Parte B: Com Semaforo (a solucao: Semaphore(2) limita a 2 por vez) ---")
    # Semaforo com valor 2: no maximo 2 documentos imprimem simultaneamente.
    impressoras = threading.Semaphore(2)
    threads_com = []
    for doc in documentos:
        t = threading.Thread(target=imprimir_documento, args=(doc, impressoras))
        threads_com.append(t)
        t.start()
    for t in threads_com:
        t.join()
    print("[Resumo] Com Semaphore(2), no maximo 2 documentos imprimiram juntos e os demais aguardaram.")


# =====================================================================
# ETAPA 3: DEADLOCK (IMPASSE)
# Acontece quando duas tarefas travam recursos em ordem oposta e ficam
# esperando eternamente pelo recurso que esta com a outra (espera circular).
# =====================================================================

def tarefa_impressao(recurso_fila, recurso_log):
    recurso_fila.acquire()
    print("[Impressao] Travou 'recurso_fila'.")
    time.sleep(0.3)  # Da tempo para a outra tarefa travar 'recurso_log'

    print("[Impressao] Tentando pegar 'recurso_log'...")
    if recurso_log.acquire(timeout=1.5):  # timeout evita travar o terminal para sempre
        print("[Impressao] Conseguiu os dois recursos!")
        recurso_log.release()
    else:
        print("[Impressao] DEADLOCK! Nao conseguiu 'recurso_log' (esta com Auditoria).")
        time.sleep(0.2)  # Aguarda a outra tarefa tambem detectar o deadlock antes de liberar

    recurso_fila.release()


def tarefa_auditoria(recurso_fila, recurso_log):
    # Ordem inversa: trava primeiro 'recurso_log' e depois pede 'recurso_fila'.
    recurso_log.acquire()
    print("[Auditoria] Travou 'recurso_log'.")
    time.sleep(0.3)

    print("[Auditoria] Tentando pegar 'recurso_fila'...")
    if recurso_fila.acquire(timeout=1.5):
        print("[Auditoria] Conseguiu os dois recursos!")
        recurso_fila.release()
    else:
        print("[Auditoria] DEADLOCK! Nao conseguiu 'recurso_fila' (esta com Impressao).")
        time.sleep(0.2)  # Aguarda a outra tarefa tambem detectar o deadlock antes de liberar

    recurso_log.release()


def tarefa_auditoria_ordem_global(recurso_fila, recurso_log):
    # Solucao do deadlock: segue a MESMA ordem da Impressao (fila -> log).
    print("[Auditoria] Pedindo 'recurso_fila'...")
    recurso_fila.acquire()
    print("[Auditoria] Travou 'recurso_fila'.")

    print("[Auditoria] Pedindo 'recurso_log'...")
    recurso_log.acquire()
    print("[Auditoria] Conseguiu os dois recursos! Fazendo auditoria...")
    time.sleep(0.3)

    recurso_log.release()
    recurso_fila.release()
    print("[Auditoria] Liberou os dois recursos.")


def etapa_3_deadlock():
    print("\n============================================================")
    print("=== ETAPA 3: DEADLOCK E SOLUCAO POR ORDEM GLOBAL ===")
    print("============================================================")
    # Dois recursos exclusivos protegidos por travas (Lock).
    recurso_fila = threading.Lock()
    recurso_log = threading.Lock()

    print("\n--- Parte A: Provocando o Deadlock (ordem inversa) ---")
    t1 = threading.Thread(target=tarefa_impressao, args=(recurso_fila, recurso_log))
    t2 = threading.Thread(target=tarefa_auditoria, args=(recurso_fila, recurso_log))
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    print("[Resumo] Impasse ocorreu porque cada tarefa travou um recurso e pediu o outro em ordem inversa.")

    print("\n--- Parte B: Resolvendo o Deadlock (mesma ordem global: fila -> log) ---")
    t3 = threading.Thread(target=tarefa_impressao, args=(recurso_fila, recurso_log))
    t4 = threading.Thread(target=tarefa_auditoria_ordem_global, args=(recurso_fila, recurso_log))
    t3.start()
    t4.start()
    t3.join()
    t4.join()
    print("[Resumo] Deadlock evitado! Ambas as tarefas seguiram a mesma ordem (recurso_fila -> recurso_log).")


# =====================================================================
# ETAPA 4: GERENCIA DE MEMORIA
# A memoria (buffer) da central e limitada. O SO verifica se ha espaco
# antes de alocar um documento e devolve o espaco quando ele termina.
# =====================================================================

memoria_livre = 64  # Memoria total disponivel no buffer da impressora (em MB)


def alocar_memoria(documento, tamanho):
    global memoria_livre
    print(f"[Alocar] '{documento}' precisa de {tamanho} MB (livre: {memoria_livre} MB).")

    if tamanho <= memoria_livre:
        memoria_livre = memoria_livre - tamanho
        print(f"  -> OK! '{documento}' entrou na memoria. Espaco restante: {memoria_livre} MB.")
    else:
        print(f"  -> FALHOU! Nao ha memoria suficiente para '{documento}'.")


def liberar_memoria(documento, tamanho):
    global memoria_livre
    memoria_livre = memoria_livre + tamanho
    print(f"[Liberar] '{documento}' terminou e devolveu {tamanho} MB. Espaco livre: {memoria_livre} MB.")


def etapa_4_memoria():
    global memoria_livre
    memoria_livre = 64

    print("\n============================================================")
    print("=== ETAPA 4: GERENCIA DE MEMORIA (BUFFER DE 64 MB) ===")
    print("============================================================")
    alocar_memoria("prova.pdf", 20)     # Cabe: sobram 44 MB
    alocar_memoria("apostila.pdf", 30)  # Cabe: sobram 14 MB
    alocar_memoria("tcc.pdf", 25)       # Nao cabe: precisa de 25 MB e so ha 14 MB

    # Quando um documento termina, a memoria e devolvida para novos documentos.
    liberar_memoria("prova.pdf", 20)    # Agora ha 34 MB livres
    alocar_memoria("tcc.pdf", 25)       # Agora cabe: sobram 9 MB
    print(f"[Resumo] Memoria livre final no buffer: {memoria_livre} MB.")


# =====================================================================
# ETAPA 5: GERENCIA DE ENTRADA E SAIDA (E/S)
# E/S e a comunicacao do computador com dispositivos externos (impressora).
# Como o hardware e mais lento que a CPU, o programa aguarda a conclusao.
# =====================================================================

def enviar_para_impressora(arquivo, tempo_io):
    print(f"[E/S] Iniciando envio de '{arquivo}' para a impressora...")
    print(f"[E/S] Aguardando dispositivo de saida ({tempo_io}s de espera de E/S)...")
    time.sleep(tempo_io)  # Simula o tempo fisico do dispositivo imprimindo
    print(f"[E/S] Concluido! '{arquivo}' impresso com sucesso.\n")


def etapa_5_entrada_saida():
    print("\n============================================================")
    print("=== ETAPA 5: GERENCIA DE ENTRADA E SAIDA (E/S) ===")
    print("============================================================")
    enviar_para_impressora("bilhete.txt", 0.5)
    enviar_para_impressora("relatorio.pdf", 1.2)
    enviar_para_impressora("contrato.docx", 0.8)


# =====================================================================
# EXECUCAO PRINCIPAL (RODA AS 5 ETAPAS EM SEQUENCIA)
# O "if __name__ == '__main__':" e obrigatorio ao usar multiprocessing,
# para que os processos filhos nao executem o programa inteiro de novo.
# =====================================================================

if __name__ == "__main__":
    print("############################################################")
    print("#     CENTRAL DE IMPRESSAO - SISTEMAS OPERACIONAIS         #")
    print("############################################################")

    etapa_1_ipc()
    etapa_2_semaforo()
    etapa_3_deadlock()
    etapa_4_memoria()
    etapa_5_entrada_saida()

    print("############################################################")
    print("#     TODAS AS 5 ETAPAS FORAM CONCLUIDAS COM SUCESSO!      #")
    print("############################################################")

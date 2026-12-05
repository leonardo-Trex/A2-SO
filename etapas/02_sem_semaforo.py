# 02_sem_semaforo.py - O Problema que o Semaforo Resolve
# A Central de Impressao so possui 2 impressoras fisicas.
# SEM semaforo, todas as 5 tarefas entram ao mesmo tempo sem nenhum controle,
# ultrapassando o limite de 2 impressoras (sobrecarga / falta de sincronizacao).

import threading
import time

LIMITE_IMPRESSORAS = 2
em_uso = 0  # Quantas impressoras estao sendo usadas ao mesmo tempo


def imprimir_sem_controle(nome):
    global em_uso

    # Sem semaforo, nenhuma tarefa espera: todas entram de uma vez!
    em_uso = em_uso + 1
    atual = em_uso
    aviso = ""
    if atual > LIMITE_IMPRESSORAS:
        aviso = "  <-- ERRO! Passou do limite de 2 impressoras!"

    print(f"[{nome}] >>> IMPRIMINDO agora (em uso: {atual}/{LIMITE_IMPRESSORAS}){aviso}")
    time.sleep(0.8)  # Simula o tempo da impressao

    em_uso = em_uso - 1
    print(f"[{nome}] <<< Terminou de imprimir.")


print("=== 2A. PROBLEMA SEM SEMAFORO (5 DOCS PARA APENAS 2 IMPRESSORAS) ===")
documentos = ["doc_1.pdf", "doc_2.pdf", "doc_3.pdf", "doc_4.pdf", "doc_5.pdf"]
threads = []

for doc in documentos:
    t = threading.Thread(target=imprimir_sem_controle, args=(doc,))
    threads.append(t)
    t.start()

for t in threads:
    t.join()

print("=== Problema: sem semaforo, todos imprimiram juntos e estouraram o limite! ===")

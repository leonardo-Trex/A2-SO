# 02_semaforo.py - Semaforos na Central de Impressao
# Em Sistemas Operacionais, um semaforo controla quantas tarefas podem usar
# um recurso limitado ao mesmo tempo. Aqui, o limite 2 significa 2 impressoras.

import threading
import time

# Semaforo com valor 2: no maximo 2 documentos imprimem ao mesmo tempo.
# Os demais documentos esperam ate uma impressora ficar livre.
impressoras = threading.Semaphore(2)


def imprimir_documento(nome, semaforo):
    print(f"[{nome}] Aguardando uma impressora livre...")
    semaforo.acquire()  # Pega 1 das 2 vagas (se estiver cheio, espera)

    print(f"[{nome}] >>> IMPRIMINDO agora (ocupou 1 impressora).")
    time.sleep(1.0)  # Simula o tempo que o documento leva para imprimir

    print(f"[{nome}] <<< Terminou e liberou a impressora.")
    semaforo.release()  # Devolve a vaga para o proximo documento esperar menos


print("=== 2. SEMAFOROS (LIMITE DE 2 IMPRESSORAS) ===")
documentos = ["doc_1.pdf", "doc_2.pdf", "doc_3.pdf", "doc_4.pdf", "doc_5.pdf"]
threads = []

# Cria e inicia 5 tarefas disputando apenas 2 impressoras.
for doc in documentos:
    t = threading.Thread(target=imprimir_documento, args=(doc, impressoras))
    threads.append(t)
    t.start()

# Espera todas as 5 impressoes terminarem.
for t in threads:
    t.join()

print("=== Todas as impressoes foram concluidas! ===")

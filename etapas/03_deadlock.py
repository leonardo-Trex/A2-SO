# 03_deadlock.py - Deadlock (Impasse) na Central de Impressao
# Deadlock acontece quando duas tarefas seguram um recurso cada e ficam
# esperando eternamente pelo recurso que esta com a outra (espera circular).

import threading
import time

# Dois recursos exclusivos da Central de Impressao protegidos por trava (Lock).
recurso_fila = threading.Lock()
recurso_log = threading.Lock()


def tarefa_impressao():
    recurso_fila.acquire()
    print("[Impressao] Travou 'recurso_fila'.")
    time.sleep(0.3)  # Da tempo para a outra tarefa travar 'recurso_log'

    print("[Impressao] Tentando pegar 'recurso_log'...")
    if recurso_log.acquire(timeout=1.5):  # timeout evita travar o terminal para sempre
        print("[Impressao] Conseguiu os dois recursos!")
        recurso_log.release()
    else:
        print("[Impressao] DEADLOCK! Nao conseguiu 'recurso_log' (esta com Auditoria).")
        time.sleep(0.2)  # Aguarda a outra tarefa tambem detectar o deadlock

    recurso_fila.release()


def tarefa_auditoria():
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
        time.sleep(0.2)  # Aguarda a outra tarefa tambem detectar o deadlock

    recurso_log.release()


print("=== 3. DEADLOCK (ESPERA CIRCULAR ENTRE DOIS RECURSOS) ===")
t1 = threading.Thread(target=tarefa_impressao)
t2 = threading.Thread(target=tarefa_auditoria)
t1.start()
t2.start()
t1.join()
t2.join()
print("=== Motivo do impasse: cada tarefa travou um recurso e pediu o outro em ordem inversa. ===")

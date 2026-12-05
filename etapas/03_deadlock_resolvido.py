# 03_deadlock_resolvido.py - Como Resolver (Prevenir) o Deadlock
# Solucao: definir uma ORDEM GLOBAL fixa para adquirir os recursos.
# Aqui, tanto Impressao quanto Auditoria sempre travam 'recurso_fila' primeiro
# e 'recurso_log' depois. Isso quebra a espera circular e impede o deadlock!

import threading
import time

# Os mesmos dois recursos exclusivos da Central de Impressao.
recurso_fila = threading.Lock()
recurso_log = threading.Lock()


def tarefa_impressao():
    # Ordem global: 1o recurso_fila -> 2o recurso_log
    recurso_fila.acquire()
    print("[Impressao] Travou 'recurso_fila'.")
    time.sleep(0.3)

    print("[Impressao] Pedindo 'recurso_log'...")
    recurso_log.acquire()
    print("[Impressao] Conseguiu os dois recursos! Imprimindo e gravando log...")
    time.sleep(0.3)

    # Libera os dois recursos para a proxima tarefa poder usar.
    recurso_log.release()
    recurso_fila.release()
    print("[Impressao] Liberou 'recurso_log' e 'recurso_fila'.")


def tarefa_auditoria():
    # Mesma ordem global: 1o recurso_fila -> 2o recurso_log (sem inverter!)
    print("[Auditoria] Pedindo 'recurso_fila'...")
    recurso_fila.acquire()
    print("[Auditoria] Travou 'recurso_fila'.")

    print("[Auditoria] Pedindo 'recurso_log'...")
    recurso_log.acquire()
    print("[Auditoria] Conseguiu os dois recursos! Fazendo auditoria...")
    time.sleep(0.3)

    recurso_log.release()
    recurso_fila.release()
    print("[Auditoria] Liberou 'recurso_log' e 'recurso_fila'.")


print("=== 3B. DEADLOCK RESOLVIDO (PREVENCAO POR ORDEM GLOBAL) ===")
t1 = threading.Thread(target=tarefa_impressao)
t2 = threading.Thread(target=tarefa_auditoria)
t1.start()
t2.start()
t1.join()
t2.join()
print("=== Sucesso! Seguindo a mesma ordem (fila -> log), o deadlock nunca acontece. ===")

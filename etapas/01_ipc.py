# 01_ipc.py - Comunicacao entre Processos (IPC) na Central de Impressao
# Em Sistemas Operacionais, cada processo tem sua propria memoria isolada.
# Para trocar dados entre processos diferentes, usamos IPC (aqui, uma Queue).

import multiprocessing
import time


def computador(fila):
    # Este processo envia os documentos para a fila compartilhada (IPC).
    arquivos = ["prova.pdf", "trabalho.docx", "slides.pdf"]
    for arquivo in arquivos:
        print(f"[Computador] Enviando '{arquivo}' para a fila...")
        fila.put(arquivo)  # Coloca o dado na fila para o outro processo ler
        time.sleep(0.5)

    print("[Computador] Todos os arquivos enviados. Avisando FIM.")
    fila.put("FIM")  # Sinal simples para encerrar o outro processo


def fila_impressao(fila):
    # Este processo fica lendo os dados enviados pelo processo 'computador'.
    while True:
        arquivo = fila.get()  # Espera chegar um dado enviado pelo outro processo
        if arquivo == "FIM":
            print("[Central] Sinal de FIM recebido. Encerrando.")
            break
        print(f"[Central] Recebeu '{arquivo}' e mandou imprimir!")
        time.sleep(0.3)


if __name__ == "__main__":
    print("=== 1. COMUNICACAO ENTRE PROCESSOS (IPC) ===")
    # A Queue e o canal gerenciado pelo SO para trocar mensagens entre processos.
    fila = multiprocessing.Queue()

    p1 = multiprocessing.Process(target=computador, args=(fila,))
    p2 = multiprocessing.Process(target=fila_impressao, args=(fila,))

    p1.start()
    p2.start()

    p1.join()
    p2.join()
    print("=== Fim da demonstracao de IPC ===")

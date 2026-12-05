# 05_entrada_saida.py - Gerencia de Entrada e Saida (E/S) na Central de Impressao
# E/S (Entrada e Saida) e a comunicacao do computador com dispositivos externos
# (como teclado, disco ou impressora). Dispositivos de E/S sao bem mais lentos
# que a CPU, entao o programa precisa aguardar o dispositivo concluir o trabalho.

import time


def enviar_para_impressora(arquivo, tempo_io):
    print(f"[E/S] Iniciando envio de '{arquivo}' para o dispositivo impressora...")
    print(f"[E/S] Aguardando a impressora processar ({tempo_io}s de espera de E/S)...")

    # Simula o tempo fisico que o hardware da impressora leva para imprimir.
    time.sleep(tempo_io)

    print(f"[E/S] Concluido! '{arquivo}' foi impresso com sucesso.\n")


print("=== 5. GERENCIA DE ENTRADA E SAIDA (E/S) ===\n")

# Cada documento leva um tempo diferente no dispositivo de saida (impressora).
enviar_para_impressora("bilhete.txt", 0.5)
enviar_para_impressora("relatorio.pdf", 1.5)
enviar_para_impressora("contrato.docx", 1.0)

print("=== Todos os envios de E/S para a impressora foram finalizados! ===")

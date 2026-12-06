# central_impressao_completa.py
# Fluxo completo e integrado de uma Central de Impressao demonstrando,
# em um unico pipeline coordenado, como um Sistema Operacional resolve
# corretamente os 5 problemas classicos:
#   1. Comunicacao entre Processos (IPC) -> multiprocessing.Process + Queue
#   2. Gerencia de Memoria               -> buffer de 64 MB com espera/liberacao
#   3. Semaforos                         -> Semaphore(2) para 2 impressoras fisicas
#   4. Prevencao de Deadlock             -> ordem global fixa (recurso_fila -> recurso_log)
#   5. Gerencia de Entrada e Saida (E/S) -> envio e espera pelo hardware de impressao
#
# Dica: execute com "--sem-cor" (ou NO_COLOR=1) para saida em texto puro.

import multiprocessing
import os
import sys
import threading
import time


# =====================================================================
# CONFIGURACOES DA CENTRAL DE IMPRESSAO
# =====================================================================

LIMITE_IMPRESSORAS = 2
MEMORIA_TOTAL_MB = 64
INTERVALO_ENVIO_SEG = 0.15
INTERVALO_AUDITORIA_SEG = 0.45
SINAL_FIM = "FIM"

DOCUMENTOS = [
    {"nome": "prova.pdf", "tamanho_mb": 20, "tempo_io": 1.0},
    {"nome": "apostila.pdf", "tamanho_mb": 30, "tempo_io": 1.2},
    {"nome": "tcc.pdf", "tamanho_mb": 25, "tempo_io": 0.9},
    {"nome": "contrato.docx", "tamanho_mb": 10, "tempo_io": 0.6},
    {"nome": "relatorio.pdf", "tamanho_mb": 20, "tempo_io": 0.7},
]


# =====================================================================
# FORMATACAO DE SAIDA NO TERMINAL (SEQUENCIAS DE ESCAPE ANSI + TABELA)
# =====================================================================

USAR_CORES = ("--sem-cor" not in sys.argv) and (os.environ.get("NO_COLOR") is None)

# Habilita sequencias ANSI no terminal do Windows (cmd / PowerShell).
if USAR_CORES and os.name == "nt":
    os.system("")

ANSI = {
    "RESET": "\033[0m",
    "NEGRITO": "\033[1m",
    "CINZA": "\033[90m",
    "BRANCO": "\033[97m",
    "BRANCO_B": "\033[1;97m",
    "CIANO": "\033[96m",
    "CIANO_B": "\033[1;96m",
    "MAGENTA": "\033[95m",
    "MAGENTA_B": "\033[1;95m",
    "AZUL": "\033[94m",
    "AZUL_B": "\033[1;94m",
    "VERDE": "\033[92m",
    "VERDE_B": "\033[1;92m",
    "AMARELO": "\033[93m",
    "AMARELO_B": "\033[1;93m",
    "VERMELHO_B": "\033[1;91m",
}

COR_MODULO = {
    "IPC": "CIANO_B",
    "MEMORIA": "MAGENTA_B",
    "SEMAFORO": "AZUL_B",
    "LOCKS": "BRANCO_B",
    "AUDITORIA": "AMARELO_B",
    "E/S": "VERDE_B",
}


def c(texto, estilo):
    """Envolve um texto ja alinhado com sequencias de escape ANSI."""
    if not USAR_CORES or not estilo or estilo not in ANSI:
        return texto
    return f"{ANSI[estilo]}{texto}{ANSI['RESET']}"


def imprimir_evento(lock_saida, inicio, modulo, alvo, status, detalhe, cor_status=None, cor_alvo="BRANCO"):
    tempo = c(f"{time.time() - inicio:5.2f}s", "CINZA")
    sep = c("|", "CINZA")
    col_modulo = c(f"{modulo:<9}", COR_MODULO.get(modulo))
    col_alvo = c(f"{alvo:<14}", cor_alvo)
    col_status = c(f"[{status}]".ljust(12), cor_status)

    linha = f" {tempo} {sep} {col_modulo} {sep} {col_alvo} {sep} {col_status} {detalhe}"
    with lock_saida:
        print(linha, flush=True)


def barra_memoria(livre_mb, total_mb, largura=10):
    usado = total_mb - livre_mb
    proporcao = usado / total_mb
    preenchido = round(proporcao * largura)
    vazio = largura - preenchido

    if proporcao >= 0.85:
        cor_cheio = "VERMELHO_B"
    elif proporcao >= 0.60:
        cor_cheio = "AMARELO_B"
    else:
        cor_cheio = "VERDE_B"

    bloco_cheio = c("#" * preenchido, cor_cheio)
    bloco_vazio = c("." * vazio, "CINZA")
    return f"{c('[', 'CINZA')}{bloco_cheio}{bloco_vazio}{c(']', 'CINZA')} livre: {c(f'{livre_mb:2d}/{total_mb} MB', 'BRANCO')}"


# =====================================================================
# PROCESSO 1 (REMETENTE): COMPUTADOR ENVIA DOCUMENTOS VIA IPC (QUEUE)
# =====================================================================

def processo_computador(fila_ipc, documentos, inicio, lock_saida):
    for doc in documentos:
        imprimir_evento(
            lock_saida,
            inicio,
            "IPC",
            doc["nome"],
            "ENVIO",
            f"Computador -> Fila IPC ({doc['tamanho_mb']} MB | E/S {doc['tempo_io']}s)",
            cor_status="CIANO",
        )
        fila_ipc.put(doc)
        time.sleep(INTERVALO_ENVIO_SEG)

    imprimir_evento(
        lock_saida,
        inicio,
        "IPC",
        "Computador",
        "FIM",
        f"Todos os {len(documentos)} documentos enviados; sinal '{SINAL_FIM}' na fila",
        cor_status="CIANO_B",
        cor_alvo="CIANO",
    )
    fila_ipc.put(SINAL_FIM)


# =====================================================================
# NUCLEO DA CENTRAL DE IMPRESSAO (RODA NO PROCESSO DESTINATARIO)
# Integra Gerencia de Memoria, Semaforo, Prevencao de Deadlock e E/S.
# =====================================================================

class CentralImpressao:
    def __init__(self, limite_impressoras, memoria_total_mb, inicio, lock_saida):
        self.inicio = inicio
        self.lock_saida = lock_saida
        self.limite_impressoras = limite_impressoras
        self.memoria_total = memoria_total_mb
        self.memoria_livre = memoria_total_mb

        # [2] GERENCIA DE MEMORIA: Condition bloqueia quando o buffer esta cheio
        # e acorda quem espera assim que outro documento libera espaco.
        self.cond_memoria = threading.Condition()
        self.esperas_memoria = 0

        # [3] SEMAFOROS: limita o acesso simultaneo as impressoras fisicas.
        self.semaforo_impressoras = threading.Semaphore(limite_impressoras)
        self.lock_impressoras = threading.Lock()
        self.impressoras_livres = [f"Impressora-{i}" for i in range(1, limite_impressoras + 1)]
        self.impressoras_em_uso = 0
        self.pico_impressoras = 0
        self.esperas_impressora = 0

        # [4] PREVENCAO DE DEADLOCK: dois recursos exclusivos sempre adquiridos
        # na MESMA ordem global: primeiro 'recurso_fila', depois 'recurso_log'.
        self.recurso_fila = threading.Lock()
        self.recurso_log = threading.Lock()
        self.fila_ativa = []
        self.log_eventos = []
        self.concluidos = []
        self.total_auditorias = 0

    def _evento(self, modulo, alvo, status, detalhe, cor_status=None, cor_alvo="BRANCO"):
        imprimir_evento(self.lock_saida, self.inicio, modulo, alvo, status, detalhe, cor_status, cor_alvo)

    # -----------------------------------------------------------------
    # [2] GERENCIA DE MEMORIA (BUFFER DE 64 MB)
    # -----------------------------------------------------------------
    def alocar_memoria(self, nome, tamanho_mb):
        with self.cond_memoria:
            if tamanho_mb > self.memoria_total:
                self._evento(
                    "MEMORIA",
                    nome,
                    "RECUSADO",
                    f"Exige {tamanho_mb} MB, acima do buffer total ({self.memoria_total} MB)",
                    cor_status="VERMELHO_B",
                )
                return False

            aguardou = False
            while tamanho_mb > self.memoria_livre:
                if not aguardou:
                    self.esperas_memoria += 1
                    aguardou = True
                    self._evento(
                        "MEMORIA",
                        nome,
                        "AGUARDANDO",
                        f"Precisa {tamanho_mb:2d} MB {c('|', 'CINZA')} {barra_memoria(self.memoria_livre, self.memoria_total)}",
                        cor_status="AMARELO_B",
                    )
                self.cond_memoria.wait()

            self.memoria_livre -= tamanho_mb
            self._evento(
                "MEMORIA",
                nome,
                "ALOCADO",
                f"{c(f'-{tamanho_mb:2d} MB', 'MAGENTA')}        {c('|', 'CINZA')} {barra_memoria(self.memoria_livre, self.memoria_total)}",
                cor_status="MAGENTA",
            )
            return True

    def liberar_memoria(self, nome, tamanho_mb):
        with self.cond_memoria:
            self.memoria_livre += tamanho_mb
            self._evento(
                "MEMORIA",
                nome,
                "LIBERADO",
                f"{c(f'+{tamanho_mb:2d} MB', 'VERDE')}        {c('|', 'CINZA')} {barra_memoria(self.memoria_livre, self.memoria_total)}",
                cor_status="MAGENTA",
            )
            self.cond_memoria.notify_all()

    # -----------------------------------------------------------------
    # [3] SEMAFORO (CONTROLE DAS 2 IMPRESSORAS FISICAS)
    # -----------------------------------------------------------------
    def adquirir_impressora(self, nome):
        if not self.semaforo_impressoras.acquire(blocking=False):
            with self.lock_impressoras:
                self.esperas_impressora += 1
            self._evento(
                "SEMAFORO",
                nome,
                "AGUARDANDO",
                f"Todas as {c(f'{self.limite_impressoras}/{self.limite_impressoras}', 'AMARELO_B')} impressoras ocupadas",
                cor_status="AMARELO_B",
            )
            self.semaforo_impressoras.acquire()

        with self.lock_impressoras:
            impressora = self.impressoras_livres.pop(0)
            self.impressoras_em_uso += 1
            if self.impressoras_em_uso > self.pico_impressoras:
                self.pico_impressoras = self.impressoras_em_uso
            em_uso = self.impressoras_em_uso

        self._evento(
            "SEMAFORO",
            nome,
            "OCUPADO",
            f"{c(impressora, 'AZUL_B')} (em uso: {c(f'{em_uso}/{self.limite_impressoras}', 'BRANCO')})",
            cor_status="AZUL",
        )
        return impressora

    def liberar_impressora(self, nome, impressora):
        with self.lock_impressoras:
            self.impressoras_livres.append(impressora)
            self.impressoras_em_uso -= 1
            em_uso = self.impressoras_em_uso

        self._evento(
            "SEMAFORO",
            nome,
            "LIBERADO",
            f"{c(impressora, 'AZUL')} (em uso: {c(f'{em_uso}/{self.limite_impressoras}', 'BRANCO')})",
            cor_status="AZUL",
        )
        self.semaforo_impressoras.release()

    # -----------------------------------------------------------------
    # [4] PREVENCAO DE DEADLOCK (ORDEM GLOBAL: recurso_fila -> recurso_log)
    # -----------------------------------------------------------------
    def registrar_inicio(self, nome, impressora):
        # Ordem global fixa: 1o recurso_fila -> 2o recurso_log.
        with self.recurso_fila:
            with self.recurso_log:
                self.fila_ativa.append(f"{nome} ({impressora})")
                self.log_eventos.append(f"INICIO: {nome} ({impressora})")
                self._evento(
                    "LOCKS",
                    nome,
                    "ORDEM OK",
                    c("Travou fila -> log e registrou inicio (sem deadlock)", "CINZA"),
                    cor_status="VERDE",
                )

    def registrar_conclusao(self, doc, impressora, tempo_total):
        # Mesma ordem global fixa: 1o recurso_fila -> 2o recurso_log.
        nome = doc["nome"]
        with self.recurso_fila:
            with self.recurso_log:
                item = f"{nome} ({impressora})"
                if item in self.fila_ativa:
                    self.fila_ativa.remove(item)
                self.log_eventos.append(f"FIM: {item}")
                self.concluidos.append(
                    {
                        "nome": nome,
                        "tamanho_mb": doc["tamanho_mb"],
                        "impressora": impressora,
                        "tempo_io": doc["tempo_io"],
                        "tempo_total": tempo_total,
                    }
                )

    def auditar_central(self, evento_encerrar):
        # A auditoria roda concorrentemente com as impressoes, mas segue a
        # MESMA ordem global (recurso_fila -> recurso_log), impedindo deadlock.
        while not evento_encerrar.wait(timeout=INTERVALO_AUDITORIA_SEG):
            with self.recurso_fila:
                time.sleep(0.03)
                with self.recurso_log:
                    self.total_auditorias += 1
                    nomes_ativos = [item.split(" (")[0] for item in self.fila_ativa]
                    ativas = ", ".join(nomes_ativos) if nomes_ativos else "nenhuma"
                    total_concluidos = len(self.concluidos)
                    total_eventos = len(self.log_eventos)
            self._evento(
                "AUDITORIA",
                f"Auditoria #{self.total_auditorias}",
                "FILA->LOG",
                f"Ativas: {c(ativas, 'AMARELO')} {c('|', 'CINZA')} Concluidas: {total_concluidos} {c('|', 'CINZA')} Log: {total_eventos}",
                cor_status="AMARELO_B",
                cor_alvo="AMARELO",
            )

    # -----------------------------------------------------------------
    # [5] GERENCIA DE ENTRADA E SAIDA (E/S NO DISPOSITIVO FISICO)
    # -----------------------------------------------------------------
    def executar_es(self, nome, impressora, tempo_io):
        self._evento(
            "E/S",
            nome,
            "IMPRIMINDO",
            f"{c(impressora, 'VERDE')} (espera de hardware: {tempo_io:.1f}s)",
            cor_status="VERDE",
        )
        time.sleep(tempo_io)
        self._evento(
            "E/S",
            nome,
            "CONCLUIDO",
            f"{c(impressora, 'VERDE_B')} finalizou a impressao fisica",
            cor_status="VERDE_B",
        )

    # -----------------------------------------------------------------
    # FLUXO COMPLETO DE UM DOCUMENTO NA CENTRAL
    # Memoria -> Semaforo -> Locks (ordem global) -> E/S -> Liberacoes
    # -----------------------------------------------------------------
    def processar_documento(self, doc):
        inicio_doc = time.time()
        nome = doc["nome"]
        tamanho_mb = doc["tamanho_mb"]
        tempo_io = doc["tempo_io"]

        if not self.alocar_memoria(nome, tamanho_mb):
            return

        impressora = None
        try:
            impressora = self.adquirir_impressora(nome)
            self.registrar_inicio(nome, impressora)
            self.executar_es(nome, impressora, tempo_io)
            self.registrar_conclusao(doc, impressora, time.time() - inicio_doc)
        finally:
            if impressora is not None:
                self.liberar_impressora(nome, impressora)
            self.liberar_memoria(nome, tamanho_mb)

    def exibir_resumo(self):
        separador = c("=" * 84, "CIANO")
        linha_div = c("-" * 84, "CINZA")
        ok = c("[OK]", "VERDE_B")
        sep = c("|", "CINZA")

        with self.lock_saida:
            print(f"\n{separador}")
            print(c(" RESUMO FINAL DA CENTRAL DE IMPRESSAO (FLUXO CORRETO)", "BRANCO_B"))
            print(separador)
            print(
                f"  {ok} {c('1. IPC (Queue)      ', 'CIANO_B')}: "
                f"{len(self.concluidos)} documentos transferidos entre processos"
            )
            print(
                f"  {ok} {c('2. Memoria (Buffer) ', 'MAGENTA_B')}: "
                f"{self.memoria_livre}/{self.memoria_total} MB livres "
                f"(0 MB vazados | {self.esperas_memoria} espera(s) por espaco)"
            )
            print(
                f"  {ok} {c('3. Semaforo         ', 'AZUL_B')}: "
                f"pico de {self.pico_impressoras}/{self.limite_impressoras} "
                f"impressoras simultaneas ({self.esperas_impressora} espera(s) por vaga)"
            )
            print(
                f"  {ok} {c('4. Deadlock Evitado ', 'AMARELO_B')}: "
                f"{self.total_auditorias} auditoria(s) concorrente(s) sem impasse "
                f"(fila -> log | {len(self.log_eventos)} eventos)"
            )
            print(
                f"  {ok} {c('5. Entrada e Saida  ', 'VERDE_B')}: "
                f"todas as impressoes fisicas concluidas em paralelo"
            )
            print(linha_div)
            print(
                f"  {c('ORDEM'.ljust(6), 'BRANCO_B')} {sep} "
                f"{c('DOCUMENTO'.ljust(15), 'BRANCO_B')} {sep} "
                f"{c('TAMANHO'.ljust(8), 'BRANCO_B')} {sep} "
                f"{c('IMPRESSORA'.ljust(13), 'BRANCO_B')} {sep} "
                f"{c('E/S'.ljust(6), 'BRANCO_B')} {sep} "
                f"{c('TEMPO TOTAL', 'BRANCO_B')}"
            )
            print(linha_div)
            for idx, item in enumerate(self.concluidos, start=1):
                col_idx = f"{idx:<6}"
                col_doc = f"{item['nome']:<15}"
                col_tam = f"{item['tamanho_mb']:>4} MB "
                col_imp = f"{item['impressora']:<13}"
                col_es = f"{item['tempo_io']:>4.1f}s "
                col_tot = f"{item['tempo_total']:>5.2f}s"
                print(
                    f"  {c(col_idx, 'CINZA')} {sep} "
                    f"{c(col_doc, 'BRANCO')} {sep} "
                    f"{c(col_tam, 'MAGENTA')} {sep} "
                    f"{c(col_imp, 'AZUL')} {sep} "
                    f"{c(col_es, 'VERDE')} {sep} "
                    f"{c(col_tot, 'BRANCO_B')}"
                )
            print(f"{separador}\n", flush=True)


# =====================================================================
# PROCESSO 2 (DESTINATARIO): CENTRAL RECEBE VIA IPC E ORQUESTRA O FLUXO
# =====================================================================

def processo_central_impressao(fila_ipc, inicio, lock_saida):
    central = CentralImpressao(LIMITE_IMPRESSORAS, MEMORIA_TOTAL_MB, inicio, lock_saida)

    evento_encerrar = threading.Event()
    thread_auditoria = threading.Thread(
        target=central.auditar_central,
        args=(evento_encerrar,),
        name="Auditoria",
    )
    thread_auditoria.start()

    threads_documentos = []

    while True:
        mensagem = fila_ipc.get()
        if mensagem == SINAL_FIM:
            central._evento(
                "IPC",
                "Central",
                "FIM",
                "Sinal recebido; aguardando conclusao das impressoes em andamento",
                cor_status="CIANO_B",
                cor_alvo="CIANO",
            )
            break

        central._evento(
            "IPC",
            mensagem["nome"],
            "RECEBIDO",
            "Central recebeu da fila IPC e iniciou processamento",
            cor_status="CIANO",
        )
        t = threading.Thread(
            target=central.processar_documento,
            args=(mensagem,),
            name=f"Doc-{mensagem['nome']}",
        )
        threads_documentos.append(t)
        t.start()

    for t in threads_documentos:
        t.join()

    evento_encerrar.set()
    thread_auditoria.join()

    central.exibir_resumo()


# =====================================================================
# EXECUCAO PRINCIPAL
# =====================================================================

def exibir_cabecalho():
    separador = c("=" * 84, "CIANO")
    linha_div = c("-" * 84, "CINZA")
    sep = c("|", "CINZA")

    print(separador)
    print(c(" CENTRAL DE IMPRESSAO - SISTEMAS OPERACIONAIS (FLUXO INTEGRADO CORRETO)", "BRANCO_B"))
    print(separador)
    print(
        f" {c('Impressoras:', 'AZUL_B')} {LIMITE_IMPRESSORAS} (Semaphore) {sep} "
        f"{c('Buffer:', 'MAGENTA_B')} {MEMORIA_TOTAL_MB} MB (Condition) {sep} "
        f"{c('Locks:', 'AMARELO_B')} ordem global (fila -> log)"
    )
    print(linha_div)
    print(
        f" {c('TEMPO'.ljust(6), 'BRANCO_B')} {sep} "
        f"{c('MODULO'.ljust(9), 'BRANCO_B')} {sep} "
        f"{c('ALVO'.ljust(14), 'BRANCO_B')} {sep} "
        f"{c('STATUS'.ljust(12), 'BRANCO_B')} {c('DETALHE', 'BRANCO_B')}"
    )
    print(linha_div, flush=True)


if __name__ == "__main__":
    exibir_cabecalho()

    inicio = time.time()
    fila_ipc = multiprocessing.Queue()
    lock_saida = multiprocessing.Lock()

    p_computador = multiprocessing.Process(
        target=processo_computador,
        args=(fila_ipc, DOCUMENTOS, inicio, lock_saida),
    )
    p_central = multiprocessing.Process(
        target=processo_central_impressao,
        args=(fila_ipc, inicio, lock_saida),
    )

    p_central.start()
    p_computador.start()

    p_computador.join()
    p_central.join()

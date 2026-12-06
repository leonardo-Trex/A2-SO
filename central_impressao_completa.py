# central_impressao_completa.py
# Fluxo completo e integrado de uma Central de Impressao demonstrando,
# em um unico pipeline coordenado, como um Sistema Operacional resolve
# corretamente os 5 problemas classicos:
#   1. Comunicacao entre Processos (IPC) -> multiprocessing.Process + Queue
#   2. Gerencia de Memoria               -> buffer de 64 MB com espera/liberacao
#   3. Semaforos                         -> Semaphore(2) para 2 impressoras fisicas
#   4. Prevencao de Deadlock             -> ordem global fixa (recurso_fila -> recurso_log)
#   5. Gerencia de Entrada e Saida (E/S) -> envio e espera pelo hardware de impressao

import multiprocessing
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


def formatar_tempo(inicio):
    return f"{time.time() - inicio:5.2f}s"


# =====================================================================
# PROCESSO 1 (REMETENTE): COMPUTADOR ENVIA DOCUMENTOS VIA IPC (QUEUE)
# Processos distintos possuem memorias isoladas; a Queue gerenciada
# pelo SO e o canal seguro para transferir os pedidos de impressao.
# =====================================================================

def processo_computador(fila_ipc, documentos, inicio):
    print(f"[{formatar_tempo(inicio)}] [IPC / Computador] Iniciando envio de {len(documentos)} documentos...", flush=True)

    for doc in documentos:
        print(
            f"[{formatar_tempo(inicio)}] [IPC / Computador] Enviando '{doc['nome']}' "
            f"({doc['tamanho_mb']} MB, E/S {doc['tempo_io']}s) para a fila...",
            flush=True,
        )
        fila_ipc.put(doc)
        time.sleep(INTERVALO_ENVIO_SEG)

    print(f"[{formatar_tempo(inicio)}] [IPC / Computador] Todos os documentos enviados. Enviando sinal '{SINAL_FIM}'.", flush=True)
    fila_ipc.put(SINAL_FIM)


# =====================================================================
# NUCLEO DA CENTRAL DE IMPRESSAO (RODA NO PROCESSO DESTINATARIO)
# Integra Gerencia de Memoria, Semaforo, Prevencao de Deadlock e E/S.
# =====================================================================

class CentralImpressao:
    def __init__(self, limite_impressoras, memoria_total_mb, inicio):
        self.inicio = inicio
        self.limite_impressoras = limite_impressoras
        self.memoria_total = memoria_total_mb
        self.memoria_livre = memoria_total_mb

        # [2] GERENCIA DE MEMORIA: Condition bloqueia pedidos quando o buffer
        # esta cheio e acorda quem espera assim que memoria e liberada.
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

        # Lock auxiliar apenas para evitar linhas misturadas no terminal.
        self.lock_saida = threading.Lock()

    def _log(self, mensagem):
        with self.lock_saida:
            print(f"[{formatar_tempo(self.inicio)}] {mensagem}", flush=True)

    # -----------------------------------------------------------------
    # [2] GERENCIA DE MEMORIA (BUFFER DE 64 MB)
    # -----------------------------------------------------------------
    def alocar_memoria(self, nome, tamanho_mb):
        with self.cond_memoria:
            if tamanho_mb > self.memoria_total:
                self._log(
                    f"[Memoria] RECUSADO '{nome}': precisa de {tamanho_mb} MB, "
                    f"mas o buffer total e de apenas {self.memoria_total} MB."
                )
                return False

            aguardou = False
            while tamanho_mb > self.memoria_livre:
                if not aguardou:
                    self.esperas_memoria += 1
                    aguardou = True
                self._log(
                    f"[Memoria] '{nome}' precisa de {tamanho_mb} MB, mas ha apenas "
                    f"{self.memoria_livre}/{self.memoria_total} MB livres. Aguardando liberacao..."
                )
                self.cond_memoria.wait()

            self.memoria_livre -= tamanho_mb
            self._log(
                f"[Memoria] OK! '{nome}' alocou {tamanho_mb} MB no buffer "
                f"(livre: {self.memoria_livre}/{self.memoria_total} MB)."
            )
            return True

    def liberar_memoria(self, nome, tamanho_mb):
        with self.cond_memoria:
            self.memoria_livre += tamanho_mb
            self._log(
                f"[Memoria] '{nome}' liberou {tamanho_mb} MB do buffer "
                f"(livre: {self.memoria_livre}/{self.memoria_total} MB)."
            )
            # Acorda documentos que estavam esperando espaco no buffer.
            self.cond_memoria.notify_all()

    # -----------------------------------------------------------------
    # [3] SEMAFORO (CONTROLE DAS 2 IMPRESSORAS FISICAS)
    # -----------------------------------------------------------------
    def adquirir_impressora(self, nome):
        # Tenta pegar sem bloquear primeiro apenas para informar se entrou em espera.
        if not self.semaforo_impressoras.acquire(blocking=False):
            with self.lock_impressoras:
                self.esperas_impressora += 1
            self._log(
                f"[Semaforo] '{nome}' aguardando uma impressora livre "
                f"(todas as {self.limite_impressoras} ocupadas)..."
            )
            self.semaforo_impressoras.acquire()

        with self.lock_impressoras:
            impressora = self.impressoras_livres.pop(0)
            self.impressoras_em_uso += 1
            if self.impressoras_em_uso > self.pico_impressoras:
                self.pico_impressoras = self.impressoras_em_uso
            em_uso = self.impressoras_em_uso

        self._log(
            f"[Semaforo] '{nome}' ocupou {impressora} "
            f"(em uso: {em_uso}/{self.limite_impressoras})."
        )
        return impressora

    def liberar_impressora(self, nome, impressora):
        with self.lock_impressoras:
            self.impressoras_livres.append(impressora)
            self.impressoras_em_uso -= 1
            em_uso = self.impressoras_em_uso

        self._log(
            f"[Semaforo] '{nome}' liberou {impressora} "
            f"(em uso: {em_uso}/{self.limite_impressoras})."
        )
        self.semaforo_impressoras.release()

    # -----------------------------------------------------------------
    # [4] PREVENCAO DE DEADLOCK (ORDEM GLOBAL: recurso_fila -> recurso_log)
    # -----------------------------------------------------------------
    def registrar_inicio(self, nome, impressora):
        # Ordem global fixa: 1o recurso_fila -> 2o recurso_log.
        with self.recurso_fila:
            with self.recurso_log:
                item = f"{nome} ({impressora})"
                self.fila_ativa.append(item)
                self.log_eventos.append(f"INICIO: {item}")
                self._log(
                    f"[Locks / Ordem Global] '{nome}' entrou na fila ativa e no log "
                    f"(fila -> log, sem deadlock)."
                )

    def registrar_conclusao(self, nome, impressora):
        # Mesma ordem global fixa: 1o recurso_fila -> 2o recurso_log.
        with self.recurso_fila:
            with self.recurso_log:
                item = f"{nome} ({impressora})"
                if item in self.fila_ativa:
                    self.fila_ativa.remove(item)
                self.log_eventos.append(f"FIM: {item}")
                self.concluidos.append(item)

    def auditar_central(self, evento_encerrar):
        # A auditoria roda concorrentemente com as impressoes, mas segue a
        # MESMA ordem global (recurso_fila -> recurso_log), impedindo deadlock.
        while not evento_encerrar.wait(timeout=INTERVALO_AUDITORIA_SEG):
            with self.recurso_fila:
                time.sleep(0.03)  # Simula tempo de leitura mantendo os dois recursos em ordem segura
                with self.recurso_log:
                    self.total_auditorias += 1
                    ativas = list(self.fila_ativa)
                    total_concluidos = len(self.concluidos)
                    total_eventos = len(self.log_eventos)
            self._log(
                f"[Auditoria #{self.total_auditorias} | fila -> log] "
                f"Em impressao: {ativas if ativas else 'nenhum'} | "
                f"Concluidos: {total_concluidos} | Eventos no log: {total_eventos}"
            )

    # -----------------------------------------------------------------
    # [5] GERENCIA DE ENTRADA E SAIDA (E/S NO DISPOSITIVO FISICO)
    # -----------------------------------------------------------------
    def executar_es(self, nome, impressora, tempo_io):
        self._log(
            f"[E/S | {impressora}] >>> Enviando '{nome}' ao dispositivo "
            f"(espera de hardware: {tempo_io}s)..."
        )
        time.sleep(tempo_io)
        self._log(f"[E/S | {impressora}] <<< Impressao fisica de '{nome}' concluida!")

    # -----------------------------------------------------------------
    # FLUXO COMPLETO DE UM DOCUMENTO NA CENTRAL
    # Memoria -> Semaforo -> Locks (ordem global) -> E/S -> Liberacoes
    # -----------------------------------------------------------------
    def processar_documento(self, doc):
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
            self.registrar_conclusao(nome, impressora)
        finally:
            if impressora is not None:
                self.liberar_impressora(nome, impressora)
            self.liberar_memoria(nome, tamanho_mb)

    def exibir_resumo(self):
        print("\n============================================================", flush=True)
        print("=== RESUMO FINAL DA CENTRAL DE IMPRESSAO (FLUXO CORRETO) ===", flush=True)
        print("============================================================", flush=True)
        print(f"  1. IPC (Queue):         {len(self.concluidos)} documentos recebidos e processados", flush=True)
        print(
            f"  2. Gerencia de Memoria: {self.memoria_livre}/{self.memoria_total} MB livres ao final "
            f"(0 MB vazados; {self.esperas_memoria} espera(s) por buffer)",
            flush=True,
        )
        print(
            f"  3. Semaforo:            pico de {self.pico_impressoras}/{self.limite_impressoras} impressoras "
            f"simultaneas ({self.esperas_impressora} espera(s) por vaga)",
            flush=True,
        )
        print(
            f"  4. Prevencao Deadlock:  {self.total_auditorias} auditoria(s) concorrente(s) sem impasse "
            f"(ordem global: recurso_fila -> recurso_log; {len(self.log_eventos)} eventos no log)",
            flush=True,
        )
        print(f"  5. Historico de E/S:    {', '.join(self.concluidos)}", flush=True)
        print("============================================================\n", flush=True)


# =====================================================================
# PROCESSO 2 (DESTINATARIO): CENTRAL RECEBE VIA IPC E ORQUESTRA O FLUXO
# =====================================================================

def processo_central_impressao(fila_ipc, inicio):
    central = CentralImpressao(LIMITE_IMPRESSORAS, MEMORIA_TOTAL_MB, inicio)

    # Inicia a thread de auditoria concorrente para provar ausencia de deadlock.
    evento_encerrar = threading.Event()
    thread_auditoria = threading.Thread(
        target=central.auditar_central,
        args=(evento_encerrar,),
        name="Auditoria",
    )
    thread_auditoria.start()

    threads_documentos = []

    while True:
        mensagem = fila_ipc.get()  # Espera bloqueante ate o Computador enviar um item via IPC
        if mensagem == SINAL_FIM:
            central._log(f"[IPC / Central] Sinal '{SINAL_FIM}' recebido. Aguardando impressoes pendentes...")
            break

        central._log(
            f"[IPC / Central] Recebeu '{mensagem['nome']}' "
            f"({mensagem['tamanho_mb']} MB, E/S {mensagem['tempo_io']}s)."
        )
        t = threading.Thread(
            target=central.processar_documento,
            args=(mensagem,),
            name=f"Doc-{mensagem['nome']}",
        )
        threads_documentos.append(t)
        t.start()

    # Aguarda todos os documentos finalizarem e encerra a auditoria com seguranca.
    for t in threads_documentos:
        t.join()

    evento_encerrar.set()
    thread_auditoria.join()

    central.exibir_resumo()


# =====================================================================
# EXECUCAO PRINCIPAL
# =====================================================================

if __name__ == "__main__":
    print("############################################################")
    print("#  CENTRAL DE IMPRESSAO - FLUXO INTEGRADO DE SO (CORRETO)  #")
    print("############################################################")
    print(f"Configuracao: {LIMITE_IMPRESSORAS} impressoras (Semaphore) | Buffer de {MEMORIA_TOTAL_MB} MB | Ordem global de locks\n")

    inicio = time.time()
    fila_ipc = multiprocessing.Queue()

    p_computador = multiprocessing.Process(
        target=processo_computador,
        args=(fila_ipc, DOCUMENTOS, inicio),
    )
    p_central = multiprocessing.Process(
        target=processo_central_impressao,
        args=(fila_ipc, inicio),
    )

    p_central.start()
    p_computador.start()

    p_computador.join()
    p_central.join()

    print("############################################################")
    print("#      FLUXO COMPLETO ENCERRADO SEM ERROS OU DEADLOCK!     #")
    print("############################################################")

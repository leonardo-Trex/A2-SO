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
# FORMATACAO DE SAIDA NO TERMINAL (PALETA 256 CORES ANSI POR GRUPO)
# Usa codigos 256 cores (38;5;N / 48;5;N) para evitar que temas do
# terminal (ex.: Solarized) convertam cores 90-97 em tons de cinza.
# =====================================================================

USAR_CORES = ("--sem-cor" not in sys.argv) and (os.environ.get("NO_COLOR") is None)

# Habilita sequencias ANSI no terminal do Windows (cmd / PowerShell).
if USAR_CORES and os.name == "nt":
    os.system("")

ANSI = {
    "RESET": "\033[0m",
    "NEGRITO": "\033[1m",
    "BORDA": "\033[1;38;5;39m",
    # Cores fortes de linha inteira (paleta fixa de 256 cores, sem cinza)
    "CIANO_B": "\033[1;38;5;38m",       # Ciano forte (#00afd7)
    "MAGENTA_B": "\033[1;38;5;200m",    # Magenta vibrante (#ff00d7)
    "AZUL_B": "\033[1;38;5;33m",        # Azul royal forte (#0087ff)
    "VERMELHO_B": "\033[1;38;5;196m",   # Vermelho vivo (#ff0000)
    "AMARELO_B": "\033[1;38;5;214m",    # Ambar / ouro forte (#ffaf00)
    "VERDE_B": "\033[1;38;5;40m",       # Verde esmeralda forte (#00d700)
    # Badges com fundo solido forte e alto contraste
    "BG_CIANO": "\033[1;38;5;231;48;5;31m",
    "BG_MAGENTA": "\033[1;38;5;231;48;5;127m",
    "BG_AZUL": "\033[1;38;5;231;48;5;26m",
    "BG_VERMELHO": "\033[1;38;5;231;48;5;160m",
    "BG_AMARELO": "\033[1;38;5;16;48;5;214m",
    "BG_VERDE": "\033[1;38;5;231;48;5;28m",
}

ESTILO_MODULO = {
    "IPC": {"badge": "BG_CIANO", "linha": "CIANO_B"},
    "MEMORIA": {"badge": "BG_MAGENTA", "linha": "MAGENTA_B"},
    "SEMAFORO": {"badge": "BG_AZUL", "linha": "AZUL_B"},
    "LOCKS": {"badge": "BG_VERMELHO", "linha": "VERMELHO_B"},
    "AUDITORIA": {"badge": "BG_AMARELO", "linha": "AMARELO_B"},
    "E/S": {"badge": "BG_VERDE", "linha": "VERDE_B"},
}


def c(texto, estilo):
    """Envolve um texto com sequencias de escape ANSI."""
    if not USAR_CORES or not estilo or estilo not in ANSI:
        return texto
    return f"{ANSI[estilo]}{texto}{ANSI['RESET']}"


def imprimir_evento(lock_saida, inicio, modulo, alvo, status, detalhe):
    tempo = f"{time.time() - inicio:5.2f}s"
    col_modulo = f" {modulo:<9} "
    col_alvo = f"{alvo:<14}"
    col_status = f"[{status}]".ljust(12)

    estilo = ESTILO_MODULO.get(modulo)
    if USAR_CORES and estilo:
        cor_linha = ANSI[estilo["linha"]]
        cor_badge = ANSI[estilo["badge"]]
        reset = ANSI["RESET"]
        linha = (
            f"{cor_linha} {tempo} | {cor_badge}{col_modulo}{reset}"
            f"{cor_linha} | {col_alvo} | {col_status} {detalhe}{reset}"
        )
    else:
        linha = f" {tempo} | {col_modulo} | {col_alvo} | {col_status} {detalhe}"

    with lock_saida:
        print(linha, flush=True)


def barra_memoria(livre_mb, total_mb, largura=10):
    usado = total_mb - livre_mb
    preenchido = round((usado / total_mb) * largura)
    vazio = largura - preenchido
    return f"[{'#' * preenchido}{'-' * vazio}] livre: {livre_mb:2d}/{total_mb} MB"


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

    def _evento(self, modulo, alvo, status, detalhe):
        imprimir_evento(self.lock_saida, self.inicio, modulo, alvo, status, detalhe)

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
                        f"Precisa {tamanho_mb:2d} MB | {barra_memoria(self.memoria_livre, self.memoria_total)}",
                    )
                self.cond_memoria.wait()

            self.memoria_livre -= tamanho_mb
            self._evento(
                "MEMORIA",
                nome,
                "ALOCADO",
                f"-{tamanho_mb:2d} MB        | {barra_memoria(self.memoria_livre, self.memoria_total)}",
            )
            return True

    def liberar_memoria(self, nome, tamanho_mb):
        with self.cond_memoria:
            self.memoria_livre += tamanho_mb
            self._evento(
                "MEMORIA",
                nome,
                "LIBERADO",
                f"+{tamanho_mb:2d} MB        | {barra_memoria(self.memoria_livre, self.memoria_total)}",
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
                f"Todas as {self.limite_impressoras}/{self.limite_impressoras} impressoras ocupadas",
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
            f"{impressora} (em uso: {em_uso}/{self.limite_impressoras})",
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
            f"{impressora} (em uso: {em_uso}/{self.limite_impressoras})",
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
                    "Travou fila -> log e registrou inicio (sem deadlock)",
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
                f"Ativas: {ativas} | Concluidas: {total_concluidos} | Log: {total_eventos}",
            )

    # -----------------------------------------------------------------
    # [5] GERENCIA DE ENTRADA E SAIDA (E/S NO DISPOSITIVO FISICO)
    # -----------------------------------------------------------------
    def executar_es(self, nome, impressora, tempo_io):
        self._evento(
            "E/S",
            nome,
            "IMPRIMINDO",
            f"{impressora} (espera de hardware: {tempo_io:.1f}s)",
        )
        time.sleep(tempo_io)
        self._evento(
            "E/S",
            nome,
            "CONCLUIDO",
            f"{impressora} finalizou a impressao fisica",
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

    def _linha_resumo(self, modulo, titulo, texto):
        estilo = ESTILO_MODULO[modulo]
        badge = f" {titulo:<19} "
        if USAR_CORES:
            cor_linha = ANSI[estilo["linha"]]
            cor_badge = ANSI[estilo["badge"]]
            reset = ANSI["RESET"]
            return f"{cor_linha}  [OK] {cor_badge}{badge}{reset}{cor_linha} : {texto}{reset}"
        return f"  [OK] {badge} : {texto}"

    def exibir_resumo(self):
        separador = c("=" * 88, "BORDA")
        linha_div = c("-" * 88, "BORDA")

        with self.lock_saida:
            print(f"\n{separador}")
            print(c(" RESUMO FINAL DA CENTRAL DE IMPRESSAO (FLUXO CORRETO)", "NEGRITO"))
            print(separador)
            print(
                self._linha_resumo(
                    "IPC",
                    "1. IPC (Queue)",
                    f"{len(self.concluidos)} documentos transferidos entre processos",
                )
            )
            print(
                self._linha_resumo(
                    "MEMORIA",
                    "2. Memoria (Buffer)",
                    f"{self.memoria_livre}/{self.memoria_total} MB livres "
                    f"(0 MB vazados | {self.esperas_memoria} espera(s) por espaco)",
                )
            )
            print(
                self._linha_resumo(
                    "SEMAFORO",
                    "3. Semaforo",
                    f"pico de {self.pico_impressoras}/{self.limite_impressoras} "
                    f"impressoras simultaneas ({self.esperas_impressora} espera(s) por vaga)",
                )
            )
            print(
                self._linha_resumo(
                    "LOCKS",
                    "4. Deadlock Evitado",
                    f"{self.total_auditorias} auditoria(s) concorrente(s) sem impasse "
                    f"(fila -> log | {len(self.log_eventos)} eventos)",
                )
            )
            print(
                self._linha_resumo(
                    "E/S",
                    "5. Entrada e Saida",
                    "todas as impressoes fisicas concluidas em paralelo",
                )
            )
            print(linha_div)
            print(
                c(
                    f"  {'ORDEM':<6} | {'DOCUMENTO':<15} | {'TAMANHO':<8} | "
                    f"{'IMPRESSORA':<13} | {'E/S':<6} | TEMPO TOTAL",
                    "NEGRITO",
                )
            )
            print(linha_div)
            for idx, item in enumerate(self.concluidos, start=1):
                linha_doc = (
                    f"  {idx:<6} | {item['nome']:<15} | {item['tamanho_mb']:>4} MB  | "
                    f"{item['impressora']:<13} | {item['tempo_io']:>4.1f}s  | {item['tempo_total']:>5.2f}s"
                )
                print(c(linha_doc, "VERDE_B"))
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
            )
            break

        central._evento(
            "IPC",
            mensagem["nome"],
            "RECEBIDO",
            "Central recebeu da fila IPC e iniciou processamento",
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
    separador = c("=" * 88, "BORDA")
    linha_div = c("-" * 88, "BORDA")

    print(separador)
    print(c(" CENTRAL DE IMPRESSAO - SISTEMAS OPERACIONAIS (FLUXO INTEGRADO CORRETO)", "NEGRITO"))
    print(separador)
    print(
        f" {c(' IPC ', 'BG_CIANO')} {c('Queue', 'CIANO_B')}  "
        f"{c(' MEMORIA ', 'BG_MAGENTA')} {c(f'{MEMORIA_TOTAL_MB} MB', 'MAGENTA_B')}  "
        f"{c(' SEMAFORO ', 'BG_AZUL')} {c(f'{LIMITE_IMPRESSORAS} imp.', 'AZUL_B')}  "
        f"{c(' LOCKS ', 'BG_VERMELHO')} {c('fila->log', 'VERMELHO_B')}  "
        f"{c(' AUDITORIA ', 'BG_AMARELO')} {c('ativa', 'AMARELO_B')}  "
        f"{c(' E/S ', 'BG_VERDE')} {c('paralelo', 'VERDE_B')}"
    )
    print(linha_div)
    print(
        c(
            f" {'TEMPO':<6} | {'MODULO':<11} | {'ALVO':<14} | {'STATUS':<12} DETALHE",
            "NEGRITO",
        )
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

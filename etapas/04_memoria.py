# 04_memoria.py - Gerencia de Memoria na Central de Impressao
# Em Sistemas Operacionais, a memoria RAM e limitada. A central precisa
# verificar se ha espaco livre antes de carregar um documento e liberar
# a memoria quando a impressao termina.

memoria_livre = 64  # Memoria total disponivel na central (em MB)


def alocar_memoria(documento, tamanho):
    global memoria_livre
    print(f"[Alocar] '{documento}' precisa de {tamanho} MB (livre: {memoria_livre} MB).")

    if tamanho <= memoria_livre:
        memoria_livre = memoria_livre - tamanho
        print(f"  -> OK! '{documento}' entrou na memoria. Espaco restante: {memoria_livre} MB.\n")
        return True
    else:
        print(f"  -> FALHOU! Nao ha memoria suficiente para '{documento}'.\n")
        return False


def liberar_memoria(documento, tamanho):
    global memoria_livre
    memoria_livre = memoria_livre + tamanho
    print(f"[Liberar] '{documento}' terminou e devolveu {tamanho} MB. Espaco livre: {memoria_livre} MB.\n")


print("=== 4. GERENCIA DE MEMORIA (BUFFER DE 64 MB) ===\n")

# Chegam documentos de tamanhos diferentes disputando os 64 MB.
alocar_memoria("prova.pdf", 20)     # Cabe: sobram 44 MB
alocar_memoria("apostila.pdf", 30)  # Cabe: sobram 14 MB
alocar_memoria("tcc.pdf", 25)       # Nao cabe: precisa de 25 MB e so ha 14 MB

# Apos concluir um documento, o SO devolve a memoria para uso futuro.
liberar_memoria("prova.pdf", 20)    # Agora ha 34 MB livres

# Tentando novamente: agora o documento cabe na memoria liberada.
alocar_memoria("tcc.pdf", 25)       # Cabe: sobram 9 MB

print(f"=== Fim: memoria livre final = {memoria_livre} MB ===")

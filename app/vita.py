from sqlalchemy import text
import unicodedata
import re
import difflib

# --- 1. LIMPA O TEXTO: tira acento, maiúscula, pontuação ---
def limpar(texto: str):
    texto = texto.lower().strip()
    texto = ''.join(c for c in unicodedata.normalize('NFD', texto) if unicodedata.category(c) != 'Mn')
    texto = re.sub(r'[^a-z0-9 ]', ' ', texto)
    texto = re.sub(r'\s+', ' ', texto).strip()
    return texto

# --- 2. VERIFICA SE A PALAVRA TÁ PARECIDA, MESMO COM ERRO DE LETRA ---
# Ex: "devendo", "divendo", "devendoo" -> tudo cai em "devendo"
def parece_com(palavra, texto):
    # 1º: achou exato?
    if palavra in texto:
        return True
    # 2º: achou parecido? (difflib)
    for palavra_texto in texto.split():
        if difflib.SequenceMatcher(None, palavra, palavra_texto).ratio() > 0.75:
            return True
    return False

def responder_vita(pergunta: str, db):
    p = limpar(pergunta)

    # --- OI / OLÁ ---
    if parece_com("oi", p) or parece_com("ola", p) or parece_com("bom dia", p) or parece_com("boa tarde", p):
        return "Oi! Tudo bem? Pergunta 'quem tá devendo?', 'quantos alunos tem?', 'quanto já recebeu?' ou 'qual treino do Aluno?' que eu te falo!"

    # --- 1. QUANTOS ALUNOS TEM? ---
    # Aceita: "quantos alunos", "qts alunos", "total alunos"
    if (parece_com("quantos", p) or parece_com("qtd", p) or parece_com("total", p)) and parece_com("aluno", p):
        total = db.execute(text("SELECT COUNT(*) FROM alunos")).scalar() or 0
        ativos = db.execute(text("SELECT COUNT(*) FROM alunos WHERE status='ativo'")).scalar() or 0
        return f"Tem {total} aluno(s) cadastrado(s), sendo {ativos} ativo(s)!"

    # --- 2. QUANTO JÁ RECEBEU? ---
    # Aceita: "quanto recebeu", "quanto entrou", "total recebido"
    if parece_com("quanto", p) and (parece_com("recebeu", p) or parece_com("recebido", p) or parece_com("entrou", p) or parece_com("receita", p)):
        total = db.execute(text("SELECT COALESCE(SUM(valor),0) FROM pagamentos WHERE situacao='pago'")).scalar() or 0
        return f"Já recebeu R$ {float(total):.2f} em pagamentos pagos!"

    # --- 3. QUEM TÁ DEVENDO? ---
    # Aceita: "devendo", "divendo", "deve", "pendente", "atrasado", "não pagou"
    if parece_com("devendo", p) or parece_com("deve", p) or parece_com("pendente", p) or parece_com("atrasado", p) or parece_com("pagou", p):
        rows = db.execute(text("""
            SELECT a.nome, pg.valor, pg.data_vencimento 
            FROM pagamentos pg
            JOIN alunos a ON a.id = pg.aluno_id
            WHERE pg.situacao='pendente'
            ORDER BY pg.data_vencimento
        """)).mappings().all()
        if not rows:
            return "Ninguém tá devendo! Todo mundo em dia!"
        nomes = ", ".join([r["nome"] for r in rows])
        return f"Tem {len(rows)} pagamento(s) pendente(s)! Quem tá devendo: {nomes}"

    # --- 4. QUAL O TREINO DO ALUNO? ---
    # Aceita: "treino do aluno", "treino de aluno", "qual treino"
    if parece_com("treino", p):
        # Tenta achar o nome do aluno dentro da pergunta
        alunos = db.execute(text("SELECT id, nome FROM alunos")).mappings().all()
        aluno_encontrado = None
        for a in alunos:
            nome_limpo = limpar(a["nome"])
            # Pega primeiro nome: "Paulo silva" -> "Paulo"
            primeiro_nome = nome_limpo.split()[0]
            if primeiro_nome in p or parece_com(primeiro_nome, p):
                aluno_encontrado = a
                break

        if aluno_encontrado:
            treinos = db.execute(text(
                "SELECT titulo, exercicios FROM treinos WHERE aluno_id = :id"
            ), {"id": aluno_encontrado["id"]}).mappings().all()
            if not treinos:
                return f"O {aluno_encontrado['nome']} ainda não tem treino cadastrado."
            t = treinos[0]
            return f"Treino do {aluno_encontrado['nome']}: {t['titulo']} - {t['exercicios'] or 'sem exercícios descritos'}"
        else:
            # Se não achou nome, lista quantos treinos tem
            qtd = db.execute(text("SELECT COUNT(*) FROM treinos")).scalar() or 0
            return f"Tem {qtd} treino(s) cadastrado(s). Me fala o nome do aluno, tipo: 'qual treino do aluno?'"

    # --- NÃO ENTENDEU ---
    return "Ainda estou aprendendo! Tenta: 'quem tá devendo?', 'quantos alunos tem?', 'quanto já recebeu?' ou 'qual treino do aluno?'"
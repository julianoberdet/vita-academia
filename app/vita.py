from sqlalchemy import text
import unicodedata
import re
import difflib

def limpar(texto: str):
    texto = texto.lower().strip()
    texto = ''.join(c for c in unicodedata.normalize('NFD', texto) if unicodedata.category(c) != 'Mn')
    texto = re.sub(r'[^a-z0-9 ]', ' ', texto)
    texto = re.sub(r'\s+', ' ', texto).strip()
    return texto

def parece_com(palavra, texto):
    # Frase de 2+ palavras: procura a frase inteira
    if ' ' in palavra:
        return palavra in texto
    # Palavra única: compara palavra com palavra, nunca pedaço
    # É isso que corrige o "oi" dentro de "foi/depois/noite"
    for palavra_texto in texto.split():
        if palavra == palavra_texto:
            return True
        if len(palavra) >= 4 and difflib.SequenceMatcher(None, palavra, palavra_texto).ratio() > 0.75:
            return True
    return False

def eh_saudacao(p):
    return (parece_com("oi", p) or parece_com("ola", p) or
            parece_com("bom dia", p) or parece_com("boa tarde", p) or
            parece_com("boa noite", p))

# ================= ADMIN: vê tudo =================
def vita_admin(p, db):
    if eh_saudacao(p):
        return "Oi! Pergunta 'quem tá devendo?', 'quantos alunos tem?', 'quanto já recebeu?' ou 'qual treino do aluno?' que eu te falo!"

    if (parece_com("quantos", p) or parece_com("qtd", p) or parece_com("total", p)) and parece_com("aluno", p):
        total = db.execute(text("SELECT COUNT(*) FROM alunos")).scalar() or 0
        ativos = db.execute(text("SELECT COUNT(*) FROM alunos WHERE status='ativo'")).scalar() or 0
        return f"Tem {total} aluno(s) cadastrado(s), sendo {ativos} ativo(s)!"

    if parece_com("quanto", p) and (parece_com("recebeu", p) or parece_com("recebido", p) or parece_com("entrou", p) or parece_com("receita", p)):
        total = db.execute(text("SELECT COALESCE(SUM(valor),0) FROM pagamentos WHERE situacao='pago'")).scalar() or 0
        return f"Já recebeu R$ {float(total):.2f} em pagamentos pagos!"

    if parece_com("devendo", p) or parece_com("deve", p) or parece_com("pendente", p) or parece_com("atrasado", p):
        rows = db.execute(text("""
            SELECT a.nome, pg.valor, pg.data_vencimento
            FROM pagamentos pg JOIN alunos a ON a.id = pg.aluno_id
            WHERE pg.situacao='pendente' ORDER BY pg.data_vencimento
        """)).mappings().all()
        if not rows:
            return "Ninguém tá devendo! Todo mundo em dia!"
        nomes = ", ".join([r["nome"] for r in rows])
        return f"Tem {len(rows)} pagamento(s) pendente(s)! Quem tá devendo: {nomes}"

    if parece_com("treino", p):
        alunos = db.execute(text("SELECT id, nome FROM alunos")).mappings().all()
        for a in alunos:
            primeiro_nome = limpar(a["nome"]).split()[0]
            if parece_com(primeiro_nome, p):
                treinos = db.execute(text(
                    "SELECT titulo, exercicios FROM treinos WHERE aluno_id = :id"
                ), {"id": a["id"]}).mappings().all()
                if not treinos:
                    return f"O {a['nome']} ainda não tem treino cadastrado."
                t = treinos[0]
                return f"Treino do {a['nome']}: {t['titulo']} - {t['exercicios'] or 'sem exercícios descritos'}"
        qtd = db.execute(text("SELECT COUNT(*) FROM treinos")).scalar() or 0
        return f"Tem {qtd} treino(s) cadastrado(s). Me fala o nome do aluno, tipo: 'qual treino do Paulo?'"

    return "Ainda estou aprendendo! Tenta: 'quem tá devendo?', 'quantos alunos tem?', 'quanto já recebeu?' ou 'qual treino do aluno?'"

# ================= ALUNO: só o dele =================
def vita_aluno(p, db, aluno_id):
    if eh_saudacao(p):
        return "Oi! Pergunta 'tenho pagamento pendente?', 'qual meu treino?' ou 'quem é meu professor?' que eu te falo!"

    if parece_com("pagamento", p) or parece_com("pendente", p) or parece_com("atrasado", p) or parece_com("devendo", p) or parece_com("devo", p) or parece_com("vencimento", p) or parece_com("vence", p):
        rows = db.execute(text("""
            SELECT valor, data_vencimento FROM pagamentos
            WHERE aluno_id = :id AND situacao='pendente'
            ORDER BY data_vencimento
        """), {"id": aluno_id}).mappings().all()
        if not rows:
            return "Tu não tem nenhum pagamento pendente. Tá tudo em dia!"
        detalhes = ", ".join([f"R$ {float(r['valor']):.2f} vencendo em {r['data_vencimento']}" for r in rows])
        return f"Tu tem {len(rows)} pagamento(s) pendente(s): {detalhes}"

    if parece_com("treino", p):
        treinos = db.execute(text(
            "SELECT titulo, exercicios FROM treinos WHERE aluno_id = :id ORDER BY data_treino DESC"
        ), {"id": aluno_id}).mappings().all()
        if not treinos:
            return "Tu ainda não tem treino cadastrado. Fala com teu professor!"
        t = treinos[0]
        return f"Teu treino: {t['titulo']} - {t['exercicios'] or 'sem exercícios descritos'}"

    if parece_com("professor", p) or parece_com("aula", p):
        prof = db.execute(text("""
            SELECT pr.nome, pr.especialidade FROM alunos a
            JOIN professores pr ON pr.id = a.professor_id
            WHERE a.id = :id
        """), {"id": aluno_id}).mappings().first()
        if not prof:
            return "Tu ainda não tem professor vinculado. Fala com a recepção!"
        esp = f" ({prof['especialidade']})" if prof["especialidade"] else ""
        return f"Quem vai te dar aula é o professor {prof['nome']}{esp}!"

    if parece_com("plano", p):
        plano = db.execute(text("""
            SELECT pl.nome, pl.valor FROM alunos a
            JOIN planos pl ON pl.id = a.plano_id WHERE a.id = :id
        """), {"id": aluno_id}).mappings().first()
        if not plano:
            return "Tu ainda não tem plano vinculado."
        return f"Teu plano é o {plano['nome']}, R$ {float(plano['valor']):.2f}!"

    return "Tenta: 'tenho pagamento pendente?', 'qual meu treino?', 'quem é meu professor?' ou 'qual meu plano?'"

# ================= PROFESSOR: só os alunos dele =================
def vita_professor(p, db, professor_id):
    if eh_saudacao(p):
        return "Oi! Pergunta 'quantos alunos eu tenho?', 'quem são meus alunos?' ou 'qual treino do aluno?' que eu te falo!"

    if parece_com("aluno", p) or parece_com("alunos", p):
        # Se citou um nome e falou treino, cai no bloco de treino abaixo
        if not parece_com("treino", p):
            rows = db.execute(text(
                "SELECT nome FROM alunos WHERE professor_id = :id AND status='ativo' ORDER BY nome"
            ), {"id": professor_id}).mappings().all()
            if not rows:
                return "Tu ainda não tem aluno ativo vinculado."
            nomes = ", ".join([r["nome"] for r in rows])
            return f"Tu tem {len(rows)} aluno(s) ativo(s): {nomes}"

    if parece_com("treino", p):
        alunos = db.execute(text(
            "SELECT id, nome FROM alunos WHERE professor_id = :id"
        ), {"id": professor_id}).mappings().all()
        for a in alunos:
            primeiro_nome = limpar(a["nome"]).split()[0]
            if parece_com(primeiro_nome, p):
                treinos = db.execute(text(
                    "SELECT titulo, exercicios FROM treinos WHERE aluno_id = :id ORDER BY data_treino DESC"
                ), {"id": a["id"]}).mappings().all()
                if not treinos:
                    return f"O {a['nome']} ainda não tem treino cadastrado."
                t = treinos[0]
                return f"Treino do {a['nome']}: {t['titulo']} - {t['exercicios'] or 'sem exercícios descritos'}"
        return "Me fala o nome de um aluno teu, tipo: 'qual treino do Paulo?'"

    if parece_com("sem", p) and parece_com("treino", p):
        rows = db.execute(text("""
            SELECT a.nome FROM alunos a
            LEFT JOIN treinos t ON t.aluno_id = a.id
            WHERE a.professor_id = :id AND a.status='ativo' AND t.id IS NULL
        """), {"id": professor_id}).mappings().all()
        if not rows:
            return "Todos os teus alunos ativos já têm treino!"
        return "Sem treino ainda: " + ", ".join([r["nome"] for r in rows])

    return "Tenta: 'quantos alunos eu tenho?', 'quem são meus alunos?' ou 'qual treino do aluno?'"

# ================= ENTRADA: separa pelo cargo =================
def responder_vita(pergunta: str, db, usuario=None):
    p = limpar(pergunta)
    # Sem usuário = chamada antiga do admin, mantém funcionando
    if usuario is None or usuario.tipo == "admin":
        return vita_admin(p, db)
    if usuario.tipo == "aluno" and usuario.aluno_id:
        return vita_aluno(p, db, usuario.aluno_id)
    if usuario.tipo == "professor" and usuario.professor_id:
        return vita_professor(p, db, usuario.professor_id)
    return "Teu usuário ainda não tá vinculado. Fala com a recepção!"
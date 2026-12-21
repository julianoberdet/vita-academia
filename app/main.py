import os
import secrets
from datetime import datetime, timedelta
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from app.schemas import AlunoCreate, PagamentoCreate, PlanoCreate, LoginRequest, PrimeiroAcessoRequest, EsqueciSenhaRequest
from app.email_utils import enviar_codigo
from pydantic import BaseModel
from app.vita import responder_vita
from app.auth import fazer_login, verificar_token, criar_hash_senha, verificar_senha

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL não encontrada no .env!")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

app = FastAPI(title="GymControl - Vita")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000", "http://127.0.0.1:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# === TRAVA DO ADMIN ===
# Confere no banco se quem tá logado é admin mesmo E se tá ativo
def exigir_admin(db: Session = Depends(get_db), usuario_logado: str = Depends(verificar_token)):
    usuario = db.execute(text(
        "SELECT * FROM usuarios WHERE email = :email"
    ), {"email": usuario_logado}).mappings().first()

    if not usuario or usuario["tipo"] != "admin" or not usuario["ativo"]:
        raise HTTPException(status_code=403, detail="Acesso só para administradores")

    return usuario

@app.get("/alunos")
def listar_alunos(db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    rows = db.execute(text("""
        SELECT a.*,
               p.nome as plano_nome,
               p.nome as plano,
               p.valor as plano_valor,
               p.duracao_dias as plano_duracao_dias,
               a.data_inicio as inicio,
               a.status as status
        FROM alunos a
        LEFT JOIN planos p ON p.id = a.plano_id
        ORDER BY a.id
    """)).mappings().all()
    return [dict(r) for r in rows]

@app.post("/alunos")
def criar_aluno(aluno: AlunoCreate, db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    # E-mail já é login de alguém? Barra ANTES de criar o aluno,
    # senão cria o aluno e depois falha gerando o acesso
    if aluno.email:
        dono_email = db.execute(text(
            "SELECT id FROM usuarios WHERE email = :email"
        ), {"email": aluno.email}).mappings().first()
        if dono_email:
            raise HTTPException(status_code=400, detail="Esse e-mail já pertence a outro login")

    resultado = db.execute(text(
        "INSERT INTO alunos (nome, cpf, email, telefone, data_nascimento, data_inicio, plano_id, professor_id, status) "
        "VALUES (:nome, :cpf, :email, :telefone, :data_nascimento, :data_inicio, :plano_id, :professor_id, :status)"
    ), aluno.model_dump())
    aluno_id = resultado.lastrowid

    # Com e-mail: já gera o acesso na hora, sem clicar em nada
    acesso = None
    if aluno.email:
        acesso = _gerar_codigo_acesso(db, aluno_id, aluno.nome, aluno.email)

    db.commit()
    return {
        "mensagem": "Aluno criado com sucesso!",
        "id": aluno_id,
        # TEMPORÁRIO: enquanto não tem envio de e-mail, o código volta aqui.
        # Quando o e-mail entrar, isso some e o admin nunca vê o código.
        "acesso": acesso,
    }

@app.put("/alunos/{aluno_id}")
def atualizar_aluno(aluno_id: int, aluno: AlunoCreate, db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    resultado = db.execute(text(
        "UPDATE alunos SET nome=:nome, cpf=:cpf, email=:email, telefone=:telefone, "
        "data_nascimento=:data_nascimento, data_inicio=:data_inicio, "
        "plano_id=:plano_id, professor_id=:professor_id, status=:status "
        "WHERE id=:id"
    ), {**aluno.model_dump(), "id": aluno_id})
    if resultado.rowcount == 0:
        raise HTTPException(status_code=404, detail="Aluno não encontrado")
    db.commit()
    return {"mensagem": "Aluno atualizado!"}

@app.delete("/alunos/{aluno_id}")
def excluir_aluno(aluno_id: int, db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    aluno = db.execute(text(
        "SELECT id FROM alunos WHERE id = :id"
    ), {"id": aluno_id}).mappings().first()
    if not aluno:
        raise HTTPException(status_code=404, detail="Aluno não encontrado")

    # Apaga pagamentos, o LOGIN do aluno e por último o aluno.
    # Sem apagar o login, a pessoa continuava entrando no sistema.
    db.execute(text("DELETE FROM pagamentos WHERE aluno_id = :id"), {"id": aluno_id})
    db.execute(text("DELETE FROM treinos WHERE aluno_id = :id"), {"id": aluno_id})
    db.execute(text("DELETE FROM usuarios WHERE aluno_id = :id"), {"id": aluno_id})
    db.execute(text("DELETE FROM alunos WHERE id = :id"), {"id": aluno_id})
    db.commit()
    return {"ok": True}

@app.get("/pagamentos")
def listar_pagamentos(db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    rows = db.execute(text("""
        SELECT p.*, a.nome as aluno_nome
        FROM pagamentos p
        LEFT JOIN alunos a ON a.id = p.aluno_id
        ORDER BY p.id
    """)).mappings().all()
    return [dict(r) for r in rows]

@app.post("/pagamentos")
def criar_pagamento(pag: PagamentoCreate, db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    aluno = db.execute(text(
        "SELECT id FROM alunos WHERE id = :id"
    ), {"id": pag.aluno_id}).mappings().first()
    if not aluno:
        raise HTTPException(status_code=404, detail="Aluno não encontrado")

    db.execute(text(
        "INSERT INTO pagamentos (aluno_id, valor, data_vencimento, data_pagamento, situacao, descricao) "
        "VALUES (:aluno_id, :valor, :data_vencimento, :data_pagamento, :situacao, :descricao)"
    ), pag.model_dump())
    db.commit()
    return {"mensagem": "Pagamento criado com sucesso!"}

@app.put("/pagamentos/{pagamento_id}")
def atualizar_pagamento(pagamento_id: int, pag: PagamentoCreate, db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    # Guarda como o pagamento estava ANTES de atualizar
    antigo = db.execute(text(
        "SELECT * FROM pagamentos WHERE id = :id"
    ), {"id": pagamento_id}).mappings().first()
    if not antigo:
        raise HTTPException(status_code=404, detail="Pagamento não encontrado")

    # Pagamento não muda de dono: o aluno_id é sempre o que já estava no banco
    dados = pag.model_dump()
    dados["aluno_id"] = antigo["aluno_id"]

    db.execute(text(
        "UPDATE pagamentos SET aluno_id=:aluno_id, valor=:valor, data_vencimento=:data_vencimento, "
        "data_pagamento=:data_pagamento, situacao=:situacao, descricao=:descricao "
        "WHERE id=:id"
    ), {**dados, "id": pagamento_id})

    # ESTORNO: era pago e voltou pra pendente.
    # Apaga o próximo pendente que nasceu naquela baixa, senão fica duplicado.
    if antigo["situacao"] == "pago" and pag.situacao == "pendente":
        proximo = db.execute(text("""
            SELECT id FROM pagamentos
            WHERE aluno_id = :aluno_id
              AND situacao = 'pendente'
              AND data_vencimento > :vencimento
            ORDER BY data_vencimento ASC
            LIMIT 1
        """), {"aluno_id": antigo["aluno_id"], "vencimento": antigo["data_vencimento"]}).mappings().first()

        if proximo:
            db.execute(text("DELETE FROM pagamentos WHERE id = :id"), {"id": proximo["id"]})

    # BAIXA: só cria o próximo se AGORA virou pago e antes não era.
    # Isso evita duplicar se tu editar um pagamento já pago.
    if antigo["situacao"] != "pago" and pag.situacao == "pago":
        aluno = db.execute(text("""
            SELECT a.status, p.valor as plano_valor, p.duracao_dias
            FROM alunos a
            LEFT JOIN planos p ON p.id = a.plano_id
            WHERE a.id = :id
        """), {"id": antigo["aluno_id"]}).mappings().first()

        # Já existe um pagamento com vencimento depois desse? Então não cria outro
        ja_tem_proximo = db.execute(text("""
            SELECT COUNT(*) FROM pagamentos
            WHERE aluno_id = :aluno_id AND data_vencimento > :vencimento
        """), {"aluno_id": antigo["aluno_id"], "vencimento": antigo["data_vencimento"]}).scalar()

        if aluno and aluno["status"] == "ativo" and aluno["duracao_dias"] and not ja_tem_proximo:
            # Plano de 30 dias = mesmo dia no mês que vem (15/12 vira 15/01, não 14/01)
            if aluno["duracao_dias"] in (30, 31):
                proximo_vencimento = db.execute(text(
                    "SELECT DATE_ADD(:vencimento, INTERVAL 1 MONTH)"
                ), {"vencimento": antigo["data_vencimento"]}).scalar()
            else:
                proximo_vencimento = db.execute(text(
                    "SELECT DATE_ADD(:vencimento, INTERVAL :dias DAY)"
                ), {"vencimento": antigo["data_vencimento"], "dias": aluno["duracao_dias"]}).scalar()

            db.execute(text("""
                INSERT INTO pagamentos (aluno_id, valor, data_vencimento, data_pagamento, situacao, descricao)
                VALUES (:aluno_id, :valor, :data_vencimento, NULL, 'pendente', :descricao)
            """), {
                "aluno_id": antigo["aluno_id"],
                "valor": aluno["plano_valor"],
                "data_vencimento": proximo_vencimento,
                "descricao": antigo["descricao"],
            })

    db.commit()
    return {"mensagem": "Pagamento atualizado!"}

@app.delete("/pagamentos/{pagamento_id}")
def excluir_pagamento(pagamento_id: int, db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    pagamento = db.execute(text(
        "SELECT situacao FROM pagamentos WHERE id = :id"
    ), {"id": pagamento_id}).mappings().first()

    if not pagamento:
        raise HTTPException(status_code=404, detail="Pagamento não encontrado")
    # Trava no servidor, não só escondendo o botão na tela
    if pagamento["situacao"] == "pago":
        raise HTTPException(status_code=400, detail="Pagamento pago não pode ser excluído, use Estornar")

    db.execute(text("DELETE FROM pagamentos WHERE id = :id"), {"id": pagamento_id})
    db.commit()
    return {"mensagem": "Pagamento excluído!"}

@app.get("/planos")
def listar_planos(db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    rows = db.execute(text("SELECT * FROM planos ORDER BY id")).mappings().all()
    return [dict(r) for r in rows]

@app.post("/planos")
def criar_plano(plano: PlanoCreate, db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    db.execute(text(
        "INSERT INTO planos (nome, valor, duracao_dias) "
        "VALUES (:nome, :valor, :duracao_dias)"
    ), plano.model_dump())
    db.commit()
    return {"mensagem": "Plano criado com sucesso!"}

@app.delete("/planos/{plano_id}")
def excluir_plano(plano_id: int, db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    # Não deixa excluir plano que ainda tem aluno usando
    usando = db.execute(text(
        "SELECT COUNT(*) FROM alunos WHERE plano_id = :id"
    ), {"id": plano_id}).scalar()
    if usando:
        raise HTTPException(status_code=400, detail="Esse plano ainda tem alunos, não dá pra excluir")

    resultado = db.execute(text("DELETE FROM planos WHERE id = :id"), {"id": plano_id})
    if resultado.rowcount == 0:
        raise HTTPException(status_code=404, detail="Plano não encontrado")
    db.commit()
    return {"mensagem": "Plano excluído!"}

# === DASHBOARD - VERSÃO LIMPA - SÓ 1 ROTA ===
def _resumo(db: Session):
    alunos_ativos = db.execute(text("SELECT COUNT(*) FROM alunos WHERE status='ativo'")).scalar() or 0
    total_atrasado = db.execute(text("SELECT COALESCE(SUM(valor),0) FROM pagamentos WHERE situacao='pendente' AND data_vencimento < CURDATE()")).scalar() or 0
    total_pendente = db.execute(text("SELECT COALESCE(SUM(valor),0) FROM pagamentos WHERE situacao='pendente'")).scalar() or 0
    total_recebido = db.execute(text("SELECT COALESCE(SUM(valor),0) FROM pagamentos WHERE situacao='pago'")).scalar() or 0
    total_alunos = db.execute(text("SELECT COUNT(*) FROM alunos")).scalar() or 0
    qtd_venc_hoje = db.execute(text("SELECT COUNT(*) FROM pagamentos WHERE situacao='pendente' AND data_vencimento = CURDATE()")).scalar() or 0
    return {
        "alunos_ativos": int(alunos_ativos),
        "pagamentos_atrasados": float(total_atrasado),
        "vencimentos_hoje": int(qtd_venc_hoje),
        "total_alunos": int(total_alunos),
        "total_pendente": float(total_pendente),
        "total_recebido": float(total_recebido),
    }

@app.get("/dashboard/resumo")
def dashboard_resumo(db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    return _resumo(db)

@app.get("/relatorios")
def relatorios(db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    total_alunos = db.execute(text("SELECT COUNT(*) FROM alunos")).scalar() or 0
    alunos_ativos = db.execute(text("SELECT COUNT(*) FROM alunos WHERE status='ativo'")).scalar() or 0
    total_mes = db.execute(text("SELECT COALESCE(SUM(valor),0) FROM pagamentos WHERE situacao='pago' AND MONTH(data_pagamento)=MONTH(CURDATE()) AND YEAR(data_pagamento)=YEAR(CURDATE())")).scalar() or 0
    total_geral = db.execute(text("SELECT COALESCE(SUM(valor),0) FROM pagamentos WHERE situacao='pago'")).scalar() or 0
    total_pendente = db.execute(text("SELECT COALESCE(SUM(valor),0) FROM pagamentos WHERE situacao='pendente'")).scalar() or 0
    qtd_pago = db.execute(text("SELECT COUNT(*) FROM pagamentos WHERE situacao='pago'")).scalar() or 0
    qtd_pendente = db.execute(text("SELECT COUNT(*) FROM pagamentos WHERE situacao='pendente'")).scalar() or 0
    por_plano = db.execute(text("""
        SELECT p.nome as plano, COUNT(a.id) as qtd
        FROM planos p
        LEFT JOIN alunos a ON a.plano_id = p.id
        GROUP BY p.nome
        ORDER BY qtd DESC
    """)).mappings().all()
    return {
        "total_alunos": int(total_alunos),
        "alunos_ativos": int(alunos_ativos),
        "total_mes": float(total_mes),
        "total_geral": float(total_geral),
        "total_pendente": float(total_pendente),
        "qtd_pago": int(qtd_pago),
        "qtd_pendente": int(qtd_pendente),
        "por_plano": [dict(r) for r in por_plano],
    }

class VitaPergunta(BaseModel):
    pergunta: str

@app.post("/vita")
def perguntar_vita(dados: VitaPergunta, db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    resposta = responder_vita(dados.pergunta, db)
    return {"resposta": resposta}

@app.post("/login")
def login(dados: LoginRequest, db: Session = Depends(get_db)):
    resultado = fazer_login(dados.email, dados.senha, db)
    if resultado is None:
        raise HTTPException(status_code=401, detail="Email ou senha inválidos")
    return resultado

@app.get("/aluno/inicio")
def aluno_inicio(db: Session = Depends(get_db), usuario_logado: str = Depends(verificar_token)):
    # Descobre quem tá logado pelo e-mail do token
    usuario = db.execute(text(
        "SELECT * FROM usuarios WHERE email = :email"
    ), {"email": usuario_logado}).mappings().first()

    if not usuario or usuario["tipo"] != "aluno" or not usuario["aluno_id"] or not usuario["ativo"] or usuario["primeiro_acesso"]:
        raise HTTPException(status_code=403, detail="Acesso só para alunos")

    aluno_id = usuario["aluno_id"]

    # Só os campos que a tela do aluno usa, nada de CPF e afins passeando
    aluno = db.execute(text("""
        SELECT a.id, a.nome, a.email, a.telefone, a.data_inicio, a.status,
               p.nome as plano_nome, p.valor as plano_valor, p.duracao_dias as plano_duracao_dias
        FROM alunos a
        LEFT JOIN planos p ON p.id = a.plano_id
        WHERE a.id = :id
    """), {"id": aluno_id}).mappings().first()

    pagamentos = db.execute(text("""
        SELECT id, valor, data_vencimento, data_pagamento, situacao, descricao
        FROM pagamentos
        WHERE aluno_id = :id
        ORDER BY data_vencimento DESC
    """), {"id": aluno_id}).mappings().all()

    treinos = db.execute(text("""
        SELECT * FROM treinos
        WHERE aluno_id = :id
        ORDER BY data_treino DESC
    """), {"id": aluno_id}).mappings().all()

    return {
        "aluno": dict(aluno) if aluno else None,
        "pagamentos": [dict(p) for p in pagamentos],
        "treinos": [dict(t) for t in treinos],
    }

# === PRIMEIRO ACESSO DO ALUNO ===
# Admin gera um código temporário, aluno usa uma vez e cria a senha dele.
# No banco fica só o HASH do código, nunca o código em si.
ALFABETO_CODIGO = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # sem I, L, O, 0, 1 pra não confundir

def gerar_codigo():
    bruto = "".join(secrets.choice(ALFABETO_CODIGO) for _ in range(8))
    return bruto, f"{bruto[:4]}-{bruto[4:]}"

def _gerar_codigo_acesso(db: Session, aluno_id: int, nome: str, email: str):
    """Gera código novo pro aluno. NÃO dá commit, quem chama decide.
    Serve pro botão de reenviar E pro cadastro automático."""
    # Esse e-mail já é login de outra pessoa?
    dono_email = db.execute(text(
        "SELECT id, aluno_id FROM usuarios WHERE email = :email"
    ), {"email": email}).mappings().first()
    if dono_email and dono_email["aluno_id"] != aluno_id:
        raise HTTPException(status_code=400, detail="Esse e-mail já pertence a outro login")

    codigo_bruto, codigo_formatado = gerar_codigo()
    expira = datetime.now() + timedelta(days=3)
    # Senha temporária aleatória e impossível de adivinhar: ninguém loga com ela
    senha_temporaria = criar_hash_senha(secrets.token_urlsafe(32))

    existente = db.execute(text(
        "SELECT id FROM usuarios WHERE aluno_id = :id"
    ), {"id": aluno_id}).mappings().first()

    if existente:
        # Gerar de novo = resetar o acesso: código velho morre na hora
        db.execute(text("""
            UPDATE usuarios
            SET nome = :nome, email = :email, senha_criptografada = :senha,
                tipo = 'aluno', ativo = TRUE, primeiro_acesso = TRUE,
                codigo_hash = :codigo_hash, codigo_expira = :expira, tentativas_codigo = 0
            WHERE id = :id
        """), {
            "nome": nome, "email": email, "senha": senha_temporaria,
            "codigo_hash": criar_hash_senha(codigo_bruto), "expira": expira,
            "id": existente["id"],
        })
    else:
        db.execute(text("""
            INSERT INTO usuarios
                (nome, email, senha_criptografada, tipo, ativo, aluno_id,
                 primeiro_acesso, codigo_hash, codigo_expira, tentativas_codigo)
            VALUES
                (:nome, :email, :senha, 'aluno', TRUE, :aluno_id,
                 TRUE, :codigo_hash, :expira, 0)
        """), {
            "nome": nome, "email": email, "senha": senha_temporaria,
            "aluno_id": aluno_id,
            "codigo_hash": criar_hash_senha(codigo_bruto), "expira": expira,
        })

    # O código só aparece AQUI, uma vez. Não fica salvo em lugar nenhum.
    return {
        "email": email,
        "codigo": codigo_formatado,
        "valido_ate": expira.strftime("%d/%m/%Y %H:%M"),
    }

@app.post("/alunos/{aluno_id}/gerar-acesso")
def gerar_acesso(aluno_id: int, db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    aluno = db.execute(text(
        "SELECT id, nome, email FROM alunos WHERE id = :id"
    ), {"id": aluno_id}).mappings().first()
    if not aluno:
        raise HTTPException(status_code=404, detail="Aluno não encontrado")
    if not aluno["email"]:
        raise HTTPException(status_code=400, detail="Aluno sem e-mail cadastrado, cadastra o e-mail antes")

    acesso = _gerar_codigo_acesso(db, aluno_id, aluno["nome"], aluno["email"].strip().lower())
    db.commit()
    return acesso

@app.post("/primeiro-acesso")
def primeiro_acesso(dados: PrimeiroAcessoRequest, db: Session = Depends(get_db)):
    # Mensagem sempre igual, pra não revelar se o e-mail existe ou não
    erro = HTTPException(status_code=401, detail="E-mail ou código inválidos")

    usuario = db.execute(text(
        "SELECT * FROM usuarios WHERE email = :email"
    ), {"email": dados.email}).mappings().first()

    if not usuario or not usuario["ativo"] or not usuario["primeiro_acesso"] or not usuario["codigo_hash"]:
        raise erro

    if not usuario["codigo_expira"] or datetime.now() > usuario["codigo_expira"]:
        raise HTTPException(status_code=401, detail="Código vencido, pede um novo na recepção")

    if not verificar_senha(dados.codigo, usuario["codigo_hash"]):
        tentativas = (usuario["tentativas_codigo"] or 0) + 1
        if tentativas >= 5:
            # 5 erros: código cancelado, só o admin gera outro
            db.execute(text("""
                UPDATE usuarios SET codigo_hash = NULL, codigo_expira = NULL, tentativas_codigo = :t
                WHERE id = :id
            """), {"t": tentativas, "id": usuario["id"]})
        else:
            db.execute(text(
                "UPDATE usuarios SET tentativas_codigo = :t WHERE id = :id"
            ), {"t": tentativas, "id": usuario["id"]})
        db.commit()
        raise erro

    # Código certo: cria a senha do aluno e mata o código
    db.execute(text("""
        UPDATE usuarios
        SET senha_criptografada = :senha, primeiro_acesso = FALSE,
            codigo_hash = NULL, codigo_expira = NULL, tentativas_codigo = 0
        WHERE id = :id
    """), {"senha": criar_hash_senha(dados.nova_senha), "id": usuario["id"]})
    db.commit()

    return {"mensagem": "Senha criada! Agora é só fazer login."}


# === ESQUECI MINHA SENHA ===
@app.post("/esqueci-senha")
def esqueci_senha(dados: EsqueciSenhaRequest, db: Session = Depends(get_db)):
    # Resposta sempre igual, exista o e-mail ou não
    resposta = {"mensagem": "Se esse e-mail tiver cadastro, o código chega em instantes."}

    usuario = db.execute(text(
        "SELECT * FROM usuarios WHERE email = :email"
    ), {"email": dados.email}).mappings().first()

    # Sem usuário, desativado ou ainda em primeiro acesso: não envia nada
    if not usuario or not usuario["ativo"] or usuario["primeiro_acesso"]:
        return resposta

    # Pediu de novo faz menos de 1 minuto? Não manda outro, pra não virar spam
    if usuario["codigo_expira"] and usuario["codigo_expira"] > datetime.now() + timedelta(minutes=9):
        return resposta

    codigo_bruto, codigo_formatado = gerar_codigo()
    expira = datetime.now() + timedelta(minutes=10)

    db.execute(text("""
        UPDATE usuarios
        SET codigo_hash = :codigo_hash, codigo_expira = :expira, tentativas_codigo = 0
        WHERE id = :id
    """), {
        "codigo_hash": criar_hash_senha(codigo_bruto),
        "expira": expira,
        "id": usuario["id"],
    })
    db.commit()

    try:
        enviar_codigo(usuario["email"], codigo_formatado)
    except Exception as e:
        print("Erro ao enviar e-mail de recuperação:", e)

    return resposta

@app.post("/redefinir-senha")
def redefinir_senha(dados: PrimeiroAcessoRequest, db: Session = Depends(get_db)):
    erro = HTTPException(status_code=401, detail="E-mail ou código inválidos")

    usuario = db.execute(text(
        "SELECT * FROM usuarios WHERE email = :email"
    ), {"email": dados.email}).mappings().first()

    if not usuario or not usuario["ativo"] or usuario["primeiro_acesso"] or not usuario["codigo_hash"]:
        raise erro

    if not usuario["codigo_expira"] or datetime.now() > usuario["codigo_expira"]:
        raise HTTPException(status_code=401, detail="Código vencido, pede um novo")

    if not verificar_senha(dados.codigo, usuario["codigo_hash"]):
        tentativas = (usuario["tentativas_codigo"] or 0) + 1
        if tentativas >= 5:
            db.execute(text("""
                UPDATE usuarios SET codigo_hash = NULL, codigo_expira = NULL, tentativas_codigo = :t
                WHERE id = :id
            """), {"t": tentativas, "id": usuario["id"]})
        else:
            db.execute(text(
                "UPDATE usuarios SET tentativas_codigo = :t WHERE id = :id"
            ), {"t": tentativas, "id": usuario["id"]})
        db.commit()
        raise erro

    db.execute(text("""
        UPDATE usuarios
        SET senha_criptografada = :senha,
            codigo_hash = NULL, codigo_expira = NULL, tentativas_codigo = 0
        WHERE id = :id
    """), {"senha": criar_hash_senha(dados.nova_senha), "id": usuario["id"]})
    db.commit()

    return {"mensagem": "Senha redefinida! Agora é só fazer login."}

    
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
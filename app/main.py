import os
import secrets
from datetime import datetime, timedelta
from types import SimpleNamespace
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from app.schemas import AlunoCreate, PagamentoCreate, PlanoCreate, LoginRequest, PrimeiroAcessoRequest, EsqueciSenhaRequest, ProfessorCreate, TreinoCreate, ConfiguracaoUpdate
from app.email_utils import enviar_codigo
from pydantic import BaseModel
from app.vita import responder_vita
from app.auth import fazer_login, verificar_token, criar_hash_senha, verificar_senha
from app.database import Base
from app import models  

load_dotenv()

# Em produção (Railway) o cookie só viaja por HTTPS.
# Local continua sem, pra não travar o teste no localhost.
EM_PRODUCAO = os.getenv("AMBIENTE") == "producao"
COOKIE_SEGURO = EM_PRODUCAO

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL não encontrada no .env!")

# pool_pre_ping: confere se a conexão ainda vive antes de usar.
# No plano gratuito o banco dorme e mata as conexões abertas,
# sem isso a primeira visita depois do sono dá erro.
engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=280)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)

# Em produção, sem /docs: ninguém precisa do mapa das rotas
app = FastAPI(
    title="GymControl - Vita",
    docs_url=None if EM_PRODUCAO else "/docs",
    redoc_url=None if EM_PRODUCAO else "/redoc",
    openapi_url=None if EM_PRODUCAO else "/openapi.json",
)

# Local: localhost. Produção: vem da variável ORIGENS_PERMITIDAS,
# separada por vírgula, ex: https://gymcontrol.up.railway.app
origens = os.getenv(
    "ORIGENS_PERMITIDAS",
    "http://localhost:8000,http://127.0.0.1:8000",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in origens.split(",") if o.strip()],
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

# === TRAVA DE QUEM TÁ LOGADO (admin, aluno ou professor) ===
# Usada na Vita: ela separa a resposta pelo tipo de quem perguntou.
# O tipo vem do BANCO, nunca do que o frontend mandar.
def exigir_logado(db: Session = Depends(get_db), usuario_logado: str = Depends(verificar_token)):
    usuario = db.execute(text(
        "SELECT * FROM usuarios WHERE email = :email"
    ), {"email": usuario_logado}).mappings().first()

    if not usuario or not usuario["ativo"] or usuario["primeiro_acesso"]:
        raise HTTPException(status_code=403, detail="Acesso negado")

    if usuario["tipo"] == "aluno" and not usuario["aluno_id"]:
        raise HTTPException(status_code=403, detail="Acesso negado")
    if usuario["tipo"] == "professor" and not usuario["professor_id"]:
        raise HTTPException(status_code=403, detail="Acesso negado")
    if usuario["tipo"] not in ("admin", "aluno", "professor"):
        raise HTTPException(status_code=403, detail="Acesso negado")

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
    # Código vai direto pro e-mail do aluno, o admin nunca vê ele
    if acesso:
        acesso = _enviar_codigo_por_email(acesso)
    return {
        "mensagem": "Aluno criado com sucesso!",
        "id": aluno_id,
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
def perguntar_vita(dados: VitaPergunta, db: Session = Depends(get_db), usuario=Depends(exigir_logado)):
    # usuario vem do banco (tipo, aluno_id, professor_id).
    # SimpleNamespace transforma o dict em objeto pra Vita ler usuario.tipo etc.
    resposta = responder_vita(dados.pergunta, db, SimpleNamespace(**dict(usuario)))
    return {"resposta": resposta}

@app.post("/login")
def login(dados: LoginRequest, response: Response, db: Session = Depends(get_db)):
    resultado = fazer_login(dados.email, dados.senha, db)
    if resultado is None:
        raise HTTPException(status_code=401, detail="Email ou senha inválidos")
    # Tira o token da resposta: ele só vai no cookie, nunca no corpo,
    # senão o JavaScript consegue ler ele na hora do login.
    token = resultado.pop("token")
    response.set_cookie(
        key="gymcontrol_token",
        value=token,
        httponly=True,
        secure=COOKIE_SEGURO,
        samesite="lax",
        max_age=30 * 60,
        path="/",
    )
    return resultado

@app.post("/logout")
def logout(response: Response):
    response.delete_cookie(
        key="gymcontrol_token",
        path="/",
        httponly=True,
        secure=COOKIE_SEGURO,
        samesite="lax",
    )
    return {"ok": True}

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
               p.nome as plano_nome, p.valor as plano_valor, p.duracao_dias as plano_duracao_dias,
               pr.nome as professor_nome
        FROM alunos a
        LEFT JOIN planos p ON p.id = a.plano_id
        LEFT JOIN professores pr ON pr.id = a.professor_id
        WHERE a.id = :id
    """), {"id": aluno_id}).mappings().first()

    pagamentos = db.execute(text("""
        SELECT id, valor, data_vencimento, data_pagamento, situacao, descricao
        FROM pagamentos
        WHERE aluno_id = :id
        ORDER BY data_vencimento DESC
    """), {"id": aluno_id}).mappings().all()

    treinos = db.execute(text("""
        SELECT t.id, t.titulo, t.exercicios, t.data_treino,
               pr.nome AS professor_nome
        FROM treinos t
        LEFT JOIN professores pr ON pr.id = t.professor_id
        WHERE t.aluno_id = :id
        ORDER BY t.data_treino DESC, t.id DESC
    """), {"id": aluno_id}).mappings().all()

    return {
        "aluno": dict(aluno) if aluno else None,
        "pagamentos": [dict(p) for p in pagamentos],
        "treinos": [dict(t) for t in treinos],
    }

# === PRIMEIRO ACESSO ===
# Admin gera um código temporário, a pessoa usa uma vez e cria a senha dela.
# Serve pra aluno e professor. No banco fica só o HASH do código.
ALFABETO_CODIGO = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # sem I, L, O, 0, 1 pra não confundir

def gerar_codigo():
    bruto = "".join(secrets.choice(ALFABETO_CODIGO) for _ in range(8))
    return bruto, f"{bruto[:4]}-{bruto[4:]}"

def _gerar_codigo_acesso(db: Session, pessoa_id: int, nome: str, email: str, tipo: str = "aluno"):
    """Gera código novo. NÃO dá commit, quem chama decide.
    tipo = 'aluno' ou 'professor'."""
    if tipo not in ("aluno", "professor"):
        raise HTTPException(status_code=400, detail="Tipo inválido")
    # A coluna vem dessa conferência acima, nunca do usuário
    coluna = "aluno_id" if tipo == "aluno" else "professor_id"

    # Esse e-mail já é login de outra pessoa?
    dono_email = db.execute(text(
        f"SELECT id, {coluna} AS dono_id FROM usuarios WHERE email = :email"
    ), {"email": email}).mappings().first()
    if dono_email and dono_email["dono_id"] != pessoa_id:
        raise HTTPException(status_code=400, detail="Esse e-mail já pertence a outro login")

    codigo_bruto, codigo_formatado = gerar_codigo()
    expira = datetime.now() + timedelta(days=3)
    # Senha temporária aleatória e impossível de adivinhar: ninguém loga com ela
    senha_temporaria = criar_hash_senha(secrets.token_urlsafe(32))

    existente = db.execute(text(
        f"SELECT id FROM usuarios WHERE {coluna} = :id"
    ), {"id": pessoa_id}).mappings().first()

    if existente:
        # Gerar de novo = resetar o acesso: código velho morre na hora
        db.execute(text("""
            UPDATE usuarios
            SET nome = :nome, email = :email, senha_criptografada = :senha,
                tipo = :tipo, ativo = TRUE, primeiro_acesso = TRUE,
                codigo_hash = :codigo_hash, codigo_expira = :expira, tentativas_codigo = 0
            WHERE id = :id
        """), {
            "nome": nome, "email": email, "senha": senha_temporaria, "tipo": tipo,
            "codigo_hash": criar_hash_senha(codigo_bruto), "expira": expira,
            "id": existente["id"],
        })
    else:
        db.execute(text(f"""
            INSERT INTO usuarios
                (nome, email, senha_criptografada, tipo, ativo, {coluna},
                 primeiro_acesso, codigo_hash, codigo_expira, tentativas_codigo)
            VALUES
                (:nome, :email, :senha, :tipo, TRUE, :pessoa_id,
                 TRUE, :codigo_hash, :expira, 0)
        """), {
            "nome": nome, "email": email, "senha": senha_temporaria, "tipo": tipo,
            "pessoa_id": pessoa_id,
            "codigo_hash": criar_hash_senha(codigo_bruto), "expira": expira,
        })

    # O código só aparece AQUI, uma vez. Não fica salvo em lugar nenhum.
    return {
        "email": email,
        "codigo": codigo_formatado,
        "valido_ate": expira.strftime("%d/%m/%Y %H:%M"),
    }

def _enviar_codigo_por_email(acesso):
    """Manda o código pro e-mail da pessoa e devolve só o resumo pro admin.
    O código em si nunca volta na resposta."""
    enviado = True
    try:
        enviar_codigo(acesso["email"], acesso["codigo"], validade="3 dias")
    except Exception as e:
        print("Erro ao enviar código de acesso:", e)
        enviado = False
    return {
        "email": acesso["email"],
        "valido_ate": acesso["valido_ate"],
        "email_enviado": enviado,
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
    return _enviar_codigo_por_email(acesso)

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

    # Código certo: cria a senha e mata o código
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

# === PROFESSORES (admin cadastra) ===
@app.get("/professores")
def listar_professores(db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    rows = db.execute(text("""
        SELECT p.*, COUNT(a.id) AS qtd_alunos
        FROM professores p
        LEFT JOIN alunos a ON a.professor_id = p.id
        GROUP BY p.id
        ORDER BY p.id
    """)).mappings().all()
    return [dict(r) for r in rows]

@app.post("/professores")
def criar_professor(professor: ProfessorCreate, db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    if professor.email:
        dono_email = db.execute(text(
            "SELECT id FROM usuarios WHERE email = :email"
        ), {"email": professor.email}).mappings().first()
        if dono_email:
            raise HTTPException(status_code=400, detail="Esse e-mail já pertence a outro login")

    resultado = db.execute(text(
        "INSERT INTO professores (nome, email, telefone, especialidade, status) "
        "VALUES (:nome, :email, :telefone, :especialidade, :status)"
    ), professor.model_dump())
    professor_id = resultado.lastrowid

    # Com e-mail: já gera o acesso na hora, igual ao aluno
    acesso = None
    if professor.email:
        acesso = _gerar_codigo_acesso(db, professor_id, professor.nome, professor.email, tipo="professor")

    db.commit()
    if acesso:
        acesso = _enviar_codigo_por_email(acesso)
    return {"mensagem": "Professor criado com sucesso!", "id": professor_id, "acesso": acesso}

@app.put("/professores/{professor_id}")
def atualizar_professor(professor_id: int, professor: ProfessorCreate, db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    resultado = db.execute(text(
        "UPDATE professores SET nome=:nome, email=:email, telefone=:telefone, "
        "especialidade=:especialidade, status=:status WHERE id=:id"
    ), {**professor.model_dump(), "id": professor_id})
    if resultado.rowcount == 0:
        raise HTTPException(status_code=404, detail="Professor não encontrado")
    db.commit()
    return {"mensagem": "Professor atualizado!"}

@app.delete("/professores/{professor_id}")
def excluir_professor(professor_id: int, db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    professor = db.execute(text(
        "SELECT id FROM professores WHERE id = :id"
    ), {"id": professor_id}).mappings().first()
    if not professor:
        raise HTTPException(status_code=404, detail="Professor não encontrado")

    # Aluno não some junto: só fica sem professor até o admin trocar
    db.execute(text("UPDATE alunos SET professor_id = NULL WHERE professor_id = :id"), {"id": professor_id})
    db.execute(text("UPDATE treinos SET professor_id = NULL WHERE professor_id = :id"), {"id": professor_id})
    db.execute(text("DELETE FROM usuarios WHERE professor_id = :id"), {"id": professor_id})
    db.execute(text("DELETE FROM professores WHERE id = :id"), {"id": professor_id})
    db.commit()
    return {"ok": True}

@app.post("/professores/{professor_id}/gerar-acesso")
def gerar_acesso_professor(professor_id: int, db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    professor = db.execute(text(
        "SELECT id, nome, email FROM professores WHERE id = :id"
    ), {"id": professor_id}).mappings().first()
    if not professor:
        raise HTTPException(status_code=404, detail="Professor não encontrado")
    if not professor["email"]:
        raise HTTPException(status_code=400, detail="Professor sem e-mail cadastrado, cadastra o e-mail antes")

    acesso = _gerar_codigo_acesso(db, professor_id, professor["nome"], professor["email"].strip().lower(), tipo="professor")
    db.commit()
    return _enviar_codigo_por_email(acesso)

# === TRAVA DO PROFESSOR ===
def exigir_professor(db: Session = Depends(get_db), usuario_logado: str = Depends(verificar_token)):
    usuario = db.execute(text(
        "SELECT * FROM usuarios WHERE email = :email"
    ), {"email": usuario_logado}).mappings().first()

    if not usuario or usuario["tipo"] != "professor" or not usuario["professor_id"] or not usuario["ativo"] or usuario["primeiro_acesso"]:
        raise HTTPException(status_code=403, detail="Acesso só para professores")

    return usuario

@app.get("/professor/inicio")
def professor_inicio(db: Session = Depends(get_db), usuario=Depends(exigir_professor)):
    professor_id = usuario["professor_id"]

    professor = db.execute(text("""
        SELECT id, nome, email, telefone, especialidade, status
        FROM professores WHERE id = :id
    """), {"id": professor_id}).mappings().first()

    # Só os alunos DELE. Nada de CPF, pagamento e afins passeando.
    alunos = db.execute(text("""
        SELECT a.id, a.nome, a.email, a.telefone, a.status, p.nome AS plano_nome
        FROM alunos a
        LEFT JOIN planos p ON p.id = a.plano_id
        WHERE a.professor_id = :id
        ORDER BY a.nome
    """), {"id": professor_id}).mappings().all()

    treinos = db.execute(text("""
        SELECT t.id, t.titulo, t.exercicios, t.data_treino, a.nome AS aluno_nome
        FROM treinos t
        LEFT JOIN alunos a ON a.id = t.aluno_id
        WHERE t.professor_id = :id
        ORDER BY t.data_treino DESC, t.id DESC
        LIMIT 10
    """), {"id": professor_id}).mappings().all()

    return {
        "professor": dict(professor) if professor else None,
        "alunos": [dict(a) for a in alunos],
        "treinos": [dict(t) for t in treinos],
    }

@app.post("/professor/treinos")
def professor_criar_treino(treino: TreinoCreate, db: Session = Depends(get_db), usuario=Depends(exigir_professor)):
    professor_id = usuario["professor_id"]

    # O aluno tem que ser DELE. Professor não monta treino pra aluno dos outros.
    aluno = db.execute(text("""
        SELECT id FROM alunos WHERE id = :aluno_id AND professor_id = :professor_id
    """), {"aluno_id": treino.aluno_id, "professor_id": professor_id}).mappings().first()
    if not aluno:
        raise HTTPException(status_code=404, detail="Aluno não encontrado entre os seus alunos")

    resultado = db.execute(text("""
        INSERT INTO treinos (aluno_id, professor_id, titulo, exercicios, data_treino)
        VALUES (:aluno_id, :professor_id, :titulo, :exercicios, CURDATE())
    """), {
        "aluno_id": treino.aluno_id,
        "professor_id": professor_id,
        "titulo": treino.titulo,
        "exercicios": treino.exercicios,
    })
    db.commit()
    return {"mensagem": "Treino criado com sucesso!", "id": resultado.lastrowid}

@app.delete("/professor/treinos/{treino_id}")
def professor_excluir_treino(treino_id: int, db: Session = Depends(get_db), usuario=Depends(exigir_professor)):
    # Só apaga treino que ele mesmo montou
    resultado = db.execute(text("""
        DELETE FROM treinos WHERE id = :id AND professor_id = :professor_id
    """), {"id": treino_id, "professor_id": usuario["professor_id"]})
    if resultado.rowcount == 0:
        raise HTTPException(status_code=404, detail="Treino não encontrado")
    db.commit()
    return {"ok": True}

# === CONFIGURAÇÕES DA ACADEMIA ===
@app.get("/configuracoes")
def buscar_configuracoes(db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    cfg = db.execute(text(
        "SELECT nome, telefone, email, endereco FROM configuracoes WHERE id = 1"
    )).mappings().first()
    if not cfg:
        return {"nome": "GymControl", "telefone": None, "email": None, "endereco": None}
    return dict(cfg)

@app.put("/configuracoes")
def salvar_configuracoes(cfg: ConfiguracaoUpdate, db: Session = Depends(get_db), usuario_logado: str = Depends(exigir_admin)):
    db.execute(text("""
        INSERT INTO configuracoes (id, nome, telefone, email, endereco)
        VALUES (1, :nome, :telefone, :email, :endereco)
        ON DUPLICATE KEY UPDATE
            nome = VALUES(nome), telefone = VALUES(telefone),
            email = VALUES(email), endereco = VALUES(endereco)
    """), cfg.model_dump())
    db.commit()
    return {"mensagem": "Configurações salvas!"}

app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
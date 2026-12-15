import os
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from app.schemas import AlunoCreate, PagamentoCreate, PlanoCreate
from pydantic import BaseModel
from app.vita import responder_vita


load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

app = FastAPI(title="GymControl - Vita")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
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

@app.get("/alunos")
def listar_alunos(db: Session = Depends(get_db)):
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
def criar_aluno(aluno: AlunoCreate, db: Session = Depends(get_db)):
    db.execute(text(
        "INSERT INTO alunos (nome, cpf, email, telefone, data_nascimento, data_inicio, plano_id, professor_id, status) "
        "VALUES (:nome, :cpf, :email, :telefone, :data_nascimento, :data_inicio, :plano_id, :professor_id, :status)"
    ), aluno.model_dump())
    db.commit()
    return {"mensagem": "Aluno criado com sucesso!"}

@app.put("/alunos/{aluno_id}")
def atualizar_aluno(aluno_id: int, aluno: AlunoCreate, db: Session = Depends(get_db)):
    db.execute(text(
        "UPDATE alunos SET nome=:nome, cpf=:cpf, email=:email, telefone=:telefone, "
        "data_nascimento=:data_nascimento, data_inicio=:data_inicio, "
        "plano_id=:plano_id, professor_id=:professor_id, status=:status "
        "WHERE id=:id"
    ), {**aluno.model_dump(), "id": aluno_id})
    db.commit()
    return {"mensagem": "Aluno atualizado!"}


@app.delete("/alunos/{aluno_id}")
def excluir_aluno(aluno_id: int, db: Session = Depends(get_db)):
    # Apaga primeiro os pagamentos desse aluno
    db.execute(text("DELETE FROM pagamentos WHERE aluno_id = :id"), {"id": aluno_id})
    # Agora apaga o aluno
    db.execute(text("DELETE FROM alunos WHERE id = :id"), {"id": aluno_id})
    db.commit()
    return {"ok": True}


@app.get("/pagamentos")
def listar_pagamentos(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT p.*, a.nome as aluno_nome
        FROM pagamentos p
        LEFT JOIN alunos a ON a.id = p.aluno_id
        ORDER BY p.id
    """)).mappings().all()
    return [dict(r) for r in rows]

@app.post("/pagamentos")
def criar_pagamento(pag: PagamentoCreate, db: Session = Depends(get_db)):
    db.execute(text(
        "INSERT INTO pagamentos (aluno_id, valor, data_vencimento, data_pagamento, situacao, descricao) "
        "VALUES (:aluno_id, :valor, :data_vencimento, :data_pagamento, :situacao, :descricao)"
    ), pag.model_dump())
    db.commit()
    return {"mensagem": "Pagamento criado com sucesso!"}

# NOVO - Faz o Dar Baixa / Estornar funcionar no pagamentos.html
@app.put("/pagamentos/{pagamento_id}")
def atualizar_pagamento(pagamento_id: int, pag: PagamentoCreate, db: Session = Depends(get_db)):
    db.execute(text(
        "UPDATE pagamentos SET aluno_id=:aluno_id, valor=:valor, data_vencimento=:data_vencimento, "
        "data_pagamento=:data_pagamento, situacao=:situacao, descricao=:descricao "
        "WHERE id=:id"
    ), {**pag.model_dump(), "id": pagamento_id})
    db.commit()
    return {"mensagem": "Pagamento atualizado!"}

# NOVO - Faz o Excluir funcionar no pagamentos.html
@app.delete("/pagamentos/{pagamento_id}")
def excluir_pagamento(pagamento_id: int, db: Session = Depends(get_db)):
    db.execute(text("DELETE FROM pagamentos WHERE id = :id"), {"id": pagamento_id})
    db.commit()
    return {"mensagem": "Pagamento excluído!"}

@app.get("/planos")
def listar_planos(db: Session = Depends(get_db)):
    rows = db.execute(text("SELECT * FROM planos ORDER BY id")).mappings().all()
    return [dict(r) for r in rows]

@app.post("/planos")
def criar_plano(plano: PlanoCreate, db: Session = Depends(get_db)):
    db.execute(text(
        "INSERT INTO planos (nome, valor, duracao_dias) "
        "VALUES (:nome, :valor, :duracao_dias)"
    ), plano.model_dump())
    db.commit()
    return {"mensagem": "Plano criado com sucesso!"}

@app.delete("/planos/{plano_id}")
def excluir_plano(plano_id: int, db: Session = Depends(get_db)):
    db.execute(text("DELETE FROM planos WHERE id = :id"), {"id": plano_id})
    db.commit()
    return {"mensagem": "Plano excluído!"}

def _resumo(db: Session):
    total_alunos = db.execute(text("SELECT COUNT(*) FROM alunos")).scalar() or 0
    alunos_ativos = db.execute(text("SELECT COUNT(*) FROM alunos WHERE status='ativo'")).scalar() or 0
    total_recebido = db.execute(text("SELECT COALESCE(SUM(valor),0) FROM pagamentos WHERE situacao='pago'")).scalar() or 0
    total_atrasado = db.execute(text("SELECT COALESCE(SUM(valor),0) FROM pagamentos WHERE situacao='pendente' AND data_vencimento < CURDATE()")).scalar() or 0
    total_pendente = db.execute(text("SELECT COALESCE(SUM(valor),0) FROM pagamentos WHERE situacao='pendente'")).scalar() or 0
    qtd_venc_hoje = db.execute(text("SELECT COUNT(*) FROM pagamentos WHERE situacao='pendente' AND data_vencimento = CURDATE()")).scalar() or 0
    valor_venc_hoje = db.execute(text("SELECT COALESCE(SUM(valor),0) FROM pagamentos WHERE situacao='pendente' AND data_vencimento = CURDATE()")).scalar() or 0
    qtd_atrasado = db.execute(text("SELECT COUNT(*) FROM pagamentos WHERE situacao='pendente' AND data_vencimento < CURDATE()")).scalar() or 0
    return {
        "total_alunos": int(total_alunos),
        "totalAlunos": int(total_alunos),
        "alunos": int(total_alunos),
        "alunos_cadastrados": int(total_alunos),
        "alunosCadastrados": int(total_alunos),
        "total_cadastrados": int(total_alunos),
        "total": int(total_alunos),
        "alunos_ativos": int(alunos_ativos),
        "alunosAtivos": int(alunos_ativos),
        "ativos": int(alunos_ativos),
        "total_ativos": int(alunos_ativos),
        "totalAtivos": int(alunos_ativos),
        "total_recebido": float(total_recebido),
        "totalRecebido": float(total_recebido),
        "receita": float(total_recebido),
        "total_pago": float(total_recebido),
        "totalPago": float(total_recebido),
        "total_atrasado": float(total_atrasado),
        "totalAtrasado": float(total_atrasado),
        "valor_em_atraso": float(total_atrasado),
        "valorEmAtraso": float(total_atrasado),
        "pagamentos_atrasados": float(total_atrasado),
        "pagamentosAtrasados": float(total_atrasado),
        "atrasado": float(total_atrasado),
        "atrasados": float(total_atrasado),
        "total_pendente": float(total_pendente),
        "totalPendente": float(total_pendente),
        "vencimentos_hoje": int(qtd_venc_hoje),
        "vencimentosHoje": int(qtd_venc_hoje),
        "vencendo_hoje": int(qtd_venc_hoje),
        "vencendoHoje": int(qtd_venc_hoje),
        "vencimento_hoje": int(qtd_venc_hoje),
        "qtd_vencimentos_hoje": int(qtd_venc_hoje),
        "valor_vencimentos_hoje": float(valor_venc_hoje),
        "valorVencimentosHoje": float(valor_venc_hoje),
        "qtd_atrasado": int(qtd_atrasado),
        "qtd_atrasados": int(qtd_atrasado),
    }

@app.get("/dashboard/resumo")
def dashboard_resumo(db: Session = Depends(get_db)):
    return _resumo(db)

@app.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    return _resumo(db)

@app.get("/api/dashboard/resumo")
def dashboard_resumo_api(db: Session = Depends(get_db)):
    return _resumo(db)

@app.get("/api/dashboard")
def dashboard_api(db: Session = Depends(get_db)):
    return _resumo(db)

@app.get("/relatorios")
def relatorios(db: Session = Depends(get_db)):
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

@app.get("/api/relatorios")
def relatorios_api(db: Session = Depends(get_db)):
    return relatorios(db)


class VitaPergunta(BaseModel):
    pergunta: str

@app.post("/vita")
def perguntar_vita(dados: VitaPergunta, db: Session = Depends(get_db)):
    resposta = responder_vita(dados.pergunta, db)
    return {"resposta": resposta}

    
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
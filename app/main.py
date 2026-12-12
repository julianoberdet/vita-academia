from app.schemas import AlunoCreate, PagamentoCreate
from fastapi import FastAPI,Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db
from datetime import date
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Vita Academia API")

@app.get("/")
def home():
    return{"mensagem":"API Vita Academia funcionando!"}

@app.get("/alunos")
def listar_alunos(db:Session = Depends(get_db)):
    result = db.execute(text("SELECT * FROM alunos"))
    alunos = [dict(row) for row in result.mappings()]
    return alunos

@app.post("/alunos")
def criar_aluno(aluno: AlunoCreate, db: Session = Depends(get_db)):
    result = db.execute(
        text("INSERT INTO alunos (nome,cpf,telefone,email,data_nascimento) Values (:nome,:cpf,:telefone,:email,:data_nascimento)"),
        {"nome":aluno.nome,"cpf":aluno.cpf,"telefone":aluno.telefone,"email":aluno.email,"data_nascimento":aluno.data_nascimento}
    )
    db.commit()
    return {"mensagem":"Aluno criado com sucesso!"}


@app.get("/pagamentos")
def listar_pagamentos(db:Session = Depends(get_db)):
    result = db.execute(text("SELECT * FROM pagamentos"))
    pagamentos = [dict(row) for row in result.mappings()]
    return pagamentos

@app.post("/pagamentos")
def criar_pagamento(pagamento: PagamentoCreate, db: Session = Depends(get_db)):
    result = db.execute(
        text("INSERT INTO pagamentos (aluno_id,valor,data_vencimento) Values (:aluno_id,:valor,:data_vencimento)"),
        {"aluno_id":pagamento.aluno_id,"valor":pagamento.valor,"data_vencimento":pagamento.data_vencimento}
    )
    db.commit()
    return {"mensagem":"Pagamento criado com sucesso!"}


@app.post("/pagamentos/{pagamento_id}/dar-baixa")
def dar_baixa_pagamento(pagamento_id: int, db: Session = Depends(get_db)):
    db.execute(
        text("UPDATE pagamentos Set situacao = 'pago',data_pagamento = :hoje WHERE id = :id"),
        {"hoje":date.today(),"id": pagamento_id}
    )
    db.commit()
    return{"mensagem":"Pagamento dado como pago"}

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
from fastapi import FastAPI,Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db

app = FastAPI(title="Vita Academia API")

@app.get("/")
def home():
    return{"mensagem":"API Vita Academia funcionando!"}

@app.get("/alunos")
def listar_alunos(db:Session = Depends(get_db)):
    result = db.execute(text("SELECT * FROM alunos"))
    alunos = [dict(row) for row in result.mappings()]
    return alunos
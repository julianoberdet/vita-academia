from fastapi import FastAPI
app = FastAPI()
@app.get("/")
def home():
    return {"mensagem":"Vita Academia no ar"}

@app.get("/alunos")
def listar_alunos():
    return[{"nome":"Maria"},{"nome":"João"}]
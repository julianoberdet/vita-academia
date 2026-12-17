import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from app.auth import criar_hash_senha

load_dotenv()
engine = create_engine(os.getenv("DATABASE_URL"))

with engine.begin() as db:
    db.execute(text("""
        INSERT INTO usuarios (nome, email, senha_criptografada, tipo, ativo, aluno_id)
        VALUES (:nome, :email, :senha, 'aluno', 1, 5)
        ON DUPLICATE KEY UPDATE senha_criptografada = :senha, tipo = 'aluno', aluno_id = 5
    """), {
        "nome": "Mauro Santos",
        "email": "maurosantos@teste.com",
        "senha": criar_hash_senha("aluno123"),
    })

print("Usuario aluno criado! Email: maurosantos@teste.com | Senha: aluno123")
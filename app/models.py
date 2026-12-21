from sqlalchemy import Column, Integer, String, Boolean, DateTime
from app.database import Base

class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    senha_criptografada = Column(String(255), nullable=False)
    tipo = Column(String(20), nullable=False)
    ativo = Column(Boolean, default=True)
    aluno_id = Column(Integer, nullable=True)
    # Primeiro acesso: código temporário gerado pelo admin
    primeiro_acesso = Column(Boolean, nullable=False, default=False)
    codigo_hash = Column(String(255), nullable=True)
    codigo_expira = Column(DateTime, nullable=True)
    tentativas_codigo = Column(Integer, nullable=False, default=0)
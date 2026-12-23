from sqlalchemy import Column, Integer, String, Boolean, DateTime, Date, Numeric, Text, ForeignKey
from app.database import Base

class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    senha_criptografada = Column(String(255), nullable=False)
    tipo = Column(String(20), nullable=False)
    ativo = Column(Boolean, default=True)
    aluno_id = Column(Integer, ForeignKey("alunos.id"), nullable=True)
    professor_id = Column(Integer, ForeignKey("professores.id"), nullable=True)
    primeiro_acesso = Column(Boolean, nullable=False, default=False)
    codigo_hash = Column(String(255), nullable=True)
    codigo_expira = Column(DateTime, nullable=True)
    tentativas_codigo = Column(Integer, nullable=False, default=0)

class Plano(Base):
    __tablename__ = "planos"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), nullable=False)
    valor = Column(Numeric(10, 2), nullable=False)
    duracao_dias = Column(Integer, nullable=True)

class Professor(Base):
    __tablename__ = "professores"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), nullable=False)
    email = Column(String(100), nullable=True)
    telefone = Column(String(30), nullable=True)
    especialidade = Column(String(100), nullable=True)
    status = Column(String(20), nullable=False, default="ativo")

class Aluno(Base):
    __tablename__ = "alunos"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), nullable=False)
    cpf = Column(String(20), nullable=True)
    email = Column(String(100), nullable=True)
    telefone = Column(String(30), nullable=True)
    data_nascimento = Column(Date, nullable=True)
    data_inicio = Column(Date, nullable=True)
    plano_id = Column(Integer, ForeignKey("planos.id"), nullable=True)
    professor_id = Column(Integer, ForeignKey("professores.id"), nullable=True)
    status = Column(String(20), nullable=False, default="ativo")

class Pagamento(Base):
    __tablename__ = "pagamentos"

    id = Column(Integer, primary_key=True, index=True)
    aluno_id = Column(Integer, ForeignKey("alunos.id"), nullable=False)
    valor = Column(Numeric(10, 2), nullable=False)
    data_vencimento = Column(Date, nullable=True)
    data_pagamento = Column(Date, nullable=True)
    situacao = Column(String(20), nullable=False, default="pendente")
    descricao = Column(String(255), nullable=True)

class Treino(Base):
    __tablename__ = "treinos"

    id = Column(Integer, primary_key=True, index=True)
    aluno_id = Column(Integer, ForeignKey("alunos.id"), nullable=False)
    professor_id = Column(Integer, ForeignKey("professores.id"), nullable=True)
    titulo = Column(String(150), nullable=False)
    exercicios = Column(Text, nullable=False)
    data_treino = Column(Date, nullable=True)

class Configuracao(Base):
    __tablename__ = "configuracoes"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), nullable=False)
    telefone = Column(String(30), nullable=True)
    email = Column(String(100), nullable=True)
    endereco = Column(String(255), nullable=True)
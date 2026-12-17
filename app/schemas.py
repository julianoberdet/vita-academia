from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import date

class AlunoCreate(BaseModel):
    nome: str
    cpf: Optional[str] = None
    email: Optional[str] = None
    telefone: Optional[str] = None
    data_nascimento: Optional[date] = None
    data_inicio: Optional[date] = None
    plano_id: Optional[int] = None
    professor_id: Optional[int] = None
    status: Optional[str] = "ativo"

    @field_validator("cpf", "email", "telefone", "status", mode="before")
    @classmethod
    def empty_str_to_none_str(cls, v):
        if v == "":
            return None
        return v

    @field_validator("data_nascimento", "data_inicio", mode="before")
    @classmethod
    def empty_str_to_none_date(cls, v):
        if v == "" or v is None:
            return None
        return v

    @field_validator("plano_id", "professor_id", mode="before")
    @classmethod
    def empty_str_to_none_int(cls, v):
        if v == "" or v is None:
            return None
        return v

class PagamentoCreate(BaseModel):
    aluno_id: int
    valor: float
    data_vencimento: Optional[date] = None
    data_pagamento: Optional[date] = None
    situacao: Optional[str] = "pendente"
    descricao: Optional[str] = None

    @field_validator("data_vencimento", "data_pagamento", mode="before")
    @classmethod
    def empty_str_to_none_date_pag(cls, v):
        if v == "" or v is None:
            return None
        return v

    @field_validator("descricao", "situacao", mode="before")
    @classmethod
    def empty_str_to_none_str_pag(cls, v):
        if v == "":
            return None
        return v

class PlanoCreate(BaseModel):
    nome: str
    valor: float
    duracao_dias: Optional[int] = None

    @field_validator("duracao_dias", mode="before")
    @classmethod
    def empty_str_to_none_int_plano(cls, v):
        if v == "" or v is None:
            return None
        return v


class LoginRequest(BaseModel):
    email: str
    senha: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import date
import re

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

    @field_validator("nome", mode="before")
    @classmethod
    def limpar_nome(cls, v):
        v = str(v or "").strip()
        if len(v) < 2:
            raise ValueError("Nome muito curto")
        return v

    @field_validator("cpf", "telefone", mode="before")
    @classmethod
    def empty_str_to_none_str(cls, v):
        if v == "":
            return None
        return v.strip() if isinstance(v, str) else v

    @field_validator("email", mode="before")
    @classmethod
    def limpar_email(cls, v):
        if v == "" or v is None:
            return None
        v = str(v).strip().lower()
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError("E-mail inválido")
        return v

    @field_validator("status", mode="before")
    @classmethod
    def validar_status(cls, v):
        if v == "" or v is None:
            return "ativo"
        v = str(v).strip().lower()
        if v not in ("ativo", "inativo"):
            raise ValueError("Status deve ser ativo ou inativo")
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

    @field_validator("valor", mode="before")
    @classmethod
    def validar_valor(cls, v):
        v = float(v)
        if v <= 0:
            raise ValueError("Valor deve ser maior que zero")
        return v

    @field_validator("situacao", mode="before")
    @classmethod
    def validar_situacao(cls, v):
        if v == "" or v is None:
            return "pendente"
        v = str(v).strip().lower()
        if v not in ("pendente", "pago"):
            raise ValueError("Situação deve ser pendente ou pago")
        return v

    @field_validator("data_vencimento", "data_pagamento", mode="before")
    @classmethod
    def empty_str_to_none_date_pag(cls, v):
        if v == "" or v is None:
            return None
        return v

    @field_validator("descricao", mode="before")
    @classmethod
    def empty_str_to_none_desc(cls, v):
        if v == "":
            return None
        return v.strip() if isinstance(v, str) else v

class PlanoCreate(BaseModel):
    nome: str
    valor: float
    duracao_dias: Optional[int] = None

    @field_validator("nome", mode="before")
    @classmethod
    def limpar_nome_plano(cls, v):
        v = str(v or "").strip()
        if len(v) < 2:
            raise ValueError("Nome do plano muito curto")
        return v

    @field_validator("valor", mode="before")
    @classmethod
    def validar_valor_plano(cls, v):
        v = float(v)
        if v <= 0:
            raise ValueError("Valor deve ser maior que zero")
        return v

    @field_validator("duracao_dias", mode="before")
    @classmethod
    def validar_duracao(cls, v):
        if v == "" or v is None:
            return None
        v = int(v)
        if v <= 0:
            raise ValueError("Duração deve ser maior que zero")
        return v

class LoginRequest(BaseModel):
    email: str
    senha: str

    @field_validator("email", mode="before")
    @classmethod
    def limpar_email_login(cls, v):
        return str(v or "").strip().lower()

class PrimeiroAcessoRequest(BaseModel):
    email: str
    codigo: str
    nova_senha: str

    @field_validator("email", mode="before")
    @classmethod
    def limpar_email_pa(cls, v):
        return str(v or "").strip().lower()

    @field_validator("codigo", mode="before")
    @classmethod
    def limpar_codigo(cls, v):
        return str(v or "").strip().upper().replace("-", "").replace(" ", "")

    @field_validator("nova_senha", mode="before")
    @classmethod
    def validar_senha(cls, v):
        v = str(v or "")
        if len(v) < 8:
            raise ValueError("Senha deve ter pelo menos 8 caracteres")
        # bcrypt só lê os primeiros 72 bytes, acima disso é cortado em silêncio
        if len(v.encode("utf-8")) > 72:
            raise ValueError("Senha muito longa")
        return v

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class EsqueciSenhaRequest(BaseModel):
    email: str

    @field_validator("email", mode="before")
    @classmethod
    def limpar_email_esqueci(cls, v):
        return str(v or "").strip().lower()


class ProfessorCreate(BaseModel):
    nome: str
    email: Optional[str] = None
    telefone: Optional[str] = None
    especialidade: Optional[str] = None
    status: Optional[str] = "ativo"

    @field_validator("nome", mode="before")
    @classmethod
    def limpar_nome_professor(cls, v):
        v = str(v or "").strip()
        if len(v) < 2:
            raise ValueError("Nome muito curto")
        return v

    @field_validator("telefone", "especialidade", mode="before")
    @classmethod
    def empty_str_to_none_professor(cls, v):
        if v == "":
            return None
        return v.strip() if isinstance(v, str) else v

    @field_validator("email", mode="before")
    @classmethod
    def limpar_email_professor(cls, v):
        if v == "" or v is None:
            return None
        v = str(v).strip().lower()
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError("E-mail inválido")
        return v

    @field_validator("status", mode="before")
    @classmethod
    def validar_status_professor(cls, v):
        if v == "" or v is None:
            return "ativo"
        v = str(v).strip().lower()
        if v not in ("ativo", "inativo"):
            raise ValueError("Status deve ser ativo ou inativo")
        return v

class TreinoCreate(BaseModel):
    aluno_id: int
    titulo: str
    exercicios: str

    @field_validator("titulo", "exercicios", mode="before")
    @classmethod
    def limpar_texto_treino(cls, v):
        v = str(v or "").strip()
        if len(v) < 2:
            raise ValueError("Preencha o título e os exercícios")
        return v


class ConfiguracaoUpdate(BaseModel):
    nome: str
    telefone: Optional[str] = None
    email: Optional[str] = None
    endereco: Optional[str] = None

    @field_validator("nome")
    @classmethod
    def nome_obrigatorio(cls, v):
        v = v.strip()
        if len(v) < 2:
            raise ValueError("Informe o nome da academia")
        return v

    @field_validator("email", mode="before")
    @classmethod
    def email_valido(cls, v):
        if v is None or str(v).strip() == "":
            return None
        v = str(v).strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v):
            raise ValueError("E-mail inválido")
        return v

    @field_validator("telefone", "endereco", mode="before")
    @classmethod
    def texto_ou_none(cls, v):
        if v is None or str(v).strip() == "":
            return None
        return str(v).strip()
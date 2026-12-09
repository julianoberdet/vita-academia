from pydantic import BaseModel
from typing import Optional
from datetime import date 

class AlunoCreate(BaseModel):
    nome: str
    cpf: str
    data_nascimento: date
    telefone: Optional[str] = None
    email: Optional[str] = None


class PagamentoCreate(BaseModel):
    aluno_id: int
    valor: float
    data_vencimento: date
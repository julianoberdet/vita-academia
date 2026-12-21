import os
from passlib.context import CryptContext
from jose import jwt
from datetime import datetime, timedelta, timezone
from app.models import Usuario
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
load_dotenv()


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise ValueError("SECRET_KEY não encontrada no .env! Bota a chave no .env!")

ALGORITHM = "HS256"
TEMPO_EXPIRA = 30


def criar_hash_senha(senha):
    return pwd_context.hash(senha)


def verificar_senha(senha_digitada, senha_salva_no_banco):
    return pwd_context.verify(senha_digitada, senha_salva_no_banco)


def buscar_usuario_por_email(db, email_digitado):
    usuario = db.query(Usuario).filter(Usuario.email == email_digitado).first()
    return usuario


def criar_token(dados):
    dados_para_cracha = dados.copy()
    expira = datetime.now(timezone.utc) + timedelta(minutes=TEMPO_EXPIRA)
    dados_para_cracha.update({"exp": expira})
    token = jwt.encode(dados_para_cracha, SECRET_KEY, algorithm=ALGORITHM)
    return token


def fazer_login(email_digitado, senha_digitada, db):
    usuario = buscar_usuario_por_email(db, email_digitado)
    if not usuario:
        return None

    senha_correta = verificar_senha(senha_digitada, usuario.senha_criptografada)
    if not senha_correta:
        return None

    token = criar_token({"sub": email_digitado, "cargo": usuario.tipo})
    return {
        "token": token,
        "user": {
            "email": usuario.email,
            "nome": usuario.nome,
            "cargo": usuario.tipo,
        },
    }


security = HTTPBearer()
def verificar_token(credenciais: HTTPAuthorizationCredentials = Depends(security)):
    token = credenciais.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")
        if email is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return email
    except jwt.JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido ou expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )

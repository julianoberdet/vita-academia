import os
from passlib.context import CryptContext
from jose import jwt
from datetime import datetime, timedelta, timezone
from app.models import Usuario
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
load_dotenv()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise ValueError("SECRET_KEY não encontrada no .env! Bota a chave no .env!")

ALGORITHM = "HS256"
TEMPO_EXPIRA = 30

# Hash falso só pra gastar o mesmo tempo quando o e-mail não existe
HASH_FALSO = pwd_context.hash("senha-que-nao-existe")

def criar_hash_senha(senha):
    return pwd_context.hash(senha)

def verificar_senha(senha_digitada, senha_salva_no_banco):
    try:
        return pwd_context.verify(senha_digitada, senha_salva_no_banco)
    except Exception:
        return False

def buscar_usuario_por_email(db, email_digitado):
    email = str(email_digitado or "").strip().lower()
    usuario = db.query(Usuario).filter(Usuario.email == email).first()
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
        # Gasta o mesmo tempo de uma conferência de verdade
        verificar_senha(senha_digitada, HASH_FALSO)
        return None

    senha_correta = verificar_senha(senha_digitada, usuario.senha_criptografada)
    if not senha_correta:
        return None

    # Desativado não entra, e quem tá em primeiro acesso
    # só entra criando a senha dele pelo código
    if not usuario.ativo or usuario.primeiro_acesso:
        return None

    token = criar_token({"sub": usuario.email, "cargo": usuario.tipo})
    return {
        "token": token,
        "user": {
            "email": usuario.email,
            "nome": usuario.nome,
            "cargo": usuario.tipo,
        },
    }

security = HTTPBearer(auto_error=False)
def verificar_token(request: Request, credenciais: HTTPAuthorizationCredentials = Depends(security)):
    # Token vem do cookie HttpOnly, que o JavaScript não consegue ler.
    # O cabeçalho ainda é aceito por enquanto, pra não quebrar
    # nada na transição. Na etapa 3 ele sai daqui.
    token = request.cookies.get("gymcontrol_token")
    if not token and credenciais:
        token = credenciais.credentials
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Não logado",
            headers={"WWW-Authenticate": "Bearer"},
        )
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
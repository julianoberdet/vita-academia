from getpass import getpass
from app.database import SessionLocal
from app.models import Usuario
from app.auth import criar_hash_senha, buscar_usuario_por_email

db = SessionLocal()

nome = input("Nome do admin: ")
email = input("E-mail do admin: ").strip().lower()
senha = getpass("Senha do admin (não aparece na tela): ")

existente = buscar_usuario_por_email(db, email)
if existente:
    print("Já existe usuário com esse e-mail!")
else:
    admin = Usuario(
        nome=nome,
        email=email,
        senha_criptografada=criar_hash_senha(senha),
        tipo="admin",
        ativo=True,
    )
    db.add(admin)
    db.commit()
    print(f"Admin {nome} criado com sucesso!")

db.close()
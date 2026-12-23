import os
import smtplib
from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv()

def enviar_codigo(destinatario, codigo, validade="10 minutos"):
    remetente = os.getenv("EMAIL_REMETENTE")
    senha = os.getenv("EMAIL_SENHA_APP")

    msg = EmailMessage()
    msg["From"] = f"GymControl <{remetente}>"
    msg["To"] = destinatario
    msg["Subject"] = "Seu código de verificação - GymControl"
    msg.set_content(
        f"Olá!\n\n"
        f"Seu código de verificação é: {codigo}\n\n"
        f"Ele expira em {validade}. Se você não solicitou, ignore este e-mail."
    )

    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as smtp:
        smtp.login(remetente, senha)
        smtp.send_message(msg)
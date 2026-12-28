import os
import requests
from dotenv import load_dotenv

load_dotenv()

def enviar_codigo(destinatario, codigo, validade="10 minutos"):
    api_key = os.getenv("BREVO_API_KEY")
    remetente_email = os.getenv("BREVO_SENDER_EMAIL")
    remetente_nome = os.getenv("BREVO_SENDER_NAME", "GymControl")

    url = "https://api.brevo.com/v3/smtp/email"
    headers = {
        "accept": "application/json",
        "api-key": api_key,
        "content-type": "application/json",
    }
    payload = {
        "sender": {"name": remetente_nome, "email": remetente_email},
        "to": [{"email": destinatario}],
        "subject": "Seu código de verificação - GymControl",
        "textContent": (
            f"Olá!\n\n"
            f"Seu código de verificação é: {codigo}\n\n"
            f"Ele expira em {validade}. Se você não solicitou, ignore este e-mail."
        ),
    }

    response = requests.post(url, json=payload, headers=headers, timeout=15)
    response.raise_for_status()
    return response.json()
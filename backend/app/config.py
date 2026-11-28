"""Configuração lida do .env (na raiz do repo). Nenhuma chave fica no código."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")  # backend/app/config.py -> raiz

ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")
ELEVENLABS_AGENT_ID = os.getenv("ELEVENLABS_AGENT_ID", "")
ELEVENLABS_PHONE_NUMBER_ID = os.getenv("ELEVENLABS_PHONE_NUMBER_ID", "")
# Twilio (dona do número que a ElevenLabs usa): só para desligar a ligação quando a pessoa cancela.
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
NUMERO_CENTRAL_TESTE = os.getenv("NUMERO_CENTRAL_TESTE", "")
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "")

# Quanto tempo a webhook tool espera a pessoa responder no app.
TIMEOUT_RESPOSTA_S = float(os.getenv("TIMEOUT_RESPOSTA_S", "20"))

# "telefone" (Twilio, padrão) ou "navegador" (plano B: a central atende em /central, sem Twilio).
MODO_LIGACAO = os.getenv("MODO_LIGACAO", "telefone").strip().lower()

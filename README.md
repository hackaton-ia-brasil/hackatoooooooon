# Socorro para pessoas surdas — hackathon

A pessoa toca em ícones; um agente de voz (ElevenLabs + Twilio) liga para a central de **teste** e conversa com o atendente. Quando o atendente pergunta algo novo, a pergunta vira ícones no app.

> ⚠️ Nunca ligar para emergência real. O backend só disca `NUMERO_CENTRAL_TESTE` e bloqueia 190/192/193/199/112/911 ([backend/seguranca.py](backend/seguranca.py)).

## Setup
```bash
cp .env.example .env   # preencha os valores; .env não vai pro Git
```

## Backend (FastAPI, Python 3.11+)
```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```
Docs interativas: http://localhost:8000/docs · ngrok: `ngrok http 8000` → coloque a URL em `PUBLIC_BASE_URL`.

## Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
Abre em http://localhost:5173.

## Estrutura
- `backend/main.py` — rotas, WebSocket, webhook tool (Pierre)
- `backend/traducao.py` — pergunta → ícones, texto → frase (Gustavo)
- `agente/prompt.md` — prompt do agente ElevenLabs (Sofia)
- `frontend/src/` — telas (Luciana)
- `contrato/` — exemplos JSON das mensagens entre IA, backend e app

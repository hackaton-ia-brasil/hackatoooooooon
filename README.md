# Socorro para pessoas surdas — hackathon

A pessoa toca em ícones; um agente de voz (ElevenLabs + Twilio) liga para a central de **teste** e conversa com o atendente. Quando o atendente pergunta algo novo, a pergunta vira ícones no app.

> ⚠️ Nunca ligar para emergência real. O backend só disca `NUMERO_CENTRAL_TESTE` e bloqueia 190/192/193/199/112/911 ([backend/app/services/seguranca.py](backend/app/services/seguranca.py)).

## Setup
```bash
cp .env.example .env   # preencha os valores; .env não vai pro Git
```

## Backend (FastAPI, Python 3.11+)
```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
pytest -q          # testes
```
Docs interativas: http://localhost:8000/docs · ngrok: `ngrok http 8000` → coloque a URL em `PUBLIC_BASE_URL`.

**Ligação real:** `POST /casos/{id}/ligar` só liga de verdade com `ELEVENLABS_API_KEY`, `ELEVENLABS_AGENT_ID` e `ELEVENLABS_PHONE_NUMBER_ID` no `.env`.
Sem elas, fica em modo stub e devolve o que seria enviado (+ `faltando_no_env`). Sempre disca só `NUMERO_CENTRAL_TESTE`.
Os testes (`cd backend && pytest`) nunca ligam de verdade.

## Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
Abre em http://localhost:5173.

## Estrutura
- `backend/app/` — rotas, WebSocket, webhook tool (Pierre)
  - `routes/` (casos, ws, tools, geocode) · `services/` (estados, espera, elevenlabs, seguranca, geocode, ia) · `models/` · `store.py` (tudo em memória)
- `backend/tests/` — teste do fluxo completo (pytest)
- `backend/traducao.py` — pergunta → ícones, texto → frase (Gustavo)
- `agente/prompt.md` — prompt do agente ElevenLabs (Sofia)
- `frontend/src/` — telas (Luciana)
- `contrato/` — exemplos JSON das mensagens entre IA, backend e app

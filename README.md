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
Docs interativas: http://localhost:8000/docs

Túnel público (só quem roda o backend; ngrok 3 recente: `brew install ngrok` no Mac, `sudo snap install ngrok` no Linux): preencha `NGROK_AUTHTOKEN` e `NGROK_DOMAIN` no `.env` e, com o backend rodando, rode `./tunel.sh` na raiz.
A URL fica fixa (`https://<NGROK_DOMAIN>`): é ela que vai nas tools da ElevenLabs, no app e em `PUBLIC_BASE_URL`. No navegador, mande o header `ngrok-skip-browser-warning: true` nas chamadas ao backend.

**App no celular:** compile o app (`cd frontend && VITE_MOCK=false npm run build`; sem o `VITE_MOCK=false`, um `frontend/.env` copiado do exemplo gera o app de mentira) e reinicie o backend: ele passa a servir o app em `/` (a API continua nas mesmas rotas; saúde em `GET /saude`). Abra `https://<NGROK_DOMAIN>` no celular: app e API no mesmo endereço, com HTTPS, então o GPS funciona. Na primeira visita o ngrok mostra um aviso; toque em "Visit Site".

**Ligação real:** `POST /casos/{id}/ligar` só liga de verdade com `ELEVENLABS_API_KEY`, `ELEVENLABS_AGENT_ID` e `ELEVENLABS_PHONE_NUMBER_ID` no `.env`.
Sem elas, fica em modo stub e devolve o que seria enviado (+ `faltando_no_env`). Sempre disca só `NUMERO_CENTRAL_TESTE`.
Os testes (`cd backend && pytest`) nunca ligam de verdade.

**Cancelar:** `POST /casos/{id}/cancelar` desliga a ligação pela API da Twilio (precisa de `TWILIO_ACCOUNT_SID` e `TWILIO_AUTH_TOKEN` no `.env`) e marca o caso como `sem_confirmacao`. Como só existe um número de teste, `POST /casos/{id}/ligar` também desliga qualquer outra ligação ainda aberta antes de discar.

## Ligação rápida (triagem + medição)
- **Antes de ligar** (o app atual não usa mais; manda `triagem: []` e faz a triagem durante a chamada): o backend oferece `GET /triagem/{tipo}` (3 perguntas por serviço, em ícones) e aceita as respostas em `POST /casos`, no campo `triagem` ([contrato/caso.json](contrato/caso.json)). O agente já fala essas respostas junto com o endereço; se o atendente perguntar de novo, o próprio agente responde pelo que está na triagem. Detalhes além dela (tipo, como é, dificuldade) vão para a pessoa por `perguntar_pessoa`.
- **Triagem durante a chamada** (a que o app usa): enquanto a ligação chama, o app manda `{"tipo": "pre_resposta", "pergunta_id", "pergunta", "id", "rotulo"}` pelo WebSocket. O backend guarda no caso (a última resposta de cada pergunta vale) e devolve tudo ao agente em `atualizar_estado("atendeu")`, no campo `triagem_durante_chamada`. O que chega depois do atendimento o agente não recebe; daí em diante vale `perguntar_pessoa`.
- **Medição:** `GET /casos/{id}/tempos` mostra quanto levou até atender, até repassar os dados, até confirmar o socorro e quanto tempo a ligação ficou parada em cada pergunta ([contrato/tempos.json](contrato/tempos.json)). `GET /tempos` traz as médias de todas as ligações desde que o backend subiu.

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

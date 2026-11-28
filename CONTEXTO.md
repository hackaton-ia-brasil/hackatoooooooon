# Contexto

Estamos num hackathon de 1 dia (prazo 16h). Projeto: app de socorro para pessoas surdas. A pessoa toca em ícones no app; uma IA liga para a "central", fala o pedido e conversa com o atendente. Quando o atendente pergunta algo que não está no caso, a pergunta vira ícones na tela da pessoa, ela toca e a IA responde por voz.

## Equipe

4 pessoas trabalhando em paralelo no mesmo repo:

- **Sofia (IA):** agente de voz na ElevenLabs (ElevenAgents, LLM Gemini, ligação via integração nativa com Twilio).
- **Gustavo (IA/dados):** funções Python com Gemini: pergunta do atendente → ícones; texto livre → frase clara.
- **Pierre (backend):** FastAPI + WebSocket, inicia a ligação, endpoint da webhook tool.
- **Luciana (frontend):** React web, mobile-first.

## Tarefa

Criar SÓ o esqueleto do monorepo, com stubs, para todos começarem em paralelo. Antes de criar arquivos, me mostre a estrutura proposta em poucas linhas e espere meu ok.

## Estrutura desejada

- `backend/` (FastAPI, Python 3.11+)
  - `POST /casos` → cria o caso (tipo: policia|bombeiro|samu, num_pessoas, lat, lon, endereco, complemento, referencia). Guarda em memória (dict), sem banco.
  - `POST /casos/{id}/ligar` → inicia a ligação de saída pela API da ElevenLabs (Twilio), passando o caso como dynamic variables. Deixe como stub com TODO e o link da doc; não invente o formato da API: confira na documentação oficial da ElevenLabs antes de implementar.
  - `POST /tools/perguntar_pessoa` → webhook chamado pelo agente. Recebe `{caso_id, pergunta}`, chama `traducao.pergunta_para_icones`, envia ao app pelo WebSocket e espera a resposta com tempo limite configurável (padrão 20 s). Se estourar, devolve `{"resposta": "sem_resposta"}`.
  - `WS /ws/{caso_id}` → canal com o app (perguntas, respostas, estados da ligação).
  - `GET /geocode?lat=&lon=` → endereço via Nominatim (com User-Agent próprio e cache simples).
  - `traducao.py` (do Gustavo): `pergunta_para_icones(pergunta, caso) -> dict` no contrato abaixo; `texto_para_frase(texto, caso) -> str`. Por enquanto devolvem respostas fixas (mock).
  - `agente/prompt.md` (da Sofia): arquivo vazio com um TODO.
- `frontend/` (React + Vite): uma página com o botão "Pedir socorro" e uma tela de conversa que renderiza o contrato a partir de um JSON falso (mock). Sem biblioteca de UI pesada.
- `contrato/`: exemplos JSON das mensagens.
- `.env.example`, `.gitignore` (incluindo `.env`), README curto com como rodar backend e frontend.

## Contrato

IA → app:

```json
{"tipo":"pergunta","pergunta_original":"o cara tá armado?","pergunta_simples":"Ele tem arma?","opcoes":[{"id":"arma","icone":"🔫","rotulo":"Tem arma"},{"id":"sem_arma","icone":"✋","rotulo":"Sem arma"},{"id":"nao_sei","icone":"❓","rotulo":"Não sei"}],"permite_texto_livre":true}
```

Respostas (app → backend):

```json
{"tipo":"opcao","id":"nao_sei"}
{"tipo":"texto","texto":"..."}
{"tipo":"nao_entendi"}
```

Estados (backend → app):

```json
{"tipo":"estado","estado":"montado|ligando|atendeu|dados_repassados|socorro_confirmado|sem_confirmacao"}
```

## Variáveis no `.env.example` (sem valores)

`ELEVENLABS_API_KEY`, `ELEVENLABS_AGENT_ID`, `ELEVENLABS_PHONE_NUMBER_ID`, `GEMINI_API_KEY`, `NUMERO_CENTRAL_TESTE`, `PUBLIC_BASE_URL` (URL do ngrok).

## Regras obrigatórias

- Nunca ligar para números de emergência reais. O endpoint de ligar só pode discar `NUMERO_CENTRAL_TESTE`; recuse qualquer outro número e bloqueie explicitamente 190, 192, 193, 199, 112 e 911.
- Nenhuma chave no código nem no Git.
- Código simples e legível; é um protótipo de hackathon. Sem autenticação, sem banco, sem Docker.
- Ao terminar: rode o backend e o frontend uma vez para confirmar que sobem, e me diga em 5 linhas o que cada pessoa deve abrir para começar.

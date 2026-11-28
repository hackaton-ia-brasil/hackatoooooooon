# App da vítima (frontend)

React + Vite + TypeScript, mobile-first. Fluxo: serviço → endereço → (ajuste) → ligando → conversa.

## Rodar

```bash
cd frontend
npm install
cp .env.example .env    # VITE_MOCK=true
npm run dev
```

- `VITE_MOCK=true`: simula o backend inteiro (caso, estados e duas perguntas). Não precisa de servidor.
- `VITE_MOCK_ATENDE_EM` (só no mock, padrão 14): segundos até a central "atender". Use `3` para ensaiar o atendimento rápido (pré-triagem interrompida) e `14` ou mais para responder todas.
- `VITE_MOCK=false`: usa `POST /api/casos` e `ws(s)://<mesma origem>/ws/casos/{caso_id}`.

Para testar em modo real no dev, rode o FastAPI e acesse o build servido por ele (abaixo), ou use `npm run dev` com um proxy próprio.

## Build

```bash
npm run build   # gera frontend/dist/
```

No FastAPI, monte o `dist/` depois das rotas da API:

```python
app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="app")
```

## Contrato

Os tipos estão em [`src/contrato.ts`](src/contrato.ts).

Criar o caso: `POST /api/casos`

```json
{ "servico": "samu", "endereco": "Rua X, 123, Bairro, João Pessoa - PB", "lat": -7.115, "lon": -34.86, "endereco_corrigido": false }
```

Resposta: `{ "caso_id": "abc123" }`

Eventos do backend (WebSocket):

```json
{ "tipo": "estado", "estado": "ligando | central_atendeu | dados_repassados | socorro_confirmado | sem_confirmacao | ligacao_caiu" }
{ "tipo": "pergunta", "pergunta_id": "p1", "pergunta_original": "a pessoa tá respirando?", "pergunta_simples": "A pessoa está respirando?",
  "opcoes": [{ "id": "sim", "icone": "sim", "rotulo": "Sim" }], "permite_texto_livre": true }
```

Chaves de `icone`: `sim`, `nao`, `nao_sei`, `arma`, `sem_arma`, `pessoa`, `ferido`, `fogo` (desconhecida vira `?`).
Qualquer estado diferente de `ligando` leva o app à tela de conversa. "Socorro a caminho" só aparece com `socorro_confirmado`.
Se o WebSocket fechar sem o app pedir, ele mostra "Ligação caiu".

Respostas do app:

```json
{ "tipo": "opcao", "pergunta_id": "p1", "id": "nao_sei" }
{ "tipo": "texto", "pergunta_id": "p1", "texto": "..." }
{ "tipo": "nao_entendi", "pergunta_id": "p1" }
{ "tipo": "pre_resposta", "pergunta_id": "samu_respirando", "pergunta": "A pessoa está respirando?", "id": "nao", "rotulo": "Não" }
```

Mensagens enviadas antes de o WebSocket abrir ficam numa fila e saem assim que ele conecta.

## Pré-triagem

Enquanto a ligação chama, a tela "Ligando" faz de 3 a 4 perguntas padrão do serviço (em [`src/preTriagem.ts`](src/preTriagem.ts)). Regras:

- A ligação começa ao abrir a tela; as perguntas só ocupam a espera.
- Ao chegar `central_atendeu`, as perguntas param na hora e o app vai para a conversa.
- Toda pergunta tem "Não sei" e "Pular". Cada resposta (inclusive `nao_sei`) gera um `pre_resposta`; perguntas puladas não geram nada.
- Ids: `samu_quem`, `samu_acordada`, `samu_respirando`, `samu_sangue`, `pol_agressor`, `pol_arma`, `pol_ferido`, `pol_escondido`, `bomb_fogo`, `bomb_preso`, `bomb_ferido`.
- Se a ligação cair e a pessoa tocar em "Tentar de novo", as respostas já dadas são reenviadas no caso novo.

No mock, a primeira pergunta do atendente é sempre uma que não está na pré-triagem, e a segunda é a primeira pré-pergunta que ficou sem resposta (se houver). Isso mostra que a IA não repete o que já sabe.

### Nota para o backend

- Guardar cada `pre_resposta` em `caso.pre_triagem` (lista de pares pergunta → rótulo; uma nova resposta para o mesmo `pergunta_id` substitui a anterior).
- **Atenção:** as variáveis dinâmicas da ElevenLabs são definidas quando a ligação começa, e as respostas chegam depois. O agente precisa buscar o contexto quando o atendente atende: uma webhook tool `obter_contexto_caso` (devolve endereço, serviço e a pré-triagem atual) que o prompt manda chamar **antes** da frase de abertura.
- Abertura sugerida: "Chamada de acessibilidade para pessoa surda. [serviço] na [endereço]. Segundo a pessoa: [respostas]." Respostas "Não sei" entram como "a pessoa não sabe se [pergunta]".
- A IA nunca inventa: só repassa o que a vítima tocou, sempre como "segundo a pessoa".
- Quando o atendente perguntar algo que já está na pré-triagem, a IA responde sozinha, sem mandar a pergunta para a tela.

## Atalho rápido e instalação

- O app é um PWA (manifesto + ícones): pode ser instalado na tela inicial. Exige HTTPS fora do `localhost`.
- `/?servico=samu|policia|bombeiros` pula a tela 1. No Android, segurar o ícone mostra esses três atalhos.
- `/?configurar` (ou o link "Configurar atalho rápido" na tela 1) abre o passo a passo por marca: Botão de Ação e Tocar atrás no iPhone, botão lateral na Samsung, Quick Tap no Pixel, Quick Launch na Motorola, Tocar atrás na Xiaomi.

## Localização e VLibras

- GPS com limite de 5 s; se falhar ou for negado, usa o endereço de demonstração (Av. Epitácio Pessoa, 1000, Tambaú). Endereço via Nominatim; mapa Leaflet + OpenStreetMap.
- VLibras: widget oficial (`vlibras-plugin.js`) com a avatar Hosana, aberto automaticamente e posicionado sobre o `LibrasPanel` de cada tela. A tradução é disparada por um clique sintético no texto do painel. Os outros cliques do app são marcados para o widget ignorar, então os botões funcionam com um toque. Se o VLibras não carregar, o painel mostra só a mão e o texto.

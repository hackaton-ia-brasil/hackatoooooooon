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
```

## Localização e VLibras

- GPS com limite de 5 s; se falhar ou for negado, usa o endereço de demonstração (Av. Epitácio Pessoa, 1000, Tambaú). Endereço via Nominatim; mapa Leaflet + OpenStreetMap.
- VLibras: widget oficial (`vlibras-plugin.js`) com a avatar Hosana, aberto automaticamente e posicionado sobre o `LibrasPanel` de cada tela. A tradução é disparada por um clique sintético no texto do painel. Os outros cliques do app são marcados para o widget ignorar, então os botões funcionam com um toque. Se o VLibras não carregar, o painel mostra só a mão e o texto.

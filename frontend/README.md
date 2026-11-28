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
- `VITE_MOCK=false`: conversa com o backend FastAPI de `backend/`. No `npm run dev`, o Vite faz proxy de `/casos`, `/triagem` e `/ws` para `VITE_BACKEND` (padrão `http://localhost:8000`).
- `VITE_API_URL` (opcional): URL absoluta do backend, se o app for servido de outra origem (ex.: o domínio do ngrok). Vazio = mesma origem.

Testar com o backend real (sem chaves da ElevenLabs ele fica em modo stub e não disca):

```bash
cd backend && NUMERO_CENTRAL_TESTE=+5583900000000 uvicorn app.main:app --port 8000
cd frontend && VITE_MOCK=false npm run dev
```

Para simular o atendente: `POST /tools/atualizar_estado {"caso_id": "...", "estado": "atendeu"}` e `POST /tools/perguntar_pessoa {"caso_id": "...", "pergunta": "o cara tá armado?"}`.

## Build

```bash
npm run build   # gera frontend/dist/
```

No FastAPI, monte o `dist/` depois das rotas da API (o `GET /` de saúde precisaria ir para outra rota, ex. `/saude`). Assim o túnel do ngrok serve app e API na mesma origem, com HTTPS, e dá para abrir no celular:

```python
app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="app")
```

## Contrato

Os tipos internos do app estão em [`src/contrato.ts`](src/contrato.ts). Em modo real, [`src/api.ts`](src/api.ts) adapta para o contrato do backend (`contrato/` na raiz):

| App | Backend |
|---|---|
| criar caso | `POST /casos` com `{tipo, lat, lon, endereco, complemento, referencia, triagem: []}` (`bombeiros` vira `bombeiro`); resposta `id`. `complemento` e `referencia` só levam o que a pessoa escreveu (vazios se não escreveu) |
| ligar | `POST /casos/{id}/ligar`, chamado assim que o WebSocket abre (a ligação não espera nada) |
| cancelar | `POST /casos/{id}/cancelar` ao tocar em "Cancelar ligação" e antes de "Tentar de novo": o backend desliga o telefone na Twilio. Só fechar o WebSocket não desliga |
| WebSocket | `/ws/{id}` |
| `central_atendeu` | estado `atendeu` (`montado` é ignorado) |
| `pergunta_id` | o backend não manda; o app gera um |
| `icone` | emoji do backend; o app usa o `id` da opção (`sim`, `nao`, `arma`…) para escolher o ícone e, se não conhecer, mostra o emoji |
| respostas | `opcao`, `texto`, `nao_entendi` (o campo extra `pergunta_id` é ignorado pelo backend) |
| `pre_resposta` | **falta implementar no backend** (hoje o WebSocket ignora; ver "Pré-triagem") |

Formato interno (o mesmo do mock):

Criar o caso:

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
{ "tipo": "pre_resposta", "pergunta_id": "samu_respirando", "pergunta": "A pessoa está respirando?", "assunto": "Respiração", "id": "nao", "rotulo": "Não respira" }
```

Mensagens enviadas antes de o WebSocket abrir ficam numa fila e saem assim que ele conecta.

## Pré-triagem

**Decisão do time:** a ligação começa na hora e as perguntas aparecem enquanto chama, sem atrasar nada. Cada resposta vai pelo WebSocket como `pre_resposta`. Isso substitui a triagem antes de ligar (`GET /triagem/{tipo}` + `triagem` no `POST /casos`).

As perguntas ficam só em [`src/preTriagem.ts`](src/preTriagem.ts). Juntam o melhor das duas versões: as perguntas do app, os rótulos descritivos e o `assunto` da triagem do backend, e "Está sangrando muito?" no lugar de "Tem sangue?".

| Serviço | Pergunta (`pergunta_id`) | Assunto | Opções |
|---|---|---|---|
| SAMU | Quem precisa de ajuda? (`samu_quem`) | Quem precisa de ajuda | Eu · Outra pessoa · Não sei |
| SAMU | A pessoa está acordada? (`samu_acordada`) | Consciência | Acordada · Desmaiada · Não sei |
| SAMU | A pessoa está respirando? (`samu_respirando`) | Respiração | Respira · Não respira · Não sei |
| SAMU | Está sangrando muito? (`samu_sangue`) | Sangramento | Sangra muito · Pouco ou nada · Não sei |
| Polícia | O agressor ainda está aí? (`pol_agressor`) | Agressor no local | Ainda está aqui · Foi embora · Não sei |
| Polícia | Ele tem arma? (`pol_arma`) | Arma | Tem arma · Sem arma · Não sei |
| Polícia | Alguém está ferido? (`pol_ferido`) | Feridos | Tem ferido · Ninguém ferido · Não sei |
| Polícia | Você está escondido? (`pol_escondido`) | Pessoa escondida | Estou escondido · Não estou · Não sei |
| Bombeiros | Tem fogo ou fumaça? (`bomb_fogo`) | Fogo | Fogo · Só fumaça · Sem fogo · Não sei |
| Bombeiros | Tem alguém preso? (`bomb_preso`) | Pessoa presa | Alguém preso · Todos saíram · Não sei |
| Bombeiros | Alguém está ferido? (`bomb_ferido`) | Feridos | Tem ferido · Ninguém ferido · Não sei |

Regras:

- A ligação começa ao abrir a tela; as perguntas só ocupam a espera.
- Ao chegar o estado `atendeu`, as perguntas param na hora e o app vai para a conversa.
- Toda pergunta tem "Não sei" e "Pular". Cada resposta (inclusive `nao_sei`) gera um `pre_resposta`; perguntas puladas não geram nada.
- No SAMU, "Quem precisa de ajuda? → Eu" pula consciência e respiração (quem está usando o celular está acordado e respirando).
- Se a ligação cair e a pessoa tocar em "Tentar de novo", as respostas já dadas são reenviadas no caso novo.

No mock, a primeira pergunta do atendente é sempre uma que não está na pré-triagem, e a segunda é a primeira pré-pergunta que ficou sem resposta (se houver). Isso mostra que a IA não repete o que já sabe.

### O que falta no backend

1. **`ws.py`:** aceitar `pre_resposta` (hoje só `opcao`, `texto` e `nao_entendi` passam) e guardar em `caso.pre_triagem`. Uma resposta nova para o mesmo `pergunta_id` substitui a anterior.
2. **Contexto no atendimento:** as variáveis dinâmicas da ElevenLabs são definidas quando a ligação começa, e as respostas chegam depois. Criar a webhook tool `obter_contexto_caso` (devolve serviço, endereço e a pré-triagem atual) e mandar o agente chamá-la **antes** da frase de abertura.
3. **Abertura:** "Chamada de acessibilidade para pessoa surda. [serviço] na [endereço]. Segundo a pessoa: [assunto: rótulo, …]." Respostas `nao_sei` entram como "a pessoa não sabe [assunto]". A IA nunca inventa: só repassa o que a vítima tocou, sempre como "segundo a pessoa".
4. **Não repetir:** quando o atendente perguntar algo que já está na pré-triagem, a IA responde sozinha, sem mandar a pergunta para a tela.
5. **Aposentar a triagem antiga:** `GET /triagem/{tipo}`, o campo `triagem` do `POST /casos` (o app manda `[]`) e a variável `{{triagem}}` deixam de ser usados. A lista de perguntas do `services/triagem.py` foi incorporada à do app.

## Atalho rápido e instalação

- O app é um PWA (manifesto + ícones): pode ser instalado na tela inicial. Exige HTTPS fora do `localhost`.
- `/?servico=samu|policia|bombeiros` pula a tela 1. No Android, segurar o ícone mostra esses três atalhos.
- `/?configurar` (ou o link "Configurar atalho rápido" na tela 1) abre o passo a passo por marca: Botão de Ação e Tocar atrás no iPhone, botão lateral na Samsung, Quick Tap no Pixel, Quick Launch na Motorola, Tocar atrás na Xiaomi.

## Localização e VLibras

- GPS com limite de 10 s. Se falhar ou for negado: no mock, usa o endereço de demonstração (Av. Epitácio Pessoa, 1000, Tambaú); em modo real, nunca propõe endereço falso e vai direto para "Não achamos sua localização", com o campo de endereço aberto e o mapa do Brasil (`lat`/`lon` vão como `null` se a pessoa só escrever). Endereço via Nominatim; mapa Leaflet + OpenStreetMap. Nas telas de endereço, "Adicionar número ou referência" abre dois campos opcionais (número/casa/apto e ponto de referência).
- VLibras: widget oficial (`vlibras-plugin.js`) com a avatar Hosana, aberto automaticamente e posicionado sobre o `LibrasPanel` de cada tela. A tradução é disparada por um clique sintético no texto do painel. Os outros cliques do app são marcados para o widget ignorar, então os botões funcionam com um toque. Se o VLibras não carregar, o painel mostra só a mão e o texto.

## Conexão e vibração

- Se o WebSocket cair, o app reconecta ao mesmo `/ws/{id}` com espera crescente (1 s, 2 s, 4 s, 8 s, 16 s) e mostra "Reconectando…". O `/ligar` não é chamado de novo. "Ligação caiu" e "Tentar de novo" só aparecem com `sem_confirmacao` ou depois de 5 tentativas sem sucesso.
- Uma `pergunta` que chega durante a pré-triagem leva direto para a conversa e nunca fica escondida atrás do "Resposta enviada".
- Vibração: usa o `src/vibrar.js` da equipe (regras lá). O botão "Vibração" aparece no rodapé da tela "Ligando" e nos chips da conversa, começa desligado, não aparece na Polícia nem em aparelhos sem `navigator.vibrate` (iPhone). Vibra em estado novo (`atendeu`, `dados_repassados`, `socorro_confirmado`, `sem_confirmacao`), pergunta nova e toque numa resposta.

## Pictogramas

As respostas mostram pictogramas do ARASAAC, baixados uma vez com `node scripts/baixar-pictogramas.mjs` e salvos em `public/pictogramas/` (o app não chama a API do ARASAAC). Se uma imagem faltar, o card mostra o ícone do lucide.

- Sim, Não e Não sei usam sempre os pictogramas de sim, não e não sei. Opções com conteúdo próprio (fogo, fumaça, eu, outra pessoa, arma, sem arma) usam o pictograma delas.
- Na fileira "já repassado" da tela de chamada, perguntas de sim/não mostram o pictograma do assunto (respirar, sangue, ferido, esconder, ladrão) com um selo da resposta.
- Sem pictograma por falta de um com o sentido certo: "preso" (o ARASAAC só tem presidiário, e aqui é "preso no lugar"); "acordado" foi baixado, mas mostra uma pessoa deitada e não é usado.

Crédito exigido pela licença:

> Pictogramas: Sergio Palao. Origem: ARASAAC (arasaac.org). Licença CC BY-NC-SA. Propriedade: Governo de Aragão (Espanha).

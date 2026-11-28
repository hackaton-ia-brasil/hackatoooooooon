# Agente de voz (Sofia)

## Configurar no painel da ElevenLabs

1. **Agente**: criar no ElevenAgents, idioma português, LLM Gemini. Copiar o ID para `ELEVENLABS_AGENT_ID` no `.env`.
2. **Prompt**: colar a primeira fala e o system prompt de [prompt.md](prompt.md).
3. **Dynamic variables**: o backend envia `caso_id`, `tipo`, `servico` (ex.: "ajuda da polícia"), `num_pessoas`, `endereco`, `complemento`, `referencia`, `lat`, `lon`.
   Para testar no painel, crie valores de exemplo iguais a [../contrato/caso.json](../contrato/caso.json).
4. **Webhook tool `perguntar_pessoa`**:
   - Método `POST`, URL `{PUBLIC_BASE_URL}/tools/perguntar_pessoa` (URL do ngrok do backend).
   - Corpo JSON: `caso_id` (string) e `pergunta` (string). Descrição da tool em [prompt.md](prompt.md).
   - O backend espera a pessoa por até 20 s. Se o painel tiver opção de tempo limite da tool, coloque **mais que 20 s** (ex.: 25 s).
5. **Telefone**: importar o número Twilio pela integração nativa e copiar o ID para `ELEVENLABS_PHONE_NUMBER_ID`.
5b. **Webhook tool `atualizar_estado`**: método `POST`, URL `{PUBLIC_BASE_URL}/tools/atualizar_estado`, corpo JSON com `caso_id` (string) e `estado` (string). Descrição em [prompt.md](prompt.md).
6. **Encerrar chamada**: ativar a ferramenta de sistema de encerrar a ligação, para o agente desligar no fim.

> Só testar ligando para `NUMERO_CENTRAL_TESTE` (celular da equipe). Nunca disparar chamada pelo painel para outro número.

## Testar as tools sem ligar

Com o backend rodando e o app aberto na tela de conversa do caso:

```bash
backend/.venv/bin/python agente/simular_tool.py perguntar <caso_id> "o agressor está armado?"
backend/.venv/bin/python agente/simular_tool.py estado <caso_id> atendeu
# ou contra o ngrok:
backend/.venv/bin/python agente/simular_tool.py perguntar <caso_id> "ela está respirando?" --url https://xxxx.ngrok-free.app
```

Imprime o que o agente receberia e quanto tempo levou.

Para ensaiar a ligação, siga o [roteiro_teste.md](roteiro_teste.md).

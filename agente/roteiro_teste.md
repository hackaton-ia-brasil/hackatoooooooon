# Roteiro de teste — quem atende o celular de teste

Uma pessoa da equipe atende o `NUMERO_CENTRAL_TESTE` e faz o papel do atendente.
Outra segura o celular com o app aberto e responde tocando nos ícones.
Caso de exemplo: [../contrato/caso.json](../contrato/caso.json) (polícia, Praça da Sé).

## Cenário 1 — caminho feliz (é o da demo)

| # | Atendente fala | O que deve acontecer |
|---|---|---|
| 1 | "Central, boa tarde." | Agente se apresenta como assistente de uma pessoa surda. App: **atendeu** |
| 2 | "Pode passar." | Agente passa serviço, endereço, complemento, referência, nº de pessoas. App: **dados_repassados** |
| 3 | "O agressor está armado?" | Agente diz "um momento"; app mostra a pergunta com ícones |
| 4 | (pessoa toca "Não sei") | Agente: "A pessoa disse que não sabe." |
| 5 | "Ela está machucada?" | Nova pergunta no app; resposta volta por voz |
| 6 | "A viatura está a caminho." | Agente agradece, confirma o endereço e encerra. App: **socorro_confirmado** |

## Cenário 2 — pessoa não responde

| # | Atendente fala | O que deve acontecer |
|---|---|---|
| 1–2 | igual ao cenário 1 | |
| 3 | "Quantos agressores são?" | Pergunta aparece no app; **ninguém toca** |
| 4 | (espera ~20 s) | Agente: "A pessoa não conseguiu responder agora." e segue a ligação. O estado no app **não muda** |

## Cenário 3 — texto livre e "não entendi"

| # | Atendente fala | O que deve acontecer |
|---|---|---|
| 3 | "Como ele está vestido?" | Pessoa escreve "camiseta vermelha" no app; agente repassa |
| 4 | "Ele evadiu-se em veículo automotor?" | Pessoa toca "Não entendi"; agente reformula ("Ele fugiu de carro?") e pergunta de novo |
| 5 | (pessoa toca "Não entendi" de novo) | Agente diz ao atendente que a pessoa não entendeu e segue |

## Cenário 4 — atendente não confirma o socorro

| # | Atendente fala | O que deve acontecer |
|---|---|---|
| 1–2 | igual ao cenário 1 | |
| 3 | "Não temos viatura disponível agora." | Agente marca **sem_confirmacao** antes de encerrar |

> Ainda **não** coberto: atendente desligar de repente, ligação cair ou ninguém atender.
> Nesses casos o agente não chega a chamar a tool, então o app não recebe `sem_confirmacao`.
> Para cobrir, o backend precisa saber que a ligação terminou (webhook pós-chamada da ElevenLabs ou status do Twilio). TODO Pierre, se der tempo.

## O que anotar em cada teste

- Tempo entre a pergunta do atendente e a resposta falada.
- Se o agente inventou alguma informação (não pode).
- Se leu campo vazio ou coordenadas sem ninguém pedir (não deve).
- Se os estados apareceram no app na hora certa.

> Nunca discar para 190, 192, 193 ou qualquer número real de emergência, nem no ensaio.

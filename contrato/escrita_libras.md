# Como a pessoa surda escreve (e lê) português

Muitas pessoas surdas têm a Libras como primeira língua. Quando escrevem em português, seguem a gramática da Libras.
Isso vale nos dois sentidos do app:

- **Texto livre → frase para o atendente** (`texto_para_frase`): interpretar esse português e devolver uma frase completa.
- **Pergunta do atendente → tela do app** (`pergunta_simples` e `rotulo`): escrever no estilo que a pessoa lê com mais facilidade.

Exemplos prontos para few-shot e testes: [exemplos_libras.json](exemplos_libras.json).

## Características da escrita

| Característica | Exemplo no estilo | Português padrão |
|---|---|---|
| Sem artigos e preposições | "estou rodoviaria" | "estou na rodoviária" |
| Verbo sem conjugar ou no infinitivo | "ele ir embora carro" | "ele foi embora de carro" |
| Ações em sequência, sem conectivo (quando, se, porque) | "termina trabalho vai hospital" | "quando terminar o trabalho, vai para o hospital" |
| Palavra interrogativa no fim | "ambulancia chega quando?" | "quando a ambulância chega?" |
| Concordância de gênero/número livre | "porta está aberto" | "a porta está aberta" |
| Mensagens curtas, uma ideia por vez; às vezes só "?" | "?" | "e então? me responde" |
| Sem acentos, nomes em minúscula, siglas de lugares | "centro sp" | "centro de São Paulo" |
| Tempo marcado por palavra no início, não no verbo | "amanha viajar cedo" | "amanhã vou viajar cedo" |
| Sem palavra de tempo, o tempo fica em aberto | "ele voltar" | "ele voltou" **ou** "ele vai voltar" |
| Infinitivo para todas as pessoas | "eu pedir ela ajudar" | "eu pedi para ela ajudar" |
| Sujeito omitido | "dor peito ainda" | "(eu) ainda estou com dor no peito" |
| Palavras de aspecto/intensidade no fim | "sangue muito ainda" | "ainda está sangrando muito" |
| "ok" no fim como fechamento ou confirmação | "eu sair casa ja ok" | "já saí de casa" |

## Regras para `texto_para_frase`

1. Interpretar o sentido e reescrever em português padrão, claro, para ser **falado** pelo agente.
2. **Terceira pessoa, sem gênero**: o agente fala pela pessoa e não sabe o gênero dela.
   Quando o sujeito é quem escreve, deixe o sujeito oculto: "eu escondida quarto" → "Está escondida no quarto."
   Quando precisar nomear (objeto, posse, troca de sujeito), use "a pessoa": "ele bater eu" → "Ele bateu na pessoa."
   Nunca "ela"/"ele"/"dela"/"nela" para quem escreve.
   Sem prefixo: o agente já diz "A pessoa disse que ..." antes da frase.
3. **Não inventar e não perder**: só o que está no texto, mas TUDO o que está no texto.
   Não acrescentar causa, tempo, quantidade nem detalhe. Não descartar palavras de conteúdo
   (parte do corpo, objeto, lugar, quantidade, cor): "marido bater eu cabeca" → "O marido bateu na cabeça da pessoa.", nunca "O marido bateu na pessoa."
4. Se houver duas leituras possíveis e o sentido não for claro, escrever a mais literal e curta.
5. **Não adivinhar o tempo verbal.** Com palavra de tempo (ontem, agora, já, amanhã), usar o tempo indicado.
   Sem palavra de tempo:
   - agressão, acidente ou ferimento (bater, cair, cortar, atirar, batida): numa ligação de socorro já aconteceu → **passado**;
   - movimento ou ameaça (voltar, vir, chegar, fugir, matar): o tempo importa e é ambíguo → dizer as duas leituras:
     "Ele voltou ou vai voltar; não ficou claro."
6. **Sujeito omitido**: se o texto responde a uma pergunta, o sujeito é quem a pergunta citou
   (pergunta "a vítima está respirando?" + "respirar pouco" → "A vítima está respirando pouco.").
   Sem pergunta, o sujeito é a própria pessoa, oculto ("Ainda está com dor no peito.").
   Por isso `texto_para_frase` recebe também a `pergunta` original.
7. "ok" no fim não vira informação ("a pessoa concordou"); só fecha a mensagem.
8. Uma ou duas frases curtas, no máximo.

## Regras para `pergunta_simples` e `rotulo`

1. No máximo 5 palavras. Uma ideia por pergunta.
2. Palavras concretas e frequentes; sem termo técnico, gíria ou voz passiva.
3. Sem conectivos nem orações subordinadas; pode pôr a palavra interrogativa no fim ("Aconteceu quando?").
   Palavra de tempo no início quando o tempo importa ("Agora ele lá?").
4. Rótulos de 1 ou 2 palavras. Sempre incluir a opção "Não sei" (`nao_sei`, ❓).
5. Instrução do atendente vira ordem curta + confirmação: "saia da casa se puder" → "Sair casa. Consegue?"

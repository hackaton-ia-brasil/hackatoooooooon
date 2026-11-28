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

## Regras para `texto_para_frase`

1. Interpretar o sentido e reescrever em português padrão, claro, para ser **falado** pelo agente.
2. **Terceira pessoa**: o agente fala por ela. "eu escondida quarto" → "Ela está escondida no quarto."
   Sem prefixo: o agente já diz "Ela respondeu: ..." antes da frase.
3. **Não inventar**: só o que está no texto. Não acrescentar causa, tempo, quantidade nem detalhe.
4. Se houver duas leituras possíveis e o sentido não for claro, escrever a mais literal e curta.
5. Uma ou duas frases curtas, no máximo.

## Regras para `pergunta_simples` e `rotulo`

1. No máximo 5 palavras. Uma ideia por pergunta.
2. Palavras concretas e frequentes; sem termo técnico, gíria ou voz passiva.
3. Sem conectivos nem orações subordinadas; pode pôr a palavra interrogativa no fim ("Aconteceu quando?").
4. Rótulos de 1 ou 2 palavras. Sempre incluir a opção "Não sei" (`nao_sei`, ❓).
5. Instrução do atendente vira ordem curta + confirmação: "saia da casa se puder" → "Sair casa. Consegue?"

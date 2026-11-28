// Padrões de vibração: a pessoa surda sente o que está acontecendo na ligação
// sem precisar estar olhando a tela. Números = ms vibrando, pausa, vibrando...
// Cada evento tem um ritmo diferente, fácil de aprender.
//
// Funciona no Android (Chrome/Firefox/Samsung). No iPhone o Safari não tem
// navigator.vibrate: a chamada vira no-op e o app segue normal.
// O Chrome só deixa vibrar depois que a pessoa tocou na página pelo menos uma
// vez — no nosso fluxo ela já tocou nos ícones antes de ligar, então ok.

export const PADROES = {
  toque: [30], // feedback de toque: resposta enviada
  nova_pergunta: [150, 100, 150, 100, 150], // 3 curtas: "olha a tela, responda"
  ligando: [80], // tic
  atendeu: [400], // 1 longa: tem gente na linha
  dados_repassados: [200, 100, 200], // 2 médias: endereço e dados foram passados
  socorro_confirmado: [600, 150, 600, 150, 600], // 3 longas: socorro a caminho
  sem_confirmacao: [100, 80, 100, 80, 100, 300, 100, 80, 100, 80, 100], // agitado: algo deu errado
}

export const suportaVibracao = typeof navigator !== 'undefined' && 'vibrate' in navigator

export function vibrar(evento) {
  const padrao = PADROES[evento]
  if (!padrao || !suportaVibracao) return false
  try {
    return navigator.vibrate(padrao)
  } catch {
    return false
  }
}

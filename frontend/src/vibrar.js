// Padrões de vibração: a pessoa surda sente o que está acontecendo na ligação
// sem precisar estar olhando a tela. Números = ms vibrando, pausa, vibrando...
//
// REGRAS (combinadas com o Gustavo) — ficam aqui para nenhuma tela conseguir pular:
//   - polícia: NUNCA vibra (a pessoa pode estar escondida de um agressor);
//   - SAMU e bombeiros: vibração começa DESLIGADA, só vibra se a pessoa ligar;
//   - com o ritmo da massagem cardíaca tocando, nada mais vibra
//     (navigator.vibrate substitui o padrão atual e quebraria o ritmo).
//
// Funciona no Android (Chrome/Firefox/Samsung). No iPhone o Safari não tem
// navigator.vibrate: não vibra, e o app segue normal.

export const PADROES = {
  toque: [30], // resposta enviada
  nova_pergunta: [150, 100, 150, 100, 150], // 3 curtas: "olha a tela, responda"
  ligando: [80],
  atendeu: [400], // 1 longa: tem gente na linha
  dados_repassados: [200, 100, 200],
  socorro_confirmado: [600, 150, 600, 150, 600], // 3 longas: socorro a caminho
  sem_confirmacao: [100, 80, 100, 80, 100, 300, 100, 80, 100, 80, 100],
}

export function podeVibrar(caso) {
  return caso === 'samu' || caso === 'bombeiro'
}

export function vibrar(evento, { caso, ligado = false, ritmoAtivo = false } = {}) {
  if (!podeVibrar(caso) || !ligado || ritmoAtivo) return false
  if (typeof navigator === 'undefined' || typeof navigator.vibrate !== 'function') return false
  const padrao = PADROES[evento]
  if (!padrao) return false
  try {
    return navigator.vibrate(padrao)
  } catch {
    return false
  }
}

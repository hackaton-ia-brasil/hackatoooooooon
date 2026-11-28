// Mensagens falsas vindas de ../contrato (mesma fonte que o backend usa).
// TODO (Luciana): trocar pelo WebSocket real: new WebSocket(`ws://localhost:8000/ws/${casoId}`)
import pergunta from '../../contrato/pergunta.json'
import caso from '../../contrato/caso.json'

export const estadoMock = { tipo: 'estado', estado: 'atendeu' }
export const perguntaMock = pergunta
export const casoMock = caso

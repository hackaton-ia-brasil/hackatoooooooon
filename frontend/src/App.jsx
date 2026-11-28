import { useState } from 'react'
import Conversa from './Conversa.jsx'
import { casoMock } from './mock.js'

export default function App() {
  const [tela, setTela] = useState('inicio')
  // TODO (Luciana): tipo vem da escolha da pessoa (policia | samu | bombeiro)
  const [caso] = useState(casoMock.tipo)
  // Vibração começa desligada; na polícia nem aparece (regra em vibrar.js)
  const [vibracaoLigada, setVibracaoLigada] = useState(false)

  if (tela === 'conversa')
    return (
      <Conversa
        onVoltar={() => setTela('inicio')}
        caso={caso}
        vibracaoLigada={vibracaoLigada}
        onVibracao={setVibracaoLigada}
      />
    )

  return (
    <main className="inicio">
      <button className="botao-socorro" onClick={() => setTela('conversa')}>
        🆘<br />Pedir socorro
      </button>
    </main>
  )
}

import { useState } from 'react'
import Conversa from './Conversa.jsx'

export default function App() {
  const [tela, setTela] = useState('inicio')

  if (tela === 'conversa') return <Conversa onVoltar={() => setTela('inicio')} />

  return (
    <main className="inicio">
      <button className="botao-socorro" onClick={() => setTela('conversa')}>
        🆘<br />Pedir socorro
      </button>
    </main>
  )
}

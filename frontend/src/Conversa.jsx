import { useEffect, useState } from 'react'
import { estadoMock, perguntaMock } from './mock.js'
import { vibrar } from './vibrar.js'

const ROTULO_ESTADO = {
  montado: 'Pedido montado',
  ligando: 'Ligando…',
  atendeu: 'Atendente na linha',
  dados_repassados: 'Dados repassados',
  socorro_confirmado: 'Socorro confirmado ✅',
  sem_confirmacao: 'Sem confirmação ⚠️',
}

export default function Conversa({ onVoltar }) {
  const [estado] = useState(estadoMock.estado)
  const [pergunta, setPergunta] = useState(perguntaMock)
  const [texto, setTexto] = useState('')
  const [enviado, setEnviado] = useState(null)

  // Vibra a cada mudança de estado da ligação (atendeu, socorro confirmado…)
  useEffect(() => {
    vibrar(estado)
  }, [estado])

  // Vibra quando chega uma pergunta nova do atendente
  useEffect(() => {
    if (pergunta) vibrar('nova_pergunta')
  }, [pergunta])

  function responder(resposta) {
    vibrar('toque')
    // TODO (Luciana): ws.send(JSON.stringify(resposta))
    console.log('resposta →', resposta)
    setEnviado(resposta)
    setPergunta(null)
  }

  return (
    <main className="conversa">
      <header className="estado">{ROTULO_ESTADO[estado] ?? estado}</header>

      {pergunta ? (
        <section>
          <h1 className="pergunta">{pergunta.pergunta_simples}</h1>
          <div className="opcoes">
            {pergunta.opcoes.map((o) => (
              <button key={o.id} className="opcao" onClick={() => responder({ tipo: 'opcao', id: o.id })}>
                <span className="icone">{o.icone}</span>
                {o.rotulo}
              </button>
            ))}
          </div>
          {pergunta.permite_texto_livre && (
            <form
              className="texto-livre"
              onSubmit={(e) => {
                e.preventDefault()
                if (texto.trim()) responder({ tipo: 'texto', texto })
              }}
            >
              <input value={texto} onChange={(e) => setTexto(e.target.value)} placeholder="Escrever…" />
              <button type="submit">Enviar</button>
            </form>
          )}
          <button className="nao-entendi" onClick={() => responder({ tipo: 'nao_entendi' })}>
            🤷 Não entendi
          </button>
        </section>
      ) : (
        <p className="aguardando">
          Resposta enviada: <code>{JSON.stringify(enviado)}</code>
          <br />
          <button onClick={() => setPergunta(perguntaMock)}>Simular nova pergunta</button>
        </p>
      )}

      <button className="voltar" onClick={onVoltar}>← Voltar</button>
    </main>
  )
}

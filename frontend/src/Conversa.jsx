import { useEffect, useState } from 'react'
import { estadoMock, perguntaMock } from './mock.js'
import { podeVibrar, vibrar } from './vibrar.js'

const ROTULO_ESTADO = {
  montado: 'Pedido montado',
  ligando: 'Ligando…',
  atendeu: 'Atendente na linha',
  dados_repassados: 'Dados repassados',
  socorro_confirmado: 'Socorro confirmado ✅',
  sem_confirmacao: 'Sem confirmação ⚠️',
}

// O que a pessoa vê depois de responder (nunca JSON).
function rotuloResposta(resposta, pergunta) {
  if (resposta.tipo === 'opcao') {
    const o = pergunta?.opcoes.find((x) => x.id === resposta.id)
    return o ? `${o.icone} ${o.rotulo}` : resposta.id
  }
  if (resposta.tipo === 'texto') return `“${resposta.texto}”`
  return '🤷 Não entendi'
}

// caso: 'policia' | 'samu' | 'bombeiro' (decide se pode vibrar — ver vibrar.js)
// vibracaoLigada / onVibracao: escolha da pessoa (começa desligada)
// ritmoAtivo: true enquanto o ritmo da massagem cardíaca estiver vibrando
export default function Conversa({ onVoltar, caso, vibracaoLigada = false, onVibracao, ritmoAtivo = false }) {
  // TODO (Luciana): estado e pergunta vêm do WebSocket (setEstado / setPergunta)
  const [estado] = useState(estadoMock.estado)
  const [pergunta, setPergunta] = useState(perguntaMock)
  const [texto, setTexto] = useState('')
  const [enviado, setEnviado] = useState(null)

  const opcoesVibracao = { caso, ligado: vibracaoLigada, ritmoAtivo }

  useEffect(() => {
    vibrar(estado, opcoesVibracao)
  }, [estado]) // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (pergunta) vibrar('nova_pergunta', opcoesVibracao)
  }, [pergunta]) // eslint-disable-line react-hooks/exhaustive-deps

  function responder(resposta) {
    const mensagem = { ...resposta, pergunta_id: pergunta.id }
    // TODO (Luciana): ws.send(JSON.stringify(mensagem))
    console.log('resposta →', mensagem)
    vibrar('toque', opcoesVibracao)
    setEnviado(rotuloResposta(resposta, pergunta))
    setTexto('')
    setPergunta(null)
  }

  return (
    <main className="conversa">
      <header className="estado">{ROTULO_ESTADO[estado] ?? estado}</header>

      {podeVibrar(caso) && (
        <button className="vibracao" aria-pressed={vibracaoLigada} onClick={() => onVibracao?.(!vibracaoLigada)}>
          {vibracaoLigada ? '📳 Vibração ligada' : '📴 Vibração desligada'}
        </button>
      )}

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
                if (texto.trim()) responder({ tipo: 'texto', texto: texto.trim() })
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
        <div className="aguardando">
          <p className="enviado">✓ Enviado: {enviado}</p>
          <button onClick={() => setPergunta(perguntaMock)}>Simular nova pergunta</button>
        </div>
      )}

      <button className="voltar" onClick={onVoltar}>← Voltar</button>
    </main>
  )
}

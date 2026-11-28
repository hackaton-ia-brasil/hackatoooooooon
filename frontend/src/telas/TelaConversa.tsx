import { AlertTriangle, ArrowUp, Camera, Check, Clock, Ear, Home, MapPin, RefreshCw, Phone, RotateCcw, Truck } from "lucide-react";
import { useState } from "react";
import type { RespostaVitima, Servico } from "../contrato";
import { LibrasPanel } from "../components/LibrasPanel";
import { BotaoVibracao } from "../components/BotaoVibracao";
import { GradeOpcoes } from "../components/GradeOpcoes";
import { Topo } from "../components/Topo";
import { SERVICOS } from "../servicos";
import type { Pergunta, StatusLigacao } from "../tipos";

interface Props {
  servico: Servico;
  status: StatusLigacao;
  pergunta: Pergunta | null;
  enviada: boolean;
  vibracao: boolean;
  aoVibracao: (v: boolean) => void;
  aoResponder: (r: RespostaVitima) => void;
  aoTentarDeNovo: () => void;
  aoInicio: () => void;
}

function Chip({ tipo, icone, texto }: { tipo: "verde" | "ambar" | "vermelho"; icone: React.ReactNode; texto: string }) {
  return (
    <span className={`chip chip-${tipo}`}>
      {icone}
      {texto}
    </span>
  );
}

export function TelaConversa({
  servico,
  status,
  pergunta,
  enviada,
  vibracao,
  aoVibracao,
  aoResponder,
  aoTentarDeNovo,
  aoInicio,
}: Props) {
  const [texto, setTexto] = useState("");
  const [librasSel, setLibrasSel] = useState<{ pid: string; texto: string; n: number } | null>(null);
  const info = SERVICOS[servico];

  if (status.caiu) {
    return (
      <div className="tela">
        <Topo />
        <LibrasPanel texto="A ligação caiu. Toque para tentar de novo." />
        <div className="chips">
          <Chip tipo="vermelho" icone={<AlertTriangle size={20} />} texto="Ligação caiu" />
        </div>
        <button className="btn-grande btn-vermelho" onClick={aoTentarDeNovo}>
          <RotateCcw size={40} />
          Tentar de novo
        </button>
      </div>
    );
  }

  // Socorro confirmado e nada mais para responder: fim da ligação, com saída para o início.
  // Se o atendente ainda perguntar algo, a pergunta aparece por cima desta tela.
  if (status.confirmado && !pergunta && !enviada) {
    return (
      <div className="tela">
        <Topo />
        <LibrasPanel texto="O socorro está a caminho." altura={196} />
        <div className="fim-ligacao">
          <span className="bloco-icone" style={{ width: 112, height: 112, background: "var(--green-tint)" }}>
            <Truck size={72} color="var(--green)" strokeWidth={1.6} />
          </span>
          <h1 className="titulo centro">Socorro a caminho</h1>
          <p className="centro">A central confirmou o envio.</p>
        </div>
        <button className="btn-grande btn-verde" onClick={aoInicio}>
          <Home size={40} />
          Voltar ao início
        </button>
      </div>
    );
  }

  const enviarTexto = () => {
    if (!pergunta || !texto.trim()) return;
    aoResponder({ tipo: "texto", pergunta_id: pergunta.pergunta_id, texto: texto.trim() });
    setTexto("");
  };

  const libras = pergunta && librasSel?.pid === pergunta.pergunta_id ? librasSel : null;

  return (
    <div className="tela tela-conversa">
      <Topo />
      <div className="chips">
        {status.reconectando && <Chip tipo="ambar" icone={<RefreshCw size={20} />} texto="Reconectando…" />}
        {status.atendeu && <Chip tipo="verde" icone={<Phone size={20} />} texto={`${info.numero} na linha`} />}
        {status.repassado && <Chip tipo="verde" icone={<MapPin size={20} />} texto="Endereço repassado" />}
        {status.confirmado ? (
          <Chip tipo="verde" icone={<Truck size={20} />} texto="Socorro a caminho" />
        ) : (
          <Chip tipo="ambar" icone={<Clock size={20} />} texto="Socorro ainda não confirmado" />
        )}
        <BotaoVibracao servico={servico} ligada={vibracao} aoMudar={aoVibracao} />
      </div>

      {enviada ? (
        <div className="enviada">
          <Check size={48} strokeWidth={2.4} />
          Resposta enviada ✓
        </div>
      ) : pergunta ? (
        <>
          <div>
            <p className="rotulo-pequeno">O atendente perguntou:</p>
            <p className="pergunta">{pergunta.pergunta_simples}</p>
          </div>
          <LibrasPanel
            key={libras ? `${libras.texto}-${libras.n}` : pergunta.pergunta_id}
            texto={libras?.texto ?? pergunta.pergunta_simples}
            altura={196}
          />
          <GradeOpcoes
            opcoes={pergunta.opcoes}
            aoEscolher={(o) => aoResponder({ tipo: "opcao", pergunta_id: pergunta.pergunta_id, id: o.id })}
            aoLibras={(o) =>
              setLibrasSel((a) => ({ pid: pergunta.pergunta_id, texto: o.rotulo, n: (a?.n ?? 0) + 1 }))
            }
          />
          {pergunta.permite_texto_livre && (
            <form
              className="linha-texto"
              onSubmit={(e) => {
                e.preventDefault();
                enviarTexto();
              }}
            >
              <input
                className="input"
                value={texto}
                onChange={(e) => setTexto(e.target.value)}
                placeholder="Escrever o que quiser"
              />
              <button className="btn-enviar" type="submit" aria-label="Enviar">
                <ArrowUp size={26} color="#fff" />
              </button>
            </form>
          )}
        </>
      ) : (
        <>
          <LibrasPanel texto="Esperar atendente responder." altura={196} />
          <div className="aguarde">
            <Ear size={48} color="var(--text-2)" />
            Aguarde…
          </div>
        </>
      )}

      <div className="rodape-conversa">
        <button className="btn-secundario tracejado" disabled>
          <Camera size={22} />
          Libras na câmera
          <span className="em-breve">em breve</span>
        </button>
        <button
          className="btn-secundario"
          disabled={!pergunta || enviada}
          onClick={() => pergunta && aoResponder({ tipo: "nao_entendi", pergunta_id: pergunta.pergunta_id })}
        >
          Não entendi
        </button>
      </div>
    </div>
  );
}

import { AlertTriangle, ArrowUp, Camera, Check, Clock, Ear, Hand, MapPin, Phone, RotateCcw, Truck } from "lucide-react";
import { useState } from "react";
import type { RespostaVitima, Servico } from "../contrato";
import { LibrasPanel } from "../components/LibrasPanel";
import { visualOpcao } from "../components/IconeOpcao";
import { Topo } from "../components/Topo";
import { SERVICOS } from "../servicos";
import type { Pergunta, StatusLigacao } from "../tipos";

interface Props {
  servico: Servico;
  status: StatusLigacao;
  pergunta: Pergunta | null;
  enviada: boolean;
  aoResponder: (r: RespostaVitima) => void;
  aoTentarDeNovo: () => void;
}

function Chip({ tipo, icone, texto }: { tipo: "verde" | "ambar" | "vermelho"; icone: React.ReactNode; texto: string }) {
  return (
    <span className={`chip chip-${tipo}`}>
      {icone}
      {texto}
    </span>
  );
}

export function TelaConversa({ servico, status, pergunta, enviada, aoResponder, aoTentarDeNovo }: Props) {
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

  const enviarTexto = () => {
    if (!pergunta || !texto.trim()) return;
    aoResponder({ tipo: "texto", pergunta_id: pergunta.pergunta_id, texto: texto.trim() });
    setTexto("");
  };

  const libras = pergunta && librasSel?.pid === pergunta.pergunta_id ? librasSel : null;

  const colunas = pergunta && (pergunta.opcoes.length === 2 || pergunta.opcoes.length === 4) ? 2 : 3;

  return (
    <div className="tela tela-conversa">
      <Topo />
      <div className="chips">
        {status.atendeu && <Chip tipo="verde" icone={<Phone size={20} />} texto={`${info.numero} na linha`} />}
        {status.repassado && <Chip tipo="verde" icone={<MapPin size={20} />} texto="Endereço repassado" />}
        {status.confirmado ? (
          <Chip tipo="verde" icone={<Truck size={20} />} texto="Socorro a caminho" />
        ) : (
          <Chip tipo="ambar" icone={<Clock size={20} />} texto="Socorro ainda não confirmado" />
        )}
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
          <div className="grade-opcoes" style={{ gridTemplateColumns: `repeat(${colunas}, 1fr)` }}>
            {pergunta.opcoes.map((o) => {
              const v = visualOpcao(o.icone);
              return (
                <div key={o.id} className="coluna-opcao">
                  <button
                    className="card btn-opcao"
                    onClick={() => aoResponder({ tipo: "opcao", pergunta_id: pergunta.pergunta_id, id: o.id })}
                  >
                    <span className="bloco-icone" style={{ width: 76, height: 76, background: v.tint }}>
                      <v.Icone size={56} color={v.cor} strokeWidth={1.6} />
                    </span>
                    <span>{o.rotulo}</span>
                  </button>
                  <button className="btn-libras" onClick={() =>
                      setLibrasSel((a) => ({ pid: pergunta.pergunta_id, texto: o.rotulo, n: (a?.n ?? 0) + 1 }))
                    }>
                    <Hand size={20} />
                    Libras
                  </button>
                </div>
              );
            })}
          </div>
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
          <LibrasPanel texto="Aguarde. O atendente está falando." altura={196} />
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

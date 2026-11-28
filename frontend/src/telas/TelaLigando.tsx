import { Hand, MapPin } from "lucide-react";
import type { Servico } from "../contrato";
import { LibrasPanel } from "../components/LibrasPanel";
import { ServiceIcon } from "../components/ServiceIcon";
import { Topo } from "../components/Topo";
import { SERVICOS } from "../servicos";
import type { Local } from "../tipos";

interface Props {
  servico: Servico;
  local: Local;
  aoCancelar: () => void;
}

export function TelaLigando({ servico, local, aoCancelar }: Props) {
  const info = SERVICOS[servico];
  return (
    <div className="tela">
      <Topo />
      <LibrasPanel texto="Estamos ligando. Segure o celular." />
      <div className="ligando-centro">
        <div className="circulo-externo" style={{ background: info.tint }}>
          <div className="circulo-interno" style={{ background: info.cor }}>
            <ServiceIcon servico={servico} size={92} cor="#fff" />
          </div>
        </div>
        <h1 className="titulo centro">
          Ligando para {info.artigo} {info.nome} {info.numero}
        </h1>
      </div>
      <div className="card card-central">
        <p className="rotulo-pequeno">A central vai saber:</p>
        <div className="mini-blocos">
          <div className="mini">
            <span className="bloco-icone" style={{ width: 72, height: 72, background: info.tint }}>
              <ServiceIcon servico={servico} size={48} cor={info.cor} />
            </span>
            <span>{info.nome}</span>
          </div>
          <div className="mini">
            <span className="bloco-icone" style={{ width: 72, height: 72, background: "var(--red-tint)" }}>
              <MapPin size={44} color="var(--red)" strokeWidth={1.6} />
            </span>
            <span className="mini-endereco">{local.endereco.split(",").slice(0, 2).join(",")}</span>
          </div>
          <div className="mini">
            <span className="bloco-icone" style={{ width: 72, height: 72, background: "var(--blue-tint)" }}>
              <Hand size={44} color="var(--blue)" strokeWidth={1.6} />
            </span>
            <span>Pessoa surda</span>
          </div>
        </div>
      </div>
      <button className="btn-secundario rodape" onClick={aoCancelar}>
        Cancelar ligação
      </button>
    </div>
  );
}

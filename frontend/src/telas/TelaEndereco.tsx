import { Check, MapPin, X } from "lucide-react";
import { CamposEndereco, type ExtrasEndereco } from "../components/CamposEndereco";
import { LibrasPanel } from "../components/LibrasPanel";
import { Mapa } from "../components/Mapa";
import { Topo } from "../components/Topo";
import type { Local } from "../tipos";

interface Props {
  local: Local | null;
  extras: ExtrasEndereco;
  aoExtras: (v: ExtrasEndereco) => void;
  aoSim: () => void;
  aoNao: () => void;
}

export function TelaEndereco({ local, extras, aoExtras, aoSim, aoNao }: Props) {
  return (
    <div className="tela">
      <Topo passo="2 de 2" />
      <LibrasPanel texto="Você está neste lugar agora?" />
      <h1 className="titulo">Você está aqui?</h1>
      {local && local.lat !== null && local.lon !== null ? (
        <Mapa pos={{ lat: local.lat, lon: local.lon }} altura={230}>
          <div className="faixa-endereco">
            <MapPin size={22} color="var(--red)" />
            {local.curto}
          </div>
        </Mapa>
      ) : (
        <div className="mapa mapa-fallback" style={{ height: 230 }}>
          <MapPin size={56} color="var(--red)" fill="var(--red-tint)" />
          <div className="faixa-endereco">Procurando você…</div>
        </div>
      )}
      <CamposEndereco valor={extras} aoMudar={aoExtras} />
      <div className="botoes-sim-nao">
        <button className="btn-sim" onClick={aoSim} disabled={!local}>
          <Check size={60} strokeWidth={2.4} />
          Sim
        </button>
        <button className="btn-nao" onClick={aoNao} disabled={!local}>
          <X size={60} strokeWidth={2.4} color="var(--red)" />
          Não
        </button>
      </div>
    </div>
  );
}

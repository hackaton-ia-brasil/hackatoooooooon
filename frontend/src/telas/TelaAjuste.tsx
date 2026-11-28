import { Check, Loader, MapPinOff, Navigation, Pencil } from "lucide-react";
import { useState } from "react";
import { CamposEndereco, type ExtrasEndereco } from "../components/CamposEndereco";
import { LibrasPanel } from "../components/LibrasPanel";
import { Mapa } from "../components/Mapa";
import { Topo } from "../components/Topo";
import { enderecoDe, type Posicao } from "../geo";
import type { Local } from "../tipos";

const BRASIL: Posicao = { lat: -14.235, lon: -51.925 };

interface Props {
  local: Local | null;
  gps: Posicao | null;
  extras: ExtrasEndereco;
  aoExtras: (v: ExtrasEndereco) => void;
  aoConfirmar: (l: Local) => void;
}

export function TelaAjuste({ local, gps, extras, aoExtras, aoConfirmar }: Props) {
  const inicial = local && local.lat !== null && local.lon !== null ? { lat: local.lat, lon: local.lon } : gps;
  const [pos, setPos] = useState<Posicao>(inicial ?? BRASIL);
  const [movido, setMovido] = useState(false);
  const [escrevendo, setEscrevendo] = useState(!inicial);
  const [texto, setTexto] = useState("");
  const [buscando, setBuscando] = useState(false);
  const temPosicao = Boolean(inicial) || movido;

  const mover = (p: Posicao) => {
    setPos(p);
    setMovido(true);
  };

  const confirmarPino = async () => {
    setBuscando(true);
    aoConfirmar(await enderecoDe(pos, true));
  };

  return (
    <div className="tela">
      <Topo />
      <LibrasPanel
        texto={inicial ? "Arraste o pino até onde você está" : "Não achamos sua localização. Escreva o endereço ou toque no mapa."}
      />
      {inicial ? (
        <h1 className="titulo">Mostre onde você está</h1>
      ) : (
        <h1 className="titulo titulo-icone">
          <MapPinOff size={32} color="var(--red)" />
          Não achamos sua localização
        </h1>
      )}
      {escrevendo && (
        <form
          className="linha-texto"
          onSubmit={(e) => {
            e.preventDefault();
            const t = texto.trim();
            if (!t) return;
            const coords = temPosicao ? pos : { lat: null, lon: null };
            aoConfirmar({ ...coords, endereco: t, curto: t, corrigido: true });
          }}
        >
          <input
            className="input"
            autoFocus
            value={texto}
            onChange={(e) => setTexto(e.target.value)}
            placeholder="Rua, número, bairro, cidade"
          />
          <button className="btn-enviar" type="submit" aria-label="Confirmar">
            <Check size={26} color="#fff" />
          </button>
        </form>
      )}
      <Mapa pos={pos} altura={inicial ? 340 : 260} zoom={inicial ? 17 : 4} arrastavel aoMover={mover}>
        {gps && (
          <button className="btn-gps" onClick={() => setPos({ ...gps })} aria-label="Voltar para minha posição">
            <Navigation size={26} color="var(--blue)" />
          </button>
        )}
      </Mapa>
      {temPosicao && (
        <button className="btn-grande btn-verde" onClick={confirmarPino} disabled={buscando}>
          {buscando ? <Loader size={40} /> : <Check size={40} strokeWidth={2.4} />}
          Estou aqui
        </button>
      )}
      {!escrevendo && (
        <button className="btn-secundario" onClick={() => setEscrevendo(true)}>
          <Pencil size={24} />
          Escrever o endereço
        </button>
      )}
      <CamposEndereco valor={extras} aoMudar={aoExtras} />
    </div>
  );
}

import { Check, Loader, Navigation, Pencil } from "lucide-react";
import { useState } from "react";
import { LibrasPanel } from "../components/LibrasPanel";
import { Mapa } from "../components/Mapa";
import { Topo } from "../components/Topo";
import { enderecoDe, type Posicao } from "../geo";
import type { Local } from "../tipos";

interface Props {
  local: Local;
  gps: Posicao;
  aoConfirmar: (l: Local) => void;
}

export function TelaAjuste({ local, gps, aoConfirmar }: Props) {
  const [pos, setPos] = useState<Posicao>({ lat: local.lat, lon: local.lon });
  const [escrevendo, setEscrevendo] = useState(false);
  const [texto, setTexto] = useState("");
  const [buscando, setBuscando] = useState(false);

  const confirmarPino = async () => {
    setBuscando(true);
    aoConfirmar(await enderecoDe(pos, true));
  };

  return (
    <div className="tela">
      <Topo />
      <LibrasPanel texto="Arraste o pino até onde você está" />
      <h1 className="titulo">Mostre onde você está</h1>
      <Mapa pos={pos} altura={340} arrastavel aoMover={setPos}>
        <button className="btn-gps" onClick={() => setPos({ ...gps })} aria-label="Voltar para minha posição">
          <Navigation size={26} color="var(--blue)" />
        </button>
      </Mapa>
      <button className="btn-grande btn-verde" onClick={confirmarPino} disabled={buscando}>
        {buscando ? <Loader size={40} /> : <Check size={40} strokeWidth={2.4} />}
        Estou aqui
      </button>
      {escrevendo ? (
        <form
          className="linha-texto"
          onSubmit={(e) => {
            e.preventDefault();
            const t = texto.trim();
            if (!t) return;
            aoConfirmar({ ...pos, endereco: t, curto: t, corrigido: true });
          }}
        >
          <input
            className="input"
            autoFocus
            value={texto}
            onChange={(e) => setTexto(e.target.value)}
            placeholder="Rua, número, bairro"
          />
          <button className="btn-enviar" type="submit" aria-label="Confirmar">
            <Check size={26} color="#fff" />
          </button>
        </form>
      ) : (
        <button className="btn-secundario" onClick={() => setEscrevendo(true)}>
          <Pencil size={24} />
          Escrever o endereço
        </button>
      )}
    </div>
  );
}

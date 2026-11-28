import { Check, MapPin, Pencil } from "lucide-react";
import { useState } from "react";
import { LibrasPanel } from "../components/LibrasPanel";
import { Topo } from "../components/Topo";
import type { Local } from "../tipos";

interface Props {
  local: Local | null;
  aoConfirmar: (l: Local) => void;
}

export function TelaAjuste({ local, aoConfirmar }: Props) {
  const [escrevendo, setEscrevendo] = useState(false);
  const [texto, setTexto] = useState("");

  return (
    <div className="tela">
      <Topo />
      <LibrasPanel texto="Arraste o pino até onde você está" />
      <h1 className="titulo">Mostre onde você está</h1>
      <div className="mapa mapa-fallback" style={{ height: 340 }}>
        <MapPin size={56} color="var(--red)" fill="var(--red-tint)" />
      </div>
      <button
        className="btn-grande btn-verde"
        onClick={() => local && aoConfirmar({ ...local, corrigido: true })}
      >
        <Check size={40} strokeWidth={2.4} />
        Estou aqui
      </button>
      {escrevendo ? (
        <form
          className="linha-texto"
          onSubmit={(e) => {
            e.preventDefault();
            if (!texto.trim()) return;
            aoConfirmar({ lat: local?.lat ?? 0, lon: local?.lon ?? 0, endereco: texto.trim(), corrigido: true });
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

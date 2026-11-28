import { Flag, Home, Plus } from "lucide-react";
import { useState } from "react";

export interface ExtrasEndereco {
  complemento: string;
  referencia: string;
}

interface Props {
  valor: ExtrasEndereco;
  aoMudar: (v: ExtrasEndereco) => void;
}

export function CamposEndereco({ valor, aoMudar }: Props) {
  const [aberto, setAberto] = useState(Boolean(valor.complemento || valor.referencia));

  if (!aberto) {
    return (
      <button className="btn-secundario" onClick={() => setAberto(true)}>
        <Plus size={24} />
        Adicionar número ou referência
      </button>
    );
  }

  return (
    <div className="campos-endereco">
      <label className="campo-icone">
        <Home size={24} color="var(--text-2)" />
        <input
          className="input"
          autoFocus
          value={valor.complemento}
          onChange={(e) => aoMudar({ ...valor, complemento: e.target.value })}
          placeholder="Número, casa, apto, bloco"
          aria-label="Número ou complemento"
        />
      </label>
      <label className="campo-icone">
        <Flag size={24} color="var(--text-2)" />
        <input
          className="input"
          value={valor.referencia}
          onChange={(e) => aoMudar({ ...valor, referencia: e.target.value })}
          placeholder="Perto de quê? Ex.: ao lado da padaria"
          aria-label="Ponto de referência"
        />
      </label>
    </div>
  );
}

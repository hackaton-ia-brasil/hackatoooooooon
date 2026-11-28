import { Hand } from "lucide-react";
import type { Opcao } from "../contrato";
import { ehEmoji, iconeConhecido, visualOpcao } from "./IconeOpcao";

interface Props {
  opcoes: Opcao[];
  aoEscolher: (o: Opcao) => void;
  aoLibras: (o: Opcao) => void;
}

export function GradeOpcoes({ opcoes, aoEscolher, aoLibras }: Props) {
  const colunas = opcoes.length === 2 || opcoes.length === 4 ? 2 : 3;
  return (
    <div className="grade-opcoes" style={{ gridTemplateColumns: `repeat(${colunas}, 1fr)` }}>
      {opcoes.map((o) => {
        const v = visualOpcao(o.icone);
        return (
          <div key={o.id} className="coluna-opcao">
            <button className="card btn-opcao" onClick={() => aoEscolher(o)}>
              <span className="bloco-icone" style={{ width: 76, height: 76, background: v.tint }}>
                {!iconeConhecido(o.icone) && ehEmoji(o.icone) ? (
                  <span className="emoji-opcao">{o.icone}</span>
                ) : (
                  <v.Icone size={56} color={v.cor} strokeWidth={1.6} />
                )}
              </span>
              <span>{o.rotulo}</span>
            </button>
            <button className="btn-libras" onClick={() => aoLibras(o)}>
              <Hand size={20} />
              Libras
            </button>
          </div>
        );
      })}
    </div>
  );
}

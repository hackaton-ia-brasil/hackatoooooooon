import { Check, Hand } from "lucide-react";
import type { Opcao } from "../contrato";
import { Figura } from "./Figura";
import { ehEmoji, iconeConhecido, pictogramaDaOpcao, visualOpcao } from "./IconeOpcao";

interface Props {
  opcoes: Opcao[];
  escolhida?: string | null;
  aoEscolher: (o: Opcao) => void;
  aoLibras: (o: Opcao) => void;
}

export function GradeOpcoes({ opcoes, escolhida = null, aoEscolher, aoLibras }: Props) {
  const colunas = opcoes.length === 2 || opcoes.length === 4 ? 2 : 3;
  const baixa = opcoes.length > 3;
  return (
    <div
      className={`grade-opcoes${opcoes.length > 3 ? " grade-baixa" : ""}`}
      style={{ gridTemplateColumns: `repeat(${colunas}, 1fr)` }}
    >
      {opcoes.map((o) => {
        const v = visualOpcao(o.icone);
        const marcada = escolhida === o.id;
        return (
          <div key={o.id} className="opcao">
            <button
              className={`card-opcao${marcada ? " marcada" : ""}`}
              style={marcada ? { borderColor: v.cor } : undefined}
              onClick={() => aoEscolher(o)}
              disabled={escolhida !== null}
            >
              <span className="circulo-opcao" style={{ background: v.tint }}>
                {!iconeConhecido(o.icone) && !iconeConhecido(o.id) && ehEmoji(o.icone) ? (
                  <span className="emoji-opcao">{o.icone}</span>
                ) : (
                  <Figura
                    src={pictogramaDaOpcao(o)}
                    alt={o.rotulo}
                    tamanho={baixa ? 54 : 76}
                    Icone={v.Icone}
                    cor={v.cor}
                    tamanhoIcone={baixa ? 46 : 64}
                  />
                )}
                {marcada && (
                  <span className="check-opcao" style={{ background: v.cor }}>
                    <Check size={18} color="#fff" strokeWidth={3} />
                  </span>
                )}
              </span>
              <span className="rotulo-opcao">{o.rotulo}</span>
            </button>
            <button className="selo-libras" aria-label="Ver em Libras" onClick={() => aoLibras(o)}>
              <Hand size={20} color="#fff" />
            </button>
          </div>
        );
      })}
    </div>
  );
}

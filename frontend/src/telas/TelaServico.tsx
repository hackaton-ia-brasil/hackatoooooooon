import { Zap } from "lucide-react";
import type { Servico } from "../contrato";
import { LibrasPanel } from "../components/LibrasPanel";
import { ServiceIcon } from "../components/ServiceIcon";
import { Topo } from "../components/Topo";
import { ORDEM_SERVICOS, SERVICOS } from "../servicos";

interface Props {
  aoEscolher: (s: Servico) => void;
  aoConfigurar: () => void;
}

export function TelaServico({ aoEscolher, aoConfigurar }: Props) {
  return (
    <div className="tela">
      <Topo passo="1 de 2" />
      <LibrasPanel texto="Quem você precisa?" />
      <h1 className="titulo">Quem você precisa?</h1>
      <div className="lista-servicos">
        {ORDEM_SERVICOS.map((s) => {
          const info = SERVICOS[s];
          return (
            <button key={s} className="card card-servico" onClick={() => aoEscolher(s)}>
              <span className="bloco-icone" style={{ width: 128, height: 128, background: info.tint }}>
                <ServiceIcon servico={s} size={104} cor={info.cor} />
              </span>
              <span className="servico-textos">
                <span className="servico-nome">{info.nome}</span>
                <span className="servico-numero" style={{ color: info.cor }}>{info.numero}</span>
              </span>
            </button>
          );
        })}
      </div>
      <button className="link-config" onClick={aoConfigurar}>
        <Zap size={18} />
        Configurar atalho rápido
      </button>
      <p className="credito">
        Pictogramas: Sergio Palao. Origem: ARASAAC (arasaac.org). Licença CC BY-NC-SA. Propriedade: Governo de Aragão
        (Espanha).
      </p>
    </div>
  );
}

import { Check, Hand, MapPin, RefreshCw, SkipForward } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import type { Opcao, PreResposta, Servico } from "../contrato";
import { BotaoVibracao } from "../components/BotaoVibracao";
import { GradeOpcoes } from "../components/GradeOpcoes";
import { visualOpcao } from "../components/IconeOpcao";
import { LibrasPanel } from "../components/LibrasPanel";
import { ServiceIcon } from "../components/ServiceIcon";
import { PRE_TRIAGEM, PULAR_SE, semRetornoEntre } from "../preTriagem";
import { SERVICOS } from "../servicos";
import type { Local } from "../tipos";

interface Props {
  servico: Servico;
  local: Local;
  complemento: string;
  respondidas: PreResposta[];
  reconectando: boolean;
  vibracao: boolean;
  aoVibracao: (v: boolean) => void;
  aoPreResposta: (r: PreResposta) => void;
  aoCancelar: () => void;
}

export function TelaLigando({
  servico,
  local,
  complemento,
  respondidas,
  reconectando,
  vibracao,
  aoVibracao,
  aoPreResposta,
  aoCancelar,
}: Props) {
  const info = SERVICOS[servico];
  const perguntas = PRE_TRIAGEM[servico];
  const proximaDesde = (i: number, puladas: string[]) => {
    let n = i;
    while (
      n < perguntas.length &&
      (puladas.includes(perguntas[n].id) || respondidas.some((r) => r.pergunta_id === perguntas[n].id))
    )
      n++;
    return n;
  };

  const [puladas, setPuladas] = useState<string[]>([]);
  const [indice, setIndice] = useState(() => proximaDesde(0, []));
  const [retorno, setRetorno] = useState(false);
  const [libras, setLibras] = useState<{ texto: string; n: number } | null>(null);
  const timer = useRef<number | undefined>(undefined);

  useEffect(() => () => clearTimeout(timer.current), []);

  const avancar = (lista = puladas) => {
    setLibras(null);
    setRetorno(false);
    setIndice((i) => proximaDesde(i + 1, lista));
  };

  const escolher = (o: Opcao) => {
    if (retorno) return;
    const p = perguntas[indice];
    aoPreResposta({
      tipo: "pre_resposta",
      pergunta_id: p.id,
      pergunta: p.texto,
      assunto: p.assunto,
      id: o.id,
      rotulo: o.rotulo,
    });
    const novas = [...puladas, ...(PULAR_SE[p.id]?.[o.id] ?? [])];
    setPuladas(novas);
    if (semRetornoEntre(p.id, o.id)) {
      avancar(novas);
      return;
    }
    setRetorno(true);
    timer.current = window.setTimeout(() => avancar(novas), 600);
  };

  const cancelar = (
    <div className="rodape rodape-ligando">
      <BotaoVibracao servico={servico} ligada={vibracao} aoMudar={aoVibracao} />
      <button className="btn-secundario" onClick={aoCancelar}>
        Cancelar ligação
      </button>
    </div>
  );

  if (indice < perguntas.length) {
    const p = perguntas[indice];
    return (
      <div className="tela tela-pre">
        <div className="faixa-chamando" style={{ background: info.tint }}>
          {reconectando ? (
            <RefreshCw size={22} color={info.cor} />
          ) : (
            <span className="ponto-pulsando" style={{ background: info.cor }} />
          )}
          <ServiceIcon servico={servico} size={32} cor={info.cor} />
          <span>{reconectando ? "Reconectando…" : `Chamando ${info.artigo} ${info.nome} ${info.numero}…`}</span>
        </div>
        <LibrasPanel key={libras ? `${libras.texto}-${libras.n}` : p.id} texto={libras?.texto ?? p.texto} />
        {retorno ? (
          <div className="retorno-pre">
            <Check size={72} strokeWidth={2.6} />
          </div>
        ) : (
          <>
            <div>
              <p className="rotulo-pequeno">
                {indice + 1} de {perguntas.length}
              </p>
              <h1 className="titulo">{p.texto}</h1>
            </div>
            <GradeOpcoes
              opcoes={p.opcoes}
              aoEscolher={escolher}
              aoLibras={(o) => setLibras((a) => ({ texto: o.rotulo, n: (a?.n ?? 0) + 1 }))}
            />
            <button className="btn-secundario" onClick={() => avancar()}>
              <SkipForward size={22} />
              Pular
            </button>
          </>
        )}
        {cancelar}
      </div>
    );
  }

  return (
    <div className={`tela${respondidas.length ? " ligando-compacto" : ""}`}>
      <LibrasPanel texto="Estamos ligando. Segure o celular." />
      <div className="ligando-centro">
        <div className="circulo-externo" style={{ background: info.tint }}>
          <div className="circulo-interno" style={{ background: info.cor }}>
            <ServiceIcon servico={servico} size={92} cor="#fff" />
          </div>
        </div>
        <h1 className="titulo centro">
          {reconectando ? "Reconectando…" : `Ligando para ${info.artigo} ${info.nome} ${info.numero}`}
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
            <span className="mini-endereco">
              {complemento.trim() ? `${local.curto}, ${complemento.trim()}` : local.curto}
            </span>
          </div>
          <div className="mini">
            <span className="bloco-icone" style={{ width: 72, height: 72, background: "var(--blue-tint)" }}>
              <Hand size={44} color="var(--blue)" strokeWidth={1.6} />
            </span>
            <span>Pessoa surda</span>
          </div>
          {perguntas.map((p) => {
            const r = respondidas.find((x) => x.pergunta_id === p.id);
            const o = r && p.opcoes.find((x) => x.id === r.id);
            if (!r || !o) return null;
            const v = visualOpcao(o.icone);
            return (
              <div key={p.id} className="mini">
                <span className="bloco-icone" style={{ width: 72, height: 72, background: v.tint }}>
                  <v.Icone size={44} color={v.cor} strokeWidth={1.6} />
                </span>
                <span>
                  {p.assunto}: {o.rotulo}
                </span>
              </div>
            );
          })}
        </div>
      </div>
      {cancelar}
    </div>
  );
}

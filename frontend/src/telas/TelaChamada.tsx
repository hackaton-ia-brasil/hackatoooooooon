import { ArrowUp, Check, Ear, Hand, MapPin, RotateCcw } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import type { Opcao, PreResposta, RespostaVitima, Servico } from "../contrato";
import { BotaoVibracao } from "../components/BotaoVibracao";
import { GradeOpcoes } from "../components/GradeOpcoes";
import { visualOpcao } from "../components/IconeOpcao";
import { LibrasPanel } from "../components/LibrasPanel";
import { ServiceIcon } from "../components/ServiceIcon";
import { PRE_TRIAGEM, PULAR_SE, semRetornoEntre } from "../preTriagem";
import { SERVICOS } from "../servicos";
import type { Pergunta, StatusLigacao } from "../tipos";

interface Props {
  servico: Servico;
  status: StatusLigacao;
  inicio: number | null;
  pergunta: Pergunta | null;
  respondidas: PreResposta[];
  vibracao: boolean;
  aoVibracao: (v: boolean) => void;
  aoPreResposta: (r: PreResposta) => void;
  aoResponder: (r: RespostaVitima) => void;
  aoCancelar: () => void;
  aoTentarDeNovo: () => void;
}

function formatar(ms: number) {
  const s = Math.max(0, Math.floor(ms / 1000));
  return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
}

function Cronometro({ inicio }: { inicio: number }) {
  const [agora, setAgora] = useState(() => Date.now());
  useEffect(() => {
    const t = setInterval(() => setAgora(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);
  return <span className="cronometro">{formatar(agora - inicio)}</span>;
}

export function TelaChamada({
  servico,
  status,
  inicio,
  pergunta,
  respondidas,
  vibracao,
  aoVibracao,
  aoPreResposta,
  aoResponder,
  aoCancelar,
  aoTentarDeNovo,
}: Props) {
  const info = SERVICOS[servico];
  const naLinha = status.atendeu || inicio !== null;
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
  const [retornoPre, setRetornoPre] = useState<string | null>(null);
  const [libras, setLibras] = useState<{ chave: string; texto: string; n: number } | null>(null);
  const [texto, setTexto] = useState("");
  const [feedback, setFeedback] = useState<{ pergunta: Pergunta; id: string } | null>(null);
  const timerPre = useRef<number | undefined>(undefined);
  const timerFeedback = useRef<number | undefined>(undefined);

  useEffect(
    () => () => {
      clearTimeout(timerPre.current);
      clearTimeout(timerFeedback.current);
    },
    [],
  );

  const mostrada = pergunta ?? feedback?.pergunta ?? null;
  const escolhidaConversa = !pergunta && feedback ? feedback.id : null;

  const responderOpcao = (p: Pergunta, o: Opcao) => {
    aoResponder({ tipo: "opcao", pergunta_id: p.pergunta_id, id: o.id });
    setFeedback({ pergunta: p, id: o.id });
    clearTimeout(timerFeedback.current);
    timerFeedback.current = window.setTimeout(() => setFeedback(null), 600);
  };

  const avancarPre = (lista = puladas) => {
    setRetornoPre(null);
    setIndice((i) => proximaDesde(i + 1, lista));
  };

  const escolherPre = (o: Opcao) => {
    if (retornoPre) return;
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
      avancarPre(novas);
      return;
    }
    setRetornoPre(o.id);
    timerPre.current = window.setTimeout(() => avancarPre(novas), 600);
  };

  const preAtual = !naLinha && !mostrada && indice < perguntas.length ? perguntas[indice] : null;
  const chaveAtual = mostrada?.pergunta_id ?? preAtual?.id ?? "espera";
  const librasAtivo = libras?.chave === chaveAtual ? libras : null;
  const sinalizar = (o: Opcao) =>
    setLibras((a) => ({ chave: chaveAtual, texto: o.rotulo, n: (a?.n ?? 0) + 1 }));

  const linhaStatus = status.caiu ? (
    <span className="status-encerrada">Ligação encerrada</span>
  ) : status.reconectando ? (
    <span>Reconectando…</span>
  ) : naLinha && inicio !== null ? (
    <Cronometro inicio={inicio} />
  ) : (
    <span className="chamando">
      Chamando<span className="pontos" aria-hidden="true"><i>.</i><i>.</i><i>.</i></span>
    </span>
  );

  const terminouPre = !naLinha && !mostrada && indice >= perguntas.length;

  const cabecalho = (
    <header className="cabecalho-chamada">
      <div className="topo-chamada">
        <BotaoVibracao servico={servico} ligada={vibracao} aoMudar={aoVibracao} compacto />
      </div>
      <div
        className={`avatar-servico${terminouPre ? " grande" : ""}`}
        style={{ background: info.cor }}
        role="img"
        aria-label={`${info.nome} ${info.numero}`}
      >
        <ServiceIcon servico={servico} size={terminouPre ? 86 : 64} cor="#fff" />
      </div>
      <div className="linha-status">{linhaStatus}</div>
      {status.confirmado && !status.caiu && (
        <div className="socorro-caminho">
          <Check size={18} strokeWidth={3} />
          Socorro a caminho
        </div>
      )}
    </header>
  );

  const cancelar = (
    <button className="btn-secundario rodape" onClick={aoCancelar}>
      Cancelar ligação
    </button>
  );

  if (status.caiu) {
    return (
      <div className="tela tela-chamada">
        {cabecalho}
        <LibrasPanel texto="A ligação caiu. Toque para tentar de novo." altura={200} />
        <button className="btn-grande btn-vermelho" onClick={aoTentarDeNovo}>
          <RotateCcw size={40} />
          Tentar de novo
        </button>
        {cancelar}
      </div>
    );
  }

  if (mostrada) {
    const pergunta = mostrada;
    return (
      <div className="tela tela-chamada">
        {cabecalho}
        <h1 className="pergunta-chamada">{pergunta.pergunta_simples}</h1>
        <LibrasPanel
          key={librasAtivo ? `${librasAtivo.texto}-${librasAtivo.n}` : pergunta.pergunta_id}
          texto={librasAtivo?.texto ?? pergunta.pergunta_simples}
          altura={200}
        />
        <GradeOpcoes
          opcoes={pergunta.opcoes}
          escolhida={escolhidaConversa}
          aoEscolher={(o) => responderOpcao(pergunta, o)}
          aoLibras={sinalizar}
        />
        {pergunta.permite_texto_livre && (
          <form
            className="linha-texto"
            onSubmit={(e) => {
              e.preventDefault();
              const t = texto.trim();
              if (!t) return;
              aoResponder({ tipo: "texto", pergunta_id: pergunta.pergunta_id, texto: t });
              setTexto("");
            }}
          >
            <input
              className="input"
              value={texto}
              onChange={(e) => setTexto(e.target.value)}
              placeholder="Escrever o que quiser"
            />
            <button className="btn-enviar" type="submit" aria-label="Enviar">
              <ArrowUp size={26} color="#fff" />
            </button>
          </form>
        )}
        <button
          className="btn-secundario"
          onClick={() => aoResponder({ tipo: "nao_entendi", pergunta_id: pergunta.pergunta_id })}
        >
          Não entendi
        </button>
        {cancelar}
      </div>
    );
  }

  if (preAtual) {
    return (
      <div className="tela tela-chamada">
        {cabecalho}
        <div>
          <h1 className="pergunta-chamada">{preAtual.texto}</h1>
          <p className="contador-pre">
            {indice + 1} de {perguntas.length}
          </p>
        </div>
        <LibrasPanel
          key={librasAtivo ? `${librasAtivo.texto}-${librasAtivo.n}` : preAtual.id}
          texto={librasAtivo?.texto ?? preAtual.texto}
          altura={200}
        />
        <GradeOpcoes opcoes={preAtual.opcoes} escolhida={retornoPre} aoEscolher={escolherPre} aoLibras={sinalizar} />
        <button className="btn-secundario" onClick={() => avancarPre()}>
          Pular
        </button>
        {cancelar}
      </div>
    );
  }

  if (terminouPre) {
    return (
      <div className="tela tela-chamada">
        {cabecalho}
        <LibrasPanel texto="Estamos ligando. Segure o celular." altura={200} />
        <div className="repassado" aria-label="A central vai saber">
          <span className="mini-icone" style={{ background: info.tint }} title={info.nome}>
            <ServiceIcon servico={servico} size={34} cor={info.cor} />
          </span>
          <span className="mini-icone" style={{ background: "var(--red-tint)" }} title="Endereço">
            <MapPin size={30} color="var(--red)" strokeWidth={1.8} />
          </span>
          <span className="mini-icone" style={{ background: "var(--blue-tint)" }} title="Pessoa surda">
            <Hand size={30} color="var(--blue)" strokeWidth={1.8} />
          </span>
          {perguntas.map((p) => {
            const r = respondidas.find((x) => x.pergunta_id === p.id);
            const o = r && p.opcoes.find((x) => x.id === r.id);
            if (!o) return null;
            const v = visualOpcao(o.icone);
            return (
              <span key={p.id} className="mini-icone" style={{ background: v.tint }} title={`${p.assunto}: ${o.rotulo}`}>
                <v.Icone size={30} color={v.cor} strokeWidth={1.8} />
              </span>
            );
          })}
        </div>
        {cancelar}
      </div>
    );
  }

  return (
    <div className="tela tela-chamada">
      {cabecalho}
      <LibrasPanel texto="Aguarde, o atendente está falando" altura={200} />
      <div className="aguarde-chamada">
        <Ear size={40} className="pulsa" />
        Aguarde, o atendente está falando
      </div>
      {cancelar}
    </div>
  );
}

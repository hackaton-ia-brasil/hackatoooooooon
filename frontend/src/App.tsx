import { useCallback, useEffect, useRef, useState } from "react";
import { conectar, criarCaso, type Conexao } from "./api";
import type { EventoBackend, MensagemApp, PreResposta, RespostaVitima, Servico } from "./contrato";
import { enderecoDe, localDemo, obterPosicao, type Posicao } from "./geo";
import { TelaAjuste } from "./telas/TelaAjuste";
import { TelaConfigurar } from "./telas/TelaConfigurar";
import { TelaConversa } from "./telas/TelaConversa";
import { TelaEndereco } from "./telas/TelaEndereco";
import { TelaLigando } from "./telas/TelaLigando";
import { TelaServico } from "./telas/TelaServico";
import { BotaoVibracao } from "./components/BotaoVibracao";
import { vibrar, type EventoVibracao } from "./vibracao";
import type { Local, Pergunta, StatusLigacao, Tela } from "./tipos";

const STATUS_INICIAL: StatusLigacao = {
  atual: "ligando",
  atendeu: false,
  repassado: false,
  confirmado: false,
  caiu: false,
};

function servicoDaUrl(): Servico | null {
  const s = new URLSearchParams(location.search).get("servico");
  return s === "policia" || s === "bombeiros" || s === "samu" ? s : null;
}

const SERVICO_INICIAL = servicoDaUrl();
const CONFIGURAR = new URLSearchParams(location.search).has("configurar");

export default function App() {
  const [tela, setTela] = useState<Tela>(CONFIGURAR ? "configurar" : SERVICO_INICIAL ? "endereco" : "servico");
  const [servico, setServico] = useState<Servico>(SERVICO_INICIAL ?? "samu");
  const [local, setLocal] = useState<Local | null>(null);
  const [status, setStatus] = useState<StatusLigacao>(STATUS_INICIAL);
  const [pergunta, setPergunta] = useState<Pergunta | null>(null);
  const [enviada, setEnviada] = useState(false);
  const conexao = useRef<Conexao | null>(null);
  const tentativa = useRef(0);
  const timerEnviada = useRef<number | undefined>(undefined);
  const [preRespostas, setPreRespostas] = useState<PreResposta[]>([]);
  const preRef = useRef<PreResposta[]>([]);
  const pendentes = useRef<MensagemApp[]>([]);
  // Vibração começa desligada e nunca vibra na polícia (regras em vibracao.ts).
  const [vibracaoLigada, setVibracaoLigada] = useState(false);
  const opcoesVibracao = useRef({ servico, ligada: vibracaoLigada });
  useEffect(() => {
    opcoesVibracao.current = { servico, ligada: vibracaoLigada };
  }, [servico, vibracaoLigada]);
  const sentir = (evento: EventoVibracao) => vibrar(evento, opcoesVibracao.current);

  const enviar = (m: MensagemApp) => {
    if (conexao.current) conexao.current.enviar(m);
    else pendentes.current.push(m);
  };

  const registrarPre = (m: PreResposta) => {
    preRef.current = [...preRef.current.filter((x) => x.pergunta_id !== m.pergunta_id), m];
    setPreRespostas(preRef.current);
    enviar(m);
  };

  const limparPre = () => {
    preRef.current = [];
    setPreRespostas([]);
  };

  const [gps, setGps] = useState<Posicao | null>(null);

  useEffect(() => {
    let ativo = true;
    obterPosicao(5000)
      .then((p) => (p ? enderecoDe(p, false) : localDemo()))
      .then((l) => {
        if (!ativo) return;
        setGps({ lat: l.lat, lon: l.lon });
        setLocal((atual) => atual ?? l);
      });
    return () => {
      ativo = false;
    };
  }, []);

  const aoEvento = useCallback((e: EventoBackend) => {
    if (e.tipo === "pergunta") {
      sentir("nova_pergunta");
      setPergunta(e);
      return;
    }
    sentir(e.estado);
    setStatus((s) => {
      const n = { ...s, atual: e.estado };
      if (e.estado === "central_atendeu") n.atendeu = true;
      if (e.estado === "dados_repassados") n.atendeu = n.repassado = true;
      if (e.estado === "socorro_confirmado") n.atendeu = n.confirmado = true;
      if (e.estado === "sem_confirmacao" || e.estado === "ligacao_caiu") n.caiu = true;
      return n;
    });
    if (e.estado !== "ligando") setTela("conversa");
  }, []);

  const encerrar = () => {
    tentativa.current += 1;
    clearTimeout(timerEnviada.current);
    conexao.current?.fechar();
    conexao.current = null;
  };

  const ligar = async (l: Local) => {
    encerrar();
    pendentes.current = [...preRef.current];
    const minha = tentativa.current;
    setLocal(l);
    setStatus(STATUS_INICIAL);
    setPergunta(null);
    setEnviada(false);
    setTela("ligando");
    const caiu = () => setStatus((s) => ({ ...s, caiu: true }));
    try {
      const { caso_id } = await criarCaso({
        servico,
        endereco: l.endereco,
        lat: l.lat,
        lon: l.lon,
        endereco_corrigido: l.corrigido,
      });
      if (minha !== tentativa.current) return;
      conexao.current = conectar(caso_id, servico, aoEvento, () => {
        caiu();
        setTela("conversa");
      });
      pendentes.current.splice(0).forEach((m) => conexao.current?.enviar(m));
    } catch (err) {
      console.error(err);
      if (minha !== tentativa.current) return;
      caiu();
      setTela("conversa");
    }
  };

  const responder = (r: RespostaVitima) => {
    sentir("toque");
    enviar(r);
    setPergunta(null);
    setEnviada(true);
    clearTimeout(timerEnviada.current);
    timerEnviada.current = window.setTimeout(() => setEnviada(false), 2000);
  };

  const cancelar = () => {
    encerrar();
    setTela("servico");
  };

  useEffect(
    () => () => {
      clearTimeout(timerEnviada.current);
      conexao.current?.fechar();
    },
    [],
  );

  return (
    <main className="app">
      {tela === "configurar" && <TelaConfigurar aoVoltar={() => setTela("servico")} />}
      {tela === "servico" && (
        <TelaServico
          aoEscolher={(s) => {
            setServico(s);
            limparPre();
            setTela("endereco");
          }}
          aoConfigurar={() => setTela("configurar")}
        />
      )}
      {tela === "endereco" && (
        <TelaEndereco local={local} aoSim={() => local && ligar(local)} aoNao={() => setTela("ajuste")} />
      )}
      {tela === "ajuste" && local && gps && <TelaAjuste local={local} gps={gps} aoConfirmar={ligar} />}
      {tela === "ligando" && local && (
        <TelaLigando
          servico={servico}
          local={local}
          respondidas={preRespostas}
          aoPreResposta={registrarPre}
          aoCancelar={cancelar}
        />
      )}
      {tela === "conversa" && (
        <TelaConversa
          servico={servico}
          status={status}
          pergunta={pergunta}
          enviada={enviada}
          aoResponder={responder}
          aoTentarDeNovo={() => local && ligar(local)}
        />
      )}
      {(tela === "ligando" || tela === "conversa") && (
        <BotaoVibracao servico={servico} ligada={vibracaoLigada} aoMudar={setVibracaoLigada} />
      )}
    </main>
  );
}

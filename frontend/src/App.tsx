import { useCallback, useEffect, useRef, useState } from "react";
import { cancelarCaso, conectar, criarCaso, MOCK, type Conexao } from "./api";
import type { ExtrasEndereco } from "./components/CamposEndereco";
import type { EventoBackend, MensagemApp, PreResposta, RespostaVitima, Servico } from "./contrato";
import { enderecoDe, localDemo, obterPosicao, type Posicao } from "./geo";
import { TelaAjuste } from "./telas/TelaAjuste";
import { TelaConfigurar } from "./telas/TelaConfigurar";
import { TelaConversa } from "./telas/TelaConversa";
import { TelaEndereco } from "./telas/TelaEndereco";
import { TelaLigando } from "./telas/TelaLigando";
import { TelaServico } from "./telas/TelaServico";
import type { Local, Pergunta, StatusLigacao, Tela } from "./tipos";
import { vibrarEstado, vibrarEvento } from "./vibracao";

const STATUS_INICIAL: StatusLigacao = {
  atual: "ligando",
  atendeu: false,
  repassado: false,
  confirmado: false,
  caiu: false,
  reconectando: false,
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
  const casoAtual = useRef<string | null>(null);
  const timerEnviada = useRef<number | undefined>(undefined);
  const [preRespostas, setPreRespostas] = useState<PreResposta[]>([]);
  const preRef = useRef<PreResposta[]>([]);
  const pendentes = useRef<MensagemApp[]>([]);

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
  const [semGps, setSemGps] = useState(false);
  const [extras, setExtras] = useState<ExtrasEndereco>({ complemento: "", referencia: "" });
  const extrasRef = useRef(extras);

  const mudarExtras = (v: ExtrasEndereco) => {
    extrasRef.current = v;
    setExtras(v);
  };
  const [vibracao, setVibracao] = useState(false);
  const vibracaoRef = useRef(false);
  const servicoRef = useRef<Servico>(servico);
  const ultimoEstado = useRef<string | null>(null);

  const mudarVibracao = (v: boolean) => {
    vibracaoRef.current = v;
    setVibracao(v);
  };

  useEffect(() => {
    servicoRef.current = servico;
  }, [servico]);

  useEffect(() => {
    let ativo = true;
    obterPosicao()
      .then((p) => (p ? enderecoDe(p, false) : MOCK ? localDemo() : null))
      .then((l) => {
        if (!ativo) return;
        if (!l || l.lat === null || l.lon === null) {
          setSemGps(true);
          setTela((t) => (t === "endereco" ? "ajuste" : t));
          return;
        }
        setGps({ lat: l.lat, lon: l.lon });
        setLocal((atual) => atual ?? l);
      });
    return () => {
      ativo = false;
    };
  }, []);

  const aoEvento = useCallback((e: EventoBackend) => {
    if (e.tipo === "pergunta") {
      clearTimeout(timerEnviada.current);
      setEnviada(false);
      setPergunta(e);
      setTela("conversa");
      vibrarEvento("nova_pergunta", servicoRef.current, vibracaoRef.current);
      return;
    }
    if (ultimoEstado.current !== e.estado) {
      ultimoEstado.current = e.estado;
      vibrarEstado(e.estado, servicoRef.current, vibracaoRef.current);
    }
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
    // Fechar o WebSocket não desliga o telefone: o backend precisa desligar na Twilio.
    if (casoAtual.current) cancelarCaso(casoAtual.current);
    casoAtual.current = null;
  };

  const ligar = async (l: Local) => {
    encerrar();
    pendentes.current = [...preRef.current];
    ultimoEstado.current = null;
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
        complemento: extrasRef.current.complemento,
        referencia: extrasRef.current.referencia,
      });
      if (minha !== tentativa.current) {
        cancelarCaso(caso_id); // cancelou enquanto o caso era criado
        return;
      }
      casoAtual.current = caso_id;
      conexao.current = conectar(
        caso_id,
        servico,
        aoEvento,
        () => {
          caiu();
          setTela("conversa");
        },
        (sim) => setStatus((s) => ({ ...s, reconectando: sim })),
      );
      pendentes.current.splice(0).forEach((m) => conexao.current?.enviar(m));
    } catch (err) {
      console.error(err);
      if (minha !== tentativa.current) return;
      caiu();
      setTela("conversa");
    }
  };

  const responder = (r: RespostaVitima) => {
    enviar(r);
    vibrarEvento("toque", servico, vibracao);
    setPergunta(null);
    setEnviada(true);
    clearTimeout(timerEnviada.current);
    timerEnviada.current = window.setTimeout(() => setEnviada(false), 2000);
  };

  const cancelar = () => {
    encerrar();
    setTela("servico");
  };

  // Fim normal (socorro confirmado): só fecha a conexão. Não desliga o telefone,
  // para não cortar o atendente; o agente encerra a ligação sozinho.
  const voltarAoInicio = () => {
    tentativa.current += 1;
    clearTimeout(timerEnviada.current);
    conexao.current?.fechar();
    conexao.current = null;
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
            setTela(semGps ? "ajuste" : "endereco");
          }}
          aoConfigurar={() => setTela("configurar")}
        />
      )}
      {tela === "endereco" && (
        <TelaEndereco
          local={local}
          extras={extras}
          aoExtras={mudarExtras}
          aoSim={() => local && ligar(local)}
          aoNao={() => setTela("ajuste")}
        />
      )}
      {tela === "ajuste" && (gps || semGps) && (
        <TelaAjuste local={local} gps={gps} extras={extras} aoExtras={mudarExtras} aoConfirmar={ligar} />
      )}
      {tela === "ligando" && local && (
        <TelaLigando
          servico={servico}
          local={local}
          complemento={extras.complemento}
          respondidas={preRespostas}
          reconectando={status.reconectando}
          vibracao={vibracao}
          aoVibracao={mudarVibracao}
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
          vibracao={vibracao}
          aoVibracao={mudarVibracao}
          aoResponder={responder}
          aoTentarDeNovo={() => local && ligar(local)}
          aoInicio={voltarAoInicio}
        />
      )}
    </main>
  );
}

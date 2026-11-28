import { ArrowUp, Camera, CircleHelp, Keyboard, PhoneOff, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";

interface Props {
  completa: boolean;
  podeEscrever: boolean;
  podeNaoEntendi: boolean;
  aoEnviarTexto: (t: string) => void;
  aoNaoEntendi: () => void;
  aoEncerrar: () => void;
}

export function BarraControles({ completa, podeEscrever, podeNaoEntendi, aoEnviarTexto, aoNaoEntendi, aoEncerrar }: Props) {
  const [confirmando, setConfirmando] = useState(false);
  const [escrevendo, setEscrevendo] = useState(false);
  const [texto, setTexto] = useState("");
  const timer = useRef<number | undefined>(undefined);

  useEffect(() => () => clearTimeout(timer.current), []);

  useEffect(() => {
    if (!podeEscrever) setEscrevendo(false);
  }, [podeEscrever]);

  const encerrar = () => {
    if (confirmando) {
      clearTimeout(timer.current);
      aoEncerrar();
      return;
    }
    setConfirmando(true);
    timer.current = window.setTimeout(() => setConfirmando(false), 3000);
  };

  return (
    <>
      {confirmando && <p className="aviso-encerrar">Toque de novo para encerrar</p>}
      <nav className={`barra-controles${completa ? "" : " so-encerrar"}`}>
        {completa && (
          <>
            <button className="controle" onClick={() => setEscrevendo(true)} disabled={!podeEscrever}>
              <span className="controle-circulo">
                <Keyboard size={28} />
              </span>
              Escrever
            </button>
            <button className="controle" onClick={aoNaoEntendi} disabled={!podeNaoEntendi}>
              <span className="controle-circulo">
                <CircleHelp size={28} />
              </span>
              Não entendi
            </button>
            <button className="controle em-breve-controle" disabled aria-label="Câmera, em breve">
              <span className="controle-circulo">
                <Camera size={28} />
              </span>
              Em breve
            </button>
          </>
        )}
        <button className={`controle${confirmando ? " confirmando" : ""}`} onClick={encerrar}>
          <span className="controle-circulo encerrar">
            <PhoneOff size={28} color="#fff" />
          </span>
          {confirmando ? "Toque de novo" : "Encerrar"}
        </button>
      </nav>
      {escrevendo && (
        <div className="folha-fundo" onClick={() => setEscrevendo(false)}>
          <form
            className="folha"
            onClick={(e) => e.stopPropagation()}
            onSubmit={(e) => {
              e.preventDefault();
              const t = texto.trim();
              if (!t) return;
              aoEnviarTexto(t);
              setTexto("");
              setEscrevendo(false);
            }}
          >
            <div className="folha-topo">
              <span className="subtitulo">Escrever</span>
              <button type="button" className="folha-fechar" aria-label="Fechar" onClick={() => setEscrevendo(false)}>
                <X size={24} />
              </button>
            </div>
            <div className="linha-texto">
              <input
                className="input"
                autoFocus
                value={texto}
                onChange={(e) => setTexto(e.target.value)}
                placeholder="Escrever o que quiser"
              />
              <button className="btn-enviar" type="submit" aria-label="Enviar">
                <ArrowUp size={26} color="#fff" />
              </button>
            </div>
          </form>
        </div>
      )}
    </>
  );
}

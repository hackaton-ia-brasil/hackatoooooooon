import { Hand, RotateCcw } from "lucide-react";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { ancorarWidget, aoMudarVLibras, sinalizar, vlibrasPronto } from "../vlibras";

interface Props {
  texto: string;
  altura?: number;
  limpo?: boolean;
  flexivel?: boolean;
}

export function LibrasPanel({ texto, altura = 140, limpo = false, flexivel = false }: Props) {
  const painel = useRef<HTMLDivElement>(null);
  const ref = useRef<HTMLParagraphElement>(null);
  const [pronto, setPronto] = useState(vlibrasPronto());

  useEffect(() => aoMudarVLibras(setPronto), []);

  useLayoutEffect(() => (painel.current ? ancorarWidget(painel.current) : undefined), []);

  useEffect(() => {
    if (!pronto) return;
    const t = setTimeout(() => sinalizar(ref.current), 400);
    return () => clearTimeout(t);
  }, [pronto, texto]);

  return (
    <div className={`libras-panel${pronto ? " com-avatar" : ""}${limpo ? " limpo" : ""}${flexivel ? " flexivel" : ""}`}
      style={flexivel ? { minHeight: altura } : { height: altura }} ref={painel}>
      <Hand size={40} color="var(--blue)" strokeWidth={1.6} />
      <p className="libras-texto" ref={ref} data-libras-alvo>
        {texto}
      </p>
      <button className="libras-repetir" aria-label="Repetir" onClick={() => sinalizar(ref.current)}>
        <RotateCcw size={22} color="#fff" />
      </button>
    </div>
  );
}

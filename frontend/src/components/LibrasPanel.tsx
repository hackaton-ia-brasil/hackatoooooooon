import { Hand, RotateCcw } from "lucide-react";

interface Props {
  texto: string;
  altura?: number;
}

export function LibrasPanel({ texto, altura = 140 }: Props) {
  return (
    <div className="libras-panel" style={{ height: altura }}>
      <Hand size={40} color="var(--blue)" strokeWidth={1.6} />
      <p className="libras-texto">{texto}</p>
      <button className="libras-repetir" aria-label="Repetir">
        <RotateCcw size={22} color="#fff" />
      </button>
    </div>
  );
}

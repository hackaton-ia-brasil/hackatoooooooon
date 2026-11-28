import { VolumeX } from "lucide-react";

export function Topo({ passo }: { passo?: string }) {
  return (
    <div className="topo">
      <span className="passo">{passo ?? ""}</span>
      <span className="chip-silencioso">
        <VolumeX size={18} />
        Modo silencioso
      </span>
    </div>
  );
}

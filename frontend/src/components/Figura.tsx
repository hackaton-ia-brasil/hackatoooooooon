import type { LucideIcon } from "lucide-react";
import { useState } from "react";

interface Props {
  src?: string;
  alt: string;
  tamanho: number;
  Icone: LucideIcon;
  cor: string;
  tamanhoIcone: number;
}

export function Figura({ src, alt, tamanho, Icone, cor, tamanhoIcone }: Props) {
  const [falhou, setFalhou] = useState(false);
  if (src && !falhou) {
    return (
      <img
        className="pictograma"
        src={src}
        alt={alt}
        width={tamanho}
        height={tamanho}
        draggable={false}
        onError={() => setFalhou(true)}
      />
    );
  }
  return <Icone size={tamanhoIcone} color={cor} strokeWidth={1.6} aria-label={alt} />;
}

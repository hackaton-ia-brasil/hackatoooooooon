import type { Servico } from "../contrato";

interface Props {
  servico: Servico;
  size: number;
  cor?: string;
}

export function ServiceIcon({ servico, size, cor = "currentColor" }: Props) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke={cor}
      color={cor}
      strokeWidth={1.6}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {servico === "policia" && (
        <>
          <path d="M5 17H3v-5l2-4.5h14L21 12v5h-2" />
          <path d="M9 17h6" />
          <path d="M4 12h16" />
          <circle cx="7" cy="17" r="2" />
          <circle cx="17" cy="17" r="2" />
          <rect x="10" y="3.5" width="4" height="4" rx="1" fill="currentColor" />
          <path d="M7.5 3.5 6.5 2.5" />
          <path d="m16.5 3.5 1-1" />
        </>
      )}
      {servico === "bombeiros" && (
        <>
          <path d="M2 17V10h11v7" />
          <path d="M13 11.5h4.5L21 15v2h-2" />
          <path d="M8 17h7" />
          <circle cx="6" cy="17" r="2" />
          <circle cx="17" cy="17" r="2" />
          <path d="M2.5 7.5 12 4" />
          <path d="M3.5 9 2.8 7.2" />
          <path d="M6.5 8 5.8 6.2" />
          <path d="M9.5 7 8.8 5.2" />
        </>
      )}
      {servico === "samu" && (
        <>
          <path d="M2 17V6.5h12V17" />
          <path d="M14 10h4l4 4v3h-3" />
          <path d="M8 17h7" />
          <circle cx="6" cy="17" r="2" />
          <circle cx="17" cy="17" r="2" />
          <path d="M8 9v4.5" strokeWidth={2.2} />
          <path d="M5.75 11.25h4.5" strokeWidth={2.2} />
        </>
      )}
    </svg>
  );
}

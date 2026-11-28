declare global {
  interface Window {
    VLibras?: { Widget: new (opcoes: { rootPath: string; avatar?: string }) => unknown };
    VLibrasWidget?: { open?: () => void };
  }
}

const RAIZ = "https://vlibras.gov.br/app";
const MARCA = "__vlibrasSyntheticClick";
const ALVO = "[data-libras-alvo]";

type Ouvinte = (ok: boolean) => void;

let estado: "parado" | "carregando" | "pronto" | "falhou" = "parado";
const ouvintes = new Set<Ouvinte>();

function avisar(ok: boolean) {
  ouvintes.forEach((o) => o(ok));
}

function proteger(ev: MouseEvent) {
  const alvo = ev.target as Element | null;
  if (alvo?.closest?.(ALVO)) return;
  Object.defineProperty(ev, MARCA, { value: true });
}

export function carregarVLibras() {
  if (estado !== "parado") return;
  estado = "carregando";
  window.addEventListener("click", proteger, true);
  const s = document.createElement("script");
  s.src = `${RAIZ}/vlibras-plugin.js`;
  s.async = true;
  s.onload = () => {
    try {
      new window.VLibras!.Widget({ rootPath: RAIZ, avatar: "hosana" });
      setTimeout(() => {
        window.VLibrasWidget?.open?.();
        aguardarPlayer();
      }, 300);
    } catch (err) {
      console.warn("vlibras falhou", err);
      estado = "falhou";
      avisar(false);
    }
  };
  s.onerror = () => {
    estado = "falhou";
    avisar(false);
  };
  document.body.appendChild(s);
}

const ESTILO_INTERNO = `
#vlibras-app {
  z-index: 40 !important;
  top: var(--vl-top, 0) !important;
  left: var(--vl-left, 0) !important;
  right: auto !important;
  bottom: auto !important;
  translate: none !important;
  transform: none !important;
  animation: none !important;
  transition: none !important;
  --widget-width: var(--vl-w, 260px) !important;
  --player-height: var(--vl-h, 136px) !important;
}
#vlibras-app .widget-radius { border-radius: 18px !important; background: transparent !important; box-shadow: none !important; width: var(--vl-w, 260px) !important; }
#vlibras-app-content > div.relative.z-50 { display: none !important; }
#vlibras-app-content > div.absolute { display: none !important; }
#vlibras-app .widget-radius > div.absolute.inset-0.-z-50 { background: #E6EEFB !important; }
#vlibras-app-content > iframe { margin: 0 !important; height: var(--vl-h, 136px) !important; max-height: none !important; }
`;

function aguardarPlayer() {
  const inicio = Date.now();
  const timer = setInterval(() => {
    const host = document.getElementById("vlibras-app-root");
    const sombra = host?.shadowRoot;
    if (sombra && !sombra.getElementById("estilo-socorro")) {
      const st = document.createElement("style");
      st.id = "estilo-socorro";
      st.textContent = ESTILO_INTERNO;
      sombra.appendChild(st);
      document.documentElement.classList.add("vl-estilizado");
    }
    const status = host?.dataset.status;
    if (status === "idle" || status === "playing") {
      clearInterval(timer);
      estado = "pronto";
      avisar(true);
    } else if (Date.now() - inicio > 60000) {
      clearInterval(timer);
      estado = "falhou";
      avisar(false);
    }
  }, 100);
}

export function vlibrasPronto() {
  return estado === "pronto";
}

export function aoMudarVLibras(o: Ouvinte) {
  ouvintes.add(o);
  return () => {
    ouvintes.delete(o);
  };
}

export function sinalizar(el: HTMLElement | null) {
  if (!el || estado !== "pronto") return;
  el.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, view: window }));
}

let painelAtivo: HTMLElement | null = null;

let ultimaPosicao = "";

function posicionar() {
  const raiz = document.documentElement;
  if (!painelAtivo || !painelAtivo.isConnected) {
    ultimaPosicao = "";
    raiz.classList.remove("vl-com-painel");
    return;
  }
  const r = painelAtivo.getBoundingClientRect();
  const valores = [r.top + 2, r.left + 2, r.width - 4, r.height - 4].map((v) => Math.round(v));
  const chave = valores.join(",");
  if (chave !== ultimaPosicao) {
    ultimaPosicao = chave;
    const [top, left, w, h] = valores;
    raiz.style.setProperty("--vl-top", `${top}px`);
    raiz.style.setProperty("--vl-left", `${left}px`);
    raiz.style.setProperty("--vl-w", `${w}px`);
    raiz.style.setProperty("--vl-h", `${h}px`);
  }
  if (!raiz.classList.contains("vl-com-painel")) raiz.classList.add("vl-com-painel");
}

let ouvindo = false;

export function ancorarWidget(el: HTMLElement) {
  painelAtivo = el;
  if (!ouvindo) {
    ouvindo = true;
    window.addEventListener("resize", posicionar);
    window.addEventListener("scroll", posicionar, true);
  }
  const obs = new ResizeObserver(posicionar);
  obs.observe(el);
  const ciclo = window.setInterval(posicionar, 250);
  posicionar();
  return () => {
    obs.disconnect();
    clearInterval(ciclo);
    if (painelAtivo === el) painelAtivo = null;
    requestAnimationFrame(posicionar);
  };
}

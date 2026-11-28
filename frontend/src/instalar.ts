interface EventoInstalar extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

let pendente: EventoInstalar | null = null;
const ouvintes = new Set<(ok: boolean) => void>();

window.addEventListener("beforeinstallprompt", (e) => {
  e.preventDefault();
  pendente = e as EventoInstalar;
  ouvintes.forEach((o) => o(true));
});

window.addEventListener("appinstalled", () => {
  pendente = null;
  ouvintes.forEach((o) => o(false));
});

export function podeInstalar() {
  return pendente !== null;
}

export function aoMudarInstalavel(o: (ok: boolean) => void) {
  ouvintes.add(o);
  return () => {
    ouvintes.delete(o);
  };
}

export async function instalar() {
  if (!pendente) return false;
  await pendente.prompt();
  const { outcome } = await pendente.userChoice;
  pendente = null;
  ouvintes.forEach((o) => o(false));
  return outcome === "accepted";
}

import { ArrowLeft, Check, Copy, Download, ExternalLink } from "lucide-react";
import { useEffect, useState } from "react";
import type { Servico } from "../contrato";
import { LibrasPanel } from "../components/LibrasPanel";
import { ServiceIcon } from "../components/ServiceIcon";
import { aoMudarInstalavel, instalar, podeInstalar } from "../instalar";
import { detectarMarca, type Marca } from "../marca";
import { ORDEM_SERVICOS, SERVICOS } from "../servicos";

const NOMES: Record<Marca, string> = {
  iphone: "iPhone",
  samsung: "Samsung",
  pixel: "Pixel",
  motorola: "Motorola",
  xiaomi: "Xiaomi",
  outro: "Outro",
};

const INSTALAR_ANDROID = "Instale o app: no Chrome, toque em ⋮ e depois em “Instalar app” ou “Adicionar à tela inicial”.";

function passos(marca: Marca, servico: string): { titulo: string; itens: string[] }[] {
  const nomeAtalho = `Socorro ${servico}`;
  switch (marca) {
    case "iphone":
      return [
        {
          titulo: "Botão de Ação (iPhone 15 Pro, 16 e 17)",
          itens: [
            "Copie o link acima.",
            "Abra o app Atalhos e toque em +.",
            "Toque em “Adicionar ação”, procure “Abrir URLs” e cole o link.",
            `Dê o nome “${nomeAtalho}” e salve.`,
            `Ajustes → Botão de Ação → deslize até “Atalho” → escolha “${nomeAtalho}”.`,
          ],
        },
        {
          titulo: "Tocar atrás (qualquer iPhone a partir do 8)",
          itens: [
            "Crie o atalho como acima.",
            `Ajustes → Acessibilidade → Toque → Tocar Atrás → Toque Duplo → escolha “${nomeAtalho}”.`,
          ],
        },
      ];
    case "samsung":
      return [
        {
          titulo: "Dois toques no botão lateral",
          itens: [
            INSTALAR_ANDROID,
            "Configurações → Recursos avançados → Botão lateral.",
            "Ative “Pressionar duas vezes” → “Abrir app” → escolha “Socorro”.",
          ],
        },
      ];
    case "pixel":
      return [
        {
          titulo: "Quick Tap (dois toques na traseira)",
          itens: [
            INSTALAR_ANDROID,
            "Configurações → Sistema → Gestos → Quick Tap.",
            "Ative, escolha “Abrir app” e depois “Socorro”.",
          ],
        },
      ];
    case "motorola":
      return [
        {
          titulo: "Quick Launch (dois toques na traseira)",
          itens: [
            INSTALAR_ANDROID,
            "Abra o app Moto → Gestos → Quick Launch.",
            "Ative, escolha “Abrir app” e depois “Socorro”.",
          ],
        },
      ];
    case "xiaomi":
      return [
        {
          titulo: "Tocar atrás",
          itens: [
            INSTALAR_ANDROID,
            "Configurações → Configurações adicionais → Atalhos de gestos → Tocar atrás.",
            "Se aparecer “Abrir app”, escolha “Socorro”. Se não aparecer, deixe o ícone na primeira tela.",
          ],
        },
      ];
    default:
      return [
        {
          titulo: "Ícone na tela inicial",
          itens: [
            INSTALAR_ANDROID,
            "Deixe o ícone na primeira tela do celular.",
            "Segure o ícone para escolher SAMU, Polícia ou Bombeiros direto.",
          ],
        },
      ];
  }
}

export function TelaConfigurar({ aoVoltar }: { aoVoltar: () => void }) {
  const [marca, setMarca] = useState<Marca>("outro");
  const [servico, setServico] = useState<Servico>("policia");
  const [copiado, setCopiado] = useState(false);
  const [instalavel, setInstalavel] = useState(podeInstalar());

  useEffect(() => {
    detectarMarca().then(setMarca);
    return aoMudarInstalavel(setInstalavel);
  }, []);

  const link = `${location.origin}/?servico=${servico}`;
  const info = SERVICOS[servico];

  const copiar = async () => {
    try {
      await navigator.clipboard.writeText(link);
    } catch {
      const campo = document.getElementById("link-atalho") as HTMLInputElement | null;
      campo?.select();
      document.execCommand("copy");
    }
    setCopiado(true);
    setTimeout(() => setCopiado(false), 2000);
  };

  return (
    <div className="tela">
      <button className="btn-voltar" onClick={aoVoltar}>
        <ArrowLeft size={24} />
        Voltar
      </button>
      <LibrasPanel texto="Configure um botão do celular para abrir o app rápido" />
      <h1 className="titulo">Atalho rápido</h1>

      <div className="seletor-marca">
        {(Object.keys(NOMES) as Marca[]).map((m) => (
          <button key={m} className={`chip-marca${m === marca ? " ativo" : ""}`} onClick={() => setMarca(m)}>
            {NOMES[m]}
          </button>
        ))}
      </div>

      {marca !== "iphone" && instalavel && (
        <button className="btn-grande btn-verde" onClick={instalar}>
          <Download size={32} />
          Instalar app
        </button>
      )}

      {marca === "iphone" && (
        <div className="card bloco-config">
          <p className="rotulo-pequeno">O botão vai chamar:</p>
          <div className="seletor-servico">
            {ORDEM_SERVICOS.map((s) => (
              <button
                key={s}
                className={`btn-servico-mini${s === servico ? " ativo" : ""}`}
                style={s === servico ? { borderColor: SERVICOS[s].cor, background: SERVICOS[s].tint } : undefined}
                onClick={() => setServico(s)}
              >
                <ServiceIcon servico={s} size={40} cor={SERVICOS[s].cor} />
                <span>{SERVICOS[s].nome}</span>
              </button>
            ))}
          </div>
          <div className="linha-texto">
            <input id="link-atalho" className="input" readOnly value={link} onFocus={(e) => e.target.select()} />
            <button className="btn-enviar" onClick={copiar} aria-label="Copiar link">
              {copiado ? <Check size={26} color="#fff" /> : <Copy size={24} color="#fff" />}
            </button>
          </div>
          {copiado && <p className="copiado">Link copiado ✓</p>}
        </div>
      )}

      {passos(marca, info.nome).map((g) => (
        <div key={g.titulo} className="card bloco-config">
          <h2 className="subtitulo">{g.titulo}</h2>
          <ol className="lista-passos">
            {g.itens.map((t) => (
              <li key={t}>{t}</li>
            ))}
          </ol>
        </div>
      ))}

      <a className="btn-secundario" href={`/?servico=${servico}`}>
        <ExternalLink size={22} />
        Testar o atalho
      </a>
    </div>
  );
}

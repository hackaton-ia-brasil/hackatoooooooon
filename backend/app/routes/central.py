"""Plano B sem telefone: a "central" conversa com a Lia pelo navegador.

Com MODO_LIGACAO=navegador no .env, POST /casos/{id}/ligar não chama o Twilio: só marca
o caso como "ligando". A pessoa que faz a central deixa /central aberto no notebook
(fone + microfone). Quando um caso chega, a página mostra o widget da ElevenLabs com as
variáveis do caso; ao clicar para conversar, é como atender o telefone. O app da vítima,
as tools e o prompt funcionam igual à ligação telefônica.
"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse

from app import config, store
from app.services.elevenlabs import variaveis_dinamicas

router = APIRouter()

EM_ANDAMENTO = {"ligando", "atendeu", "dados_repassados"}


@router.get("/central/ultimo")
async def ultimo_caso():
    """Caso mais recente que está "ligando" ou em conversa (a página da central consulta isto)."""
    ativos = [c for c in store.casos.values() if c.estado in EM_ANDAMENTO]
    if not ativos:
        return {"caso": None}
    caso = max(ativos, key=lambda c: c.criado_em)
    return {"caso": {"id": caso.id, "estado": caso.estado, "variaveis": variaveis_dinamicas(caso)},
            "agent_id": config.ELEVENLABS_AGENT_ID}


@router.get("/central/caso/{caso_id}")
async def caso_da_central(caso_id: str):
    caso = store.casos.get(caso_id)
    if caso is None:
        raise HTTPException(404, "caso não encontrado")
    return {"caso": {"id": caso.id, "estado": caso.estado, "variaveis": variaveis_dinamicas(caso)},
            "agent_id": config.ELEVENLABS_AGENT_ID}


PAGINA = """<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="google" content="notranslate">
<title>Central (teste)</title>
<style>
  body { font-family: system-ui, sans-serif; max-width: 640px; margin: 40px auto; padding: 0 16px; color: #1a1a1a; }
  h1 { font-size: 22px; } .aviso { color: #666; }
  .caso { border: 2px solid #c0392b; border-radius: 12px; padding: 16px 20px; margin-top: 20px; }
  .caso h2 { margin: 0 0 8px; color: #c0392b; } dt { font-weight: 600; margin-top: 6px; } dd { margin: 0; }
  .estado { display: inline-block; background: #eee; border-radius: 999px; padding: 2px 10px; font-size: 14px; }
</style></head>
<body>
<h1>📞 Central de atendimento (teste)</h1>
<p class="aviso" id="aviso">Aguardando um pedido de socorro…</p>
<div id="painel"></div>
<script src="https://unpkg.com/@elevenlabs/convai-widget-embed" async type="text/javascript"></script>
<script>
  const fixo = location.pathname.match(/^\\/central\\/([0-9a-f]+)$/);
  const url = fixo ? `/central/caso/${fixo[1]}` : "/central/ultimo";
  let atual = null;
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
  async function verificar() {
    try {
      const r = await fetch(url, { headers: { "ngrok-skip-browser-warning": "true" } });
      const d = await r.json();
      const c = d.caso;
      if (!c) { return; }
      document.getElementById("estado") && (document.getElementById("estado").textContent = c.estado);
      if (atual === c.id) return;
      atual = c.id;
      const v = c.variaveis;
      document.getElementById("aviso").textContent = "🔔 Chamada recebida! Clique no botão da Lia (canto da tela) para atender.";
      document.getElementById("painel").innerHTML = `
        <div class="caso"><h2>Pedido de socorro <span class="estado" id="estado">${esc(c.estado)}</span></h2>
        <dl><dt>Serviço</dt><dd>${esc(v.servico)}</dd><dt>Endereço</dt><dd>${esc(v.endereco) || "—"}</dd></dl></div>`;
      document.querySelectorAll("elevenlabs-convai").forEach((w) => w.remove());
      const w = document.createElement("elevenlabs-convai");
      w.setAttribute("agent-id", d.agent_id);
      const vars = {};
      for (const [k, val] of Object.entries(v)) vars[k] = val === null ? "" : val;
      w.setAttribute("dynamic-variables", JSON.stringify(vars));
      document.body.appendChild(w);
    } catch (e) { console.warn(e); }
  }
  verificar(); setInterval(verificar, 2000);
</script>
</body></html>"""


@router.get("/central", response_class=HTMLResponse)
@router.get("/central/{caso_id}", response_class=HTMLResponse)
async def pagina_central(caso_id: str = ""):
    return PAGINA

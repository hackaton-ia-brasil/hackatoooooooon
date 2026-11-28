import { mkdir, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const LISTA = [
  ["sim", "sim"],
  ["nao", "não"],
  ["nao_sei", "não sei"],
  ["arma", "revólver", "pistola"],
  ["sem_arma", "mão", "mano"],
  ["eu", "eu"],
  ["outra_pessoa", "outra pessoa", "otra persona"],
  ["acordado", "acordado", "despierto"],
  ["respirar", "respirar"],
  ["sangue", "sangue"],
  ["ferido", "ferido", "herida"],
  ["esconder", "esconder"],
  ["fogo", "fogo"],
  ["fumaca", "fumaça", "humo"],
  ["agressor", "ladrão", "ladrón"],
];

const API = "https://api.arasaac.org/v1/pictograms";
const destino = join(dirname(fileURLToPath(import.meta.url)), "..", "public", "pictogramas");

async function buscar(idioma, palavra) {
  const r = await fetch(`${API}/${idioma}/search/${encodeURIComponent(palavra)}`);
  if (!r.ok) return [];
  const dados = await r.json();
  return Array.isArray(dados) ? dados : [];
}

function escolher(resultados, palavra) {
  const alvo = palavra.toLowerCase();
  const exato = resultados.find((p) => p.keywords?.some((k) => k.keyword?.toLowerCase() === alvo));
  return exato ?? resultados[0];
}

await mkdir(destino, { recursive: true });

for (const [chave, palavra, espanhol] of LISTA) {
  const tentativas = [
    ["pt", palavra],
    ["br", palavra],
    ...(espanhol ? [["es", espanhol]] : []),
  ];
  let achado = null;
  for (const [idioma, termo] of tentativas) {
    const resultados = await buscar(idioma, termo);
    if (resultados.length) {
      achado = { ...escolher(resultados, termo), idioma, termo };
      break;
    }
  }
  if (!achado) {
    console.log(`${chave}: nada encontrado`);
    continue;
  }
  const png = await fetch(`https://static.arasaac.org/pictograms/${achado._id}/${achado._id}_500.png`);
  if (!png.ok) {
    console.log(`${chave}: falhou ao baixar ${achado._id}`);
    continue;
  }
  await writeFile(join(destino, `${chave}.png`), Buffer.from(await png.arrayBuffer()));
  console.log(`${chave}: ${achado._id} (${achado.idioma}: ${achado.termo})`);
}

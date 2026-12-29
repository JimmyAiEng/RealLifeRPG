import { ajustarNomes, desenhar, destacar, itensDoPlano } from "./arvore.js";
import { mostrarItem, mostrarResumo } from "./painel.js";

const svg = document.getElementById("arvore");
const painel = document.getElementById("painel");
const conteudo = document.getElementById("conteudo");
const semPlano = document.getElementById("sem-plano");
const rotuloDoSeletor = document.getElementById("seletor");
const seletor = rotuloDoSeletor.querySelector("select");

let itens = new Map();
let chaveEscolhida = null;

async function pedir(caminho) {
  const resposta = await fetch(caminho);
  const corpo = await resposta.json();
  if (!resposta.ok) throw new Error(corpo.mensagem);
  return corpo;
}

async function escolher(chave) {
  chaveEscolhida = chave;
  const no = itens.get(chave);
  destacar(svg, chave);
  if (no.nivel === 0) {
    mostrarResumo(painel, no.dado, escolher);
    return;
  }
  mostrarItem(painel, no, null, escolher);
  if (no.nivel !== 3) return;
  const { registros } = await pedir(`/api/indicadores/${no.dado.id}/registros`);
  if (chaveEscolhida === chave) mostrarItem(painel, no, registros, escolher);
}

function mostrarSeletor(planos, plano) {
  seletor.replaceChildren(...planos.map(({ id, ano, estado }) => new Option(`${ano}, ${estado}`, id)));
  if (plano) seletor.value = plano.id;
  rotuloDoSeletor.hidden = planos.length < 2;
}

async function abrirPlano(identificador) {
  const caminho = identificador ? `/api/arvore?plano=${identificador}` : "/api/arvore";
  const { planos, plano } = await pedir(caminho);
  mostrarSeletor(planos, plano);
  semPlano.hidden = plano !== null;
  conteudo.hidden = plano === null;
  if (!plano) return;
  const todos = itensDoPlano(plano);
  itens = new Map(todos.map((no) => [no.chave, no]));
  desenhar(svg, todos);
  mostrarResumo(painel, plano, escolher);
}

svg.addEventListener("click", (evento) => {
  const alvo = evento.target.closest("[data-item], [data-alvo]");
  if (alvo) escolher(alvo.dataset.item ?? alvo.dataset.alvo).catch(console.error);
});
seletor.addEventListener("change", () => abrirPlano(seletor.value));
new ResizeObserver(() => ajustarNomes(svg)).observe(svg);
await abrirPlano();

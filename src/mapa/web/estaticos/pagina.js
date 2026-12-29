import { ajustarNomes, desenhar, destacar, itensDoPlano, periodo } from "./arvore.js";
import { navegar } from "./navegacao.js";
import { mostrarItem, mostrarResumo } from "./painel.js";

const INTERVALO_DA_ATUALIZACAO = 1000;

const svg = document.getElementById("arvore");
const detalhes = document.getElementById("detalhes");
const aviso = document.getElementById("aviso");
const conteudo = document.getElementById("conteudo");
const semPlano = document.getElementById("sem-plano");
const semConexao = document.getElementById("sem-conexao");
const rotuloDoSeletor = document.getElementById("seletor");
const seletor = rotuloDoSeletor.querySelector("select");

let itens = new Map();
let chaveDoPlano = null;
let chaveEscolhida = null;
let planoPedido = null;
let dadosMostrados = null;
let ultimoPedidoDaArvore = 0;
let registrosLidos = {};

const navegacao = navegar(svg, {
  noDe: (chave) => itens.get(chave),
  abrir: escolher,
  voltar: () => escolher(chaveDoPlano),
});

async function lerCorpo(resposta) {
  const corpo = await resposta.json();
  if (!resposta.ok) throw new Error(corpo.mensagem);
  return corpo;
}

const pedir = async (caminho) => lerCorpo(await fetch(caminho));

async function mostrar() {
  const chave = chaveEscolhida;
  const no = itens.get(chave);
  destacar(svg, chave);
  if (no.nivel === 0) {
    mostrarResumo(detalhes, no.dado, seguir);
    return;
  }
  const anteriores = registrosLidos.chave === chave ? registrosLidos.registros : null;
  mostrarItem(detalhes, no, anteriores, seguir);
  if (no.nivel !== 3) return;
  const { registros } = await pedir(`/api/indicadores/${no.dado.id}/registros`);
  registrosLidos = { chave, registros };
  if (chaveEscolhida === chave) mostrarItem(detalhes, itens.get(chave), registros, seguir);
}

function escolher(chave) {
  aviso.textContent = "";
  chaveEscolhida = chave;
  mostrar().catch(console.error);
}

function seguir(chave) {
  escolher(chave);
  navegacao.revelar(chave);
}

function mostrarSeletor(planos, plano) {
  seletor.replaceChildren(...planos.map(({ id, ano, estado }) => new Option(`${ano}, ${estado}`, id)));
  if (plano) seletor.value = plano.id;
  rotuloDoSeletor.hidden = planos.length < 2;
}

const nomeDoItem = (no) =>
  no.dado.nome ?? `A métrica de ${periodo(no.dado)} de ${no.acima.dado.nome}`;

async function desenharPlano(plano) {
  const todos = itensDoPlano(plano);
  const mesmoPlano = todos[0].chave === chaveDoPlano;
  const escolhidoAntes = itens.get(chaveEscolhida);
  itens = new Map(todos.map((no) => [no.chave, no]));
  chaveDoPlano = todos[0].chave;
  if (!mesmoPlano || !itens.has(chaveEscolhida)) {
    aviso.textContent = mesmoPlano ? `${nomeDoItem(escolhidoAntes)} saiu do plano.` : "";
    chaveEscolhida = chaveDoPlano;
  }
  navegacao.redesenhar(desenhar, todos);
  if (!mesmoPlano) navegacao.verTudo();
  await mostrar();
}

async function buscarArvore() {
  if (planoPedido) {
    const resposta = await fetch(`/api/arvore?plano=${planoPedido}`);
    if (resposta.status !== 404) return lerCorpo(resposta);
  }
  return pedir("/api/arvore");
}

async function atualizar() {
  const pedido = ++ultimoPedidoDaArvore;
  const { revisao, hoje, planos, plano } = await buscarArvore();
  if (pedido !== ultimoPedidoDaArvore) return;
  planoPedido = plano?.id;
  mostrarSeletor(planos, plano);
  semPlano.hidden = plano !== null;
  conteudo.hidden = plano === null;
  if (plano) await desenharPlano(plano);
  dadosMostrados = `${revisao} ${hoje}`;
}

async function acompanhar() {
  try {
    const { revisao, hoje } = await pedir("/api/revisao");
    if (`${revisao} ${hoje}` !== dadosMostrados) await atualizar();
    semConexao.hidden = true;
  } catch (erro) {
    dadosMostrados = null;
    semConexao.hidden = false;
    console.error(erro);
  }
  setTimeout(acompanhar, INTERVALO_DA_ATUALIZACAO);
}

svg.addEventListener("click", (evento) => {
  const alvo = evento.target.closest("[data-item], [data-alvo]");
  if (alvo) escolher(alvo.dataset.item ?? alvo.dataset.alvo);
});
seletor.addEventListener("change", () => {
  planoPedido = Number(seletor.value);
  dadosMostrados = null;
  atualizar().catch(console.error);
});
new ResizeObserver(() => ajustarNomes(svg)).observe(svg);
await acompanhar();

import { destacar, itensDoPlano, periodo } from "./arvore.js";
import { navegar } from "./navegacao.js";
import { mostrarItem, mostrarResumo } from "./painel.js";

const INTERVALO_DA_ATUALIZACAO = 1000;

const svg = document.getElementById("arvore");
const painel = document.getElementById("painel");
const botaoDoPlano = document.getElementById("plano");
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

const navegacao = navegar(svg, painel, {
  noDe: (chave) => itens.get(chave),
  abrir: escolher,
  voltar: fechar,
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
  destacar(svg, no);
  painel.hidden = !no;
  if (!no) return;
  painel.className = no.cor === null ? "" : `cor-${no.cor}`;
  if (no.nivel === 0) {
    mostrarResumo(detalhes, no.dado, escolher);
    return;
  }
  const anteriores = registrosLidos.chave === chave ? registrosLidos.registros : null;
  mostrarItem(detalhes, no, anteriores, escolher);
  if (no.nivel !== 3) return;
  const { registros } = await pedir(`/api/indicadores/${no.dado.id}/registros`);
  registrosLidos = { chave, registros };
  if (chaveEscolhida === chave) mostrarItem(detalhes, itens.get(chave), registros, escolher);
}

function escolher(chave) {
  aviso.textContent = "";
  chaveEscolhida = chave;
  painel.scrollTop = 0;
  mostrar().catch(console.error);
  navegacao.enquadrar(chave);
}

function fechar() {
  if (!chaveEscolhida) return;
  const tinhaFoco = painel.contains(document.activeElement);
  const fechada = chaveEscolhida;
  chaveEscolhida = null;
  mostrar().catch(console.error);
  navegacao.verTudo();
  if (tinhaFoco) svg.querySelector(`[data-item="${fechada}"]`).focus({ preventScroll: true });
}

function mostrarSeletor(planos, plano) {
  seletor.replaceChildren(...planos.map(({ id, ano, estado }) => new Option(`${ano}, ${estado}`, id)));
  if (plano) seletor.value = plano.id;
  rotuloDoSeletor.hidden = planos.length < 2;
  botaoDoPlano.hidden = !plano;
  if (!plano) return;
  document.getElementById("titulo-do-plano").textContent = `Plano de ${plano.ano}`;
  document.getElementById("estado-do-plano").textContent = plano.estado;
}

const nomeDoItem = (no) =>
  no.dado.nome ?? `A métrica de ${periodo(no.dado)} de ${no.acima.dado.nome}`;

async function desenharPlano(plano) {
  const todos = itensDoPlano(plano);
  const mesmoPlano = todos[0].chave === chaveDoPlano;
  const escolhidoAntes = itens.get(chaveEscolhida);
  itens = new Map(todos.map((no) => [no.chave, no]));
  chaveDoPlano = todos[0].chave;
  const saiuDoPlano = mesmoPlano && escolhidoAntes && !itens.has(chaveEscolhida);
  if (!mesmoPlano) chaveEscolhida = null;
  navegacao.redesenhar(todos);
  if (saiuDoPlano) {
    escolher(chaveDoPlano);
    aviso.textContent = `${nomeDoItem(escolhidoAntes)} saiu do plano.`;
    return;
  }
  await mostrar();
  if (!mesmoPlano) navegacao.verTudo();
}

async function buscarArvore() {
  if (planoPedido) {
    const resposta = await fetch(`/api/arvore?plano=${planoPedido}`);
    if (resposta.status !== 404) return lerCorpo(resposta);
    planoPedido = null;
  }
  return pedir("/api/arvore");
}

async function atualizar() {
  const pedido = ++ultimoPedidoDaArvore;
  const { revisao, hoje, planos, plano } = await buscarArvore();
  if (pedido !== ultimoPedidoDaArvore) return;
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
  else fechar();
});
botaoDoPlano.addEventListener("click", () => escolher(chaveDoPlano));
document.getElementById("fechar").addEventListener("click", fechar);
seletor.addEventListener("change", () => {
  planoPedido = Number(seletor.value);
  dadosMostrados = null;
  atualizar().catch(console.error);
});
new ResizeObserver(navegacao.aplicar).observe(svg);
await Promise.allSettled([...document.fonts].map((fonte) => fonte.load()));
await acompanhar();

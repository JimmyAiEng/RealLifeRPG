import { elemento } from "./arvore.js";

const LETRA_EM_PIXELS = 14;
const MAIOR_AUMENTO_DA_LETRA = 1.25;
const ALTURA_DA_LINHA = 1.1;
const LETRAS_POR_LINHA = 19;
const ESPACO_ENTRE_ITEM_E_NOME = 6;
const ESCALA_PARA_LER_NUMEROS = 1.3;
const NIVEL_DO_INDICADOR = 3;

const ESPACO_DOS_NOMES_EM_PIXELS = 128;
const LADO_DE_REFERENCIA = 900;

const aumentoDaLetra = (proporcao) => Math.min(Math.max(proporcao, 1), MAIOR_AUMENTO_DA_LETRA);

export const espacoDosNomes = (lado) => ESPACO_DOS_NOMES_EM_PIXELS * aumentoDaLetra(lado / LADO_DE_REFERENCIA);

function emDuasLinhas(texto) {
  if (texto.length <= LETRAS_POR_LINHA) return [texto];
  const espacos = [...texto.matchAll(/ /g)].map(({ index }) => index);
  if (!espacos.length) return [texto];
  const meio = texto.length / 2;
  const [corte] = espacos.toSorted((um, outro) => Math.abs(um - meio) - Math.abs(outro - meio));
  return [texto.slice(0, corte), texto.slice(corte + 1)];
}

function nomeEmLeque(no, borda) {
  const aDireita = no.angulo <= Math.PI;
  const graus = (no.angulo * 180) / Math.PI + (aDireita ? -90 : 90);
  const x = (borda + ESPACO_ENTRE_ITEM_E_NOME) * Math.sin(no.angulo);
  const y = -(borda + ESPACO_ENTRE_ITEM_E_NOME) * Math.cos(no.angulo);
  const nome = elemento("text", {
    class: `nome-de-indicador ${aDireita ? "a-direita" : "a-esquerda"} cor-${no.cor}`,
    "data-alvo": no.chave,
  });
  const linhas = emDuasLinhas(no.dado.nome);
  linhas.forEach((linha, posicao) => {
    const dy = posicao ? ALTURA_DA_LINHA : (-(linhas.length - 1) * ALTURA_DA_LINHA) / 2;
    const resto = posicao < linhas.length - 1 ? " " : "";
    nome.append(elemento("tspan", { x: 0, dy: `${dy}em` }, linha + resto));
  });
  Object.assign(nome.dataset, {
    x: no.x,
    y: no.y,
    raio: no.raio,
    leque: `translate(${x} ${y}) rotate(${graus})`,
    altura: linhas.length * ALTURA_DA_LINHA,
    espaco: no.abertura * borda,
  });
  return nome;
}

function nomeAoLado(no) {
  const nivel = no.nivel === 1 ? "linha" : "objetivo";
  const nome = elemento("text", { class: `nome-de-${nivel} cor-${no.cor}`, "data-alvo": no.chave }, no.dado.nome);
  Object.assign(nome.dataset, { x: no.x, y: no.y, raio: no.raio });
  return nome;
}

export function desenharNomes(itens, borda) {
  const nomes = elemento("g", { class: "nomes", "aria-hidden": true });
  const comNome = itens.filter((no) => no.nivel > 0 && no.nivel <= NIVEL_DO_INDICADOR);
  nomes.append(...comNome.map((no) => (no.nivel === NIVEL_DO_INDICADOR ? nomeEmLeque(no, borda) : nomeAoLado(no))));
  return nomes;
}

const tocam = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;

export const contem = (area, caixa) =>
  caixa.left >= area.left &&
  caixa.right <= area.right &&
  caixa.top >= area.top &&
  caixa.bottom <= area.bottom;

function acharLugar(nome, area, ocupados, escala) {
  const { x, y, raio } = nome.dataset;
  const { width: largura, height: altura } = nome.getBBox();
  const afastamento = Number(raio) + ESPACO_ENTRE_ITEM_E_NOME / escala;
  const lugares = [
    [0, afastamento + altura / 2],
    [0, -afastamento - altura / 2],
    [afastamento + largura / 2, 0],
    [-afastamento - largura / 2, 0],
  ];
  for (const [horizontal, vertical] of lugares) {
    nome.setAttribute("transform", `translate(${Number(x) + horizontal} ${Number(y) + vertical})`);
    const caixa = nome.getBoundingClientRect();
    if (contem(area, caixa) && !ocupados.some((ocupado) => tocam(ocupado, caixa))) return caixa;
  }
  return null;
}

function abrirEmLeque(nome, area, escala, letra) {
  nome.classList.add("em-leque");
  nome.setAttribute("transform", nome.dataset.leque);
  const caixa = nome.getBoundingClientRect();
  const cabe = nome.dataset.espaco * escala >= nome.dataset.altura * letra && contem(area, caixa);
  nome.classList.toggle("em-leque", cabe);
  return cabe ? caixa : null;
}

export function ajustarNomes(svg) {
  const camada = svg.querySelector(".nomes");
  const area = svg.getBoundingClientRect();
  if (!camada || !area.width) return;
  const escala = svg.getScreenCTM().a;
  const dePerto = escala >= ESCALA_PARA_LER_NUMEROS;
  const letra = LETRA_EM_PIXELS * aumentoDaLetra(escala);
  svg.classList.toggle("de-perto", dePerto);
  camada.setAttribute("font-size", letra / escala);
  const ocupados = [...svg.querySelectorAll(".corpo, .marca")].map((forma) => forma.getBoundingClientRect());
  const ocupar = (nome, caixa) => {
    nome.setAttribute("visibility", caixa ? "visible" : "hidden");
    if (caixa) ocupados.push(caixa);
  };
  const semLeque = [];
  for (const nome of camada.querySelectorAll(".nome-de-indicador")) {
    const caixa = abrirEmLeque(nome, area, escala, letra);
    ocupar(nome, caixa);
    if (!caixa && dePerto) semLeque.push(nome);
  }
  for (const nome of [...camada.querySelectorAll(".nome-de-linha, .nome-de-objetivo"), ...semLeque]) {
    ocupar(nome, acharLugar(nome, area, ocupados, escala));
  }
}

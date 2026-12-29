import { ajustarNomes, contem } from "./arvore.js";

const MENOR_MEIO_LADO = 100;
const MAIOR_AFASTAMENTO = 2;
const PASSO_DA_APROXIMACAO = 1.3;
const FORCA_DA_RODA = 0.002;
const ARRASTE_MINIMO_EM_PIXELS = 5;

export function navegar(svg, { noDe, abrir, voltar }) {
  const ponteiros = new Map();
  let meioLadoDeTudo = 0;
  let vistaEscolhida = null;
  let arrastou = false;

  const vista = () => vistaEscolhida ?? { x: 0, y: 0, meio: meioLadoDeTudo };
  const itemDe = (chave) => svg.querySelector(`[data-item="${chave}"]`);
  const noPlano = (x, y) => new DOMPoint(x, y).matrixTransform(svg.getScreenCTM().inverse());

  function aplicar() {
    const { x, y, meio } = vista();
    svg.setAttribute("viewBox", `${x - meio} ${y - meio} ${2 * meio} ${2 * meio}`);
    ajustarNomes(svg);
  }

  function verTudo() {
    vistaEscolhida = null;
    aplicar();
  }

  function aproximar(fator, ponto = vista()) {
    const { x, y, meio } = vista();
    const novo = Math.min(Math.max(meio / fator, MENOR_MEIO_LADO), meioLadoDeTudo * MAIOR_AFASTAMENTO);
    const razao = novo / meio;
    vistaEscolhida = { x: ponto.x + (x - ponto.x) * razao, y: ponto.y + (y - ponto.y) * razao, meio: novo };
    aplicar();
  }

  function arrastar(horizontal, vertical) {
    const { x, y, meio } = vista();
    const escala = svg.getScreenCTM().a;
    vistaEscolhida = { x: x - horizontal / escala, y: y - vertical / escala, meio };
    aplicar();
  }

  function revelar(chave) {
    const item = itemDe(chave);
    if (!contem(svg.getBoundingClientRect(), item.querySelector(".corpo").getBoundingClientRect())) {
      const { e, f } = item.transform.baseVal[0].matrix;
      vistaEscolhida = { x: e, y: f, meio: vista().meio };
      aplicar();
    }
    item.scrollIntoView({ block: "nearest" });
  }

  function redesenhar(desenhar, itens) {
    const chaveNoTab = svg.querySelector('[tabindex="0"]')?.dataset.item;
    const tinhaFoco = svg.contains(document.activeElement);
    meioLadoDeTudo = desenhar(svg, itens);
    aplicar();
    const item = itemDe(chaveNoTab) ?? itemDe(itens[0].chave);
    item.setAttribute("tabindex", 0);
    if (tinhaFoco) item.focus({ preventScroll: true });
  }

  function gesto() {
    const pontos = [...ponteiros.values()];
    const media = (valores) => valores.reduce((soma, valor) => soma + valor, 0) / valores.length;
    const x = media(pontos.map((ponto) => ponto.x));
    const y = media(pontos.map((ponto) => ponto.y));
    return { x, y, abertura: media(pontos.map((ponto) => Math.hypot(ponto.x - x, ponto.y - y))) };
  }

  function soltar(evento) {
    ponteiros.delete(evento.pointerId);
  }

  svg.addEventListener("pointerdown", (evento) => {
    if (evento.button !== 0) return;
    if (evento.isPrimary) {
      ponteiros.clear();
      arrastou = false;
    }
    ponteiros.set(evento.pointerId, { x: evento.clientX, y: evento.clientY });
  });

  window.addEventListener("pointermove", (evento) => {
    const ponteiro = ponteiros.get(evento.pointerId);
    if (!ponteiro) return;
    const distancia = Math.hypot(evento.clientX - ponteiro.x, evento.clientY - ponteiro.y);
    arrastou ||= ponteiros.size > 1 || distancia > ARRASTE_MINIMO_EM_PIXELS;
    if (!arrastou) return;
    const antes = gesto();
    ponteiro.x = evento.clientX;
    ponteiro.y = evento.clientY;
    const depois = gesto();
    arrastar(depois.x - antes.x, depois.y - antes.y);
    if (antes.abertura) aproximar(depois.abertura / antes.abertura, noPlano(depois.x, depois.y));
  });
  window.addEventListener("pointerup", soltar);
  window.addEventListener("pointercancel", soltar);

  svg.addEventListener(
    "click",
    (evento) => {
      if (arrastou) evento.stopImmediatePropagation();
    },
    { capture: true },
  );

  svg.addEventListener(
    "wheel",
    (evento) => {
      evento.preventDefault();
      aproximar(Math.exp(-evento.deltaY * FORCA_DA_RODA), noPlano(evento.clientX, evento.clientY));
    },
    { passive: false },
  );

  document.getElementById("aproximar").addEventListener("click", () => aproximar(PASSO_DA_APROXIMACAO));
  document.getElementById("afastar").addEventListener("click", () => aproximar(1 / PASSO_DA_APROXIMACAO));
  document.getElementById("ver-tudo").addEventListener("click", verTudo);

  svg.addEventListener("focusin", (evento) => {
    if (!evento.target.dataset.item) return;
    for (const item of svg.querySelectorAll('[tabindex="0"]')) item.setAttribute("tabindex", -1);
    evento.target.setAttribute("tabindex", 0);
  });

  svg.addEventListener("keyup", (evento) => {
    if (evento.key === "Tab" && evento.target.dataset.item) revelar(evento.target.dataset.item);
  });

  svg.addEventListener("keydown", (evento) => {
    if (evento.ctrlKey || evento.metaKey || evento.altKey) return;
    const no = noDe(evento.target.dataset.item);
    if (!no) return;
    if (evento.key === "Enter") {
      abrir(no.chave);
      return;
    }
    const irmaos = no.acima?.abaixo ?? [];
    const posicao = irmaos.indexOf(no);
    const destinos = {
      ArrowRight: no.abaixo[0],
      ArrowLeft: no.acima,
      ArrowUp: irmaos[posicao - 1],
      ArrowDown: irmaos[posicao + 1],
    };
    if (!(evento.key in destinos)) return;
    evento.preventDefault();
    const destino = destinos[evento.key];
    if (!destino) return;
    itemDe(destino.chave).focus({ preventScroll: true });
    revelar(destino.chave);
  });

  document.addEventListener("keydown", (evento) => {
    if (evento.ctrlKey || evento.metaKey || !svg.getBoundingClientRect().width) return;
    if (evento.key === "+") aproximar(PASSO_DA_APROXIMACAO);
    else if (evento.key === "-") aproximar(1 / PASSO_DA_APROXIMACAO);
    else if (evento.key === "Escape") voltar();
  });

  return { redesenhar, revelar, verTudo };
}

import { comDescendentes, desenhar } from "./arvore.js";
import { ajustarNomes, contem, desenharNomes, espacoDosNomes } from "./nomes.js";

const MENOR_MEIO_LADO = 100;
const MAIOR_AFASTAMENTO = 2;
const PASSO_DA_APROXIMACAO = 1.3;
const FORCA_DA_RODA = 0.002;
const ARRASTE_MINIMO_EM_PIXELS = 5;
const DURACAO_DO_VOO = 450;
const MAIOR_ESCALA_DO_VOO = 2.6;
const MARGEM_EM_PIXELS = 24;
const MARGEM_DO_RAMO = 0.14;
const MENOR_LADO_COM_NOMES = 600;

const semMovimento = matchMedia("(prefers-reduced-motion: reduce)");

export function navegar(svg, painel, { noDe, abrir, voltar }) {
  const ponteiros = new Map();
  let raioDaArvore = 0;
  let vistaEscolhida = null;
  let voo = 0;
  let arrastou = false;

  const itemDe = (chave) => svg.querySelector(`[data-item="${chave}"]`);
  const noPlano = (x, y) => new DOMPoint(x, y).matrixTransform(svg.getScreenCTM().inverse());
  const menorLado = () => Math.min(svg.clientWidth, svg.clientHeight);

  function areaLivre() {
    const area = { left: 0, top: 0, right: svg.clientWidth, bottom: svg.clientHeight };
    if (painel.hidden) return area;
    if (painel.offsetLeft > 0) area.right = painel.offsetLeft;
    else area.bottom = painel.offsetTop;
    return area;
  }

  function vistaDe(centro, metade, margem, maiorEscala = Infinity) {
    const { right, bottom } = areaLivre();
    const escala = Math.min(
      Math.max(right / 2 - margem, right / 4) / metade.x,
      Math.max(bottom / 2 - margem, bottom / 4) / metade.y,
      maiorEscala,
    );
    return {
      x: centro.x + (svg.clientWidth - right) / 2 / escala,
      y: centro.y + (svg.clientHeight - bottom) / 2 / escala,
      meio: menorLado() / 2 / escala,
    };
  }

  function vistaDeTudo() {
    const { right, bottom } = areaLivre();
    const lado = Math.min(right, bottom);
    const margem = lado >= MENOR_LADO_COM_NOMES ? espacoDosNomes(lado) : MARGEM_EM_PIXELS;
    return vistaDe({ x: 0, y: 0 }, { x: raioDaArvore, y: raioDaArvore }, margem);
  }

  function vistaDoRamo(no) {
    if (!no.acima) return vistaDeTudo();
    const { right, bottom } = areaLivre();
    const ramo = comDescendentes(no);
    const limites = (eixo) => [
      Math.min(...ramo.map((item) => item[eixo] - item.raio)),
      Math.max(...ramo.map((item) => item[eixo] + item.raio)),
    ];
    const [esquerda, direita] = limites("x");
    const [topo, base] = limites("y");
    return vistaDe(
      { x: (esquerda + direita) / 2, y: (topo + base) / 2 },
      { x: (direita - esquerda) / 2, y: (base - topo) / 2 },
      Math.min(right, bottom) * MARGEM_DO_RAMO,
      MAIOR_ESCALA_DO_VOO,
    );
  }

  const vista = () => vistaEscolhida ?? vistaDeTudo();

  function aplicar() {
    if (!menorLado() || !raioDaArvore) return;
    const { x, y, meio } = vista();
    svg.setAttribute("viewBox", `${x - meio} ${y - meio} ${2 * meio} ${2 * meio}`);
    ajustarNomes(svg);
  }

  function mudarVista(nova) {
    cancelAnimationFrame(voo);
    vistaEscolhida = nova;
    aplicar();
  }

  function voar(partida, destino, aoChegar) {
    if (semMovimento.matches) {
      mudarVista(aoChegar);
      return;
    }
    cancelAnimationFrame(voo);
    const inicio = performance.now();
    const passo = (agora) => {
      const tempo = Math.min(Math.max((agora - inicio) / DURACAO_DO_VOO, 0), 1);
      const avanco = 1 - (1 - tempo) ** 3;
      const entre = (de, ate) => de + (ate - de) * avanco;
      vistaEscolhida =
        tempo === 1
          ? aoChegar
          : {
              x: entre(partida.x, destino.x),
              y: entre(partida.y, destino.y),
              meio: partida.meio * (destino.meio / partida.meio) ** avanco,
            };
      aplicar();
      if (tempo < 1) voo = requestAnimationFrame(passo);
    };
    passo(inicio);
  }

  function vistaAtual() {
    const { x, y, width } = svg.viewBox.baseVal;
    return { x: x + width / 2, y: y + width / 2, meio: width / 2 };
  }

  const verTudo = () => voar(vistaAtual(), vistaDeTudo(), null);

  function enquadrar(chave) {
    const destino = vistaDoRamo(noDe(chave));
    voar(vistaAtual(), destino, destino);
  }

  function aproximar(fator, ponto = vista()) {
    const { x, y, meio } = vista();
    const novo = Math.min(Math.max(meio / fator, MENOR_MEIO_LADO), vistaDeTudo().meio * MAIOR_AFASTAMENTO);
    const razao = novo / meio;
    mudarVista({ x: ponto.x + (x - ponto.x) * razao, y: ponto.y + (y - ponto.y) * razao, meio: novo });
  }

  function arrastar(horizontal, vertical) {
    const { x, y, meio } = vista();
    const escala = svg.getScreenCTM().a;
    mudarVista({ x: x - horizontal / escala, y: y - vertical / escala, meio });
  }

  function revelar(chave) {
    const caixa = itemDe(chave).querySelector(".corpo").getBoundingClientRect();
    if (contem(areaLivre(), caixa)) return;
    const { x, y } = noDe(chave);
    const { right, bottom } = areaLivre();
    const escala = svg.getScreenCTM().a;
    mudarVista({
      x: x + (svg.clientWidth - right) / 2 / escala,
      y: y + (svg.clientHeight - bottom) / 2 / escala,
      meio: vista().meio,
    });
  }

  function redesenhar(itens) {
    const chaveNoTab = svg.querySelector('[tabindex="0"]')?.dataset.item;
    const tinhaFoco = svg.contains(document.activeElement);
    raioDaArvore = desenhar(svg, itens, desenharNomes);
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

  return { aplicar, enquadrar, redesenhar, verTudo };
}

const SVG = "http://www.w3.org/2000/svg";
const NIVEIS = ["plano", "linha", "objetivo", "indicador", "metrica"];
const ITENS_ABAIXO = ["linhas", "objetivos", "indicadores", "metricas"];
const NIVEL_DA_METRICA = 4;
const RAIOS_DOS_ANEIS = [0, 80, 150, 225, 305];
const RAIOS_DOS_ITENS = [30, 20, 15, 13, 20];
const FOLGA_ENTRE_ITENS = 8;
const MARGEM = 40;
const CORES = 8;
const LETRA_DOS_NOMES_EM_PIXELS = 13;

export const emData = (data) => data.split("-").reverse().join("/");

export const periodo = (metrica) => `${emData(metrica.inicio)} a ${emData(metrica.fim)}`;

export function itensDoPlano(plano) {
  const visitar = (dado, nivel, acima, cor) => {
    const no = { chave: `${NIVEIS[nivel]}-${dado.id}`, nivel, dado, acima, cor };
    no.abaixo = (dado[ITENS_ABAIXO[nivel]] ?? []).map((filho, posicao) =>
      visitar(filho, nivel + 1, no, nivel === 0 ? posicao % CORES : cor),
    );
    return no;
  };
  const itens = [visitar(plano, 0, null, null)];
  for (const no of itens) itens.push(...no.abaixo);
  return itens;
}

function elemento(tipo, atributos, texto) {
  const criado = document.createElementNS(SVG, tipo);
  for (const [nome, valor] of Object.entries(atributos)) criado.setAttribute(nome, valor);
  if (texto !== undefined) criado.textContent = texto;
  return criado;
}

const fatias = (no) => Math.max(1, no.abaixo.reduce((soma, filho) => soma + fatias(filho), 0));

const temMetrica = (no) => no.nivel === NIVEL_DA_METRICA || no.abaixo.some(temMetrica);

function ampliacaoSemSobreposicao(itens) {
  const anguloPorFatia = (2 * Math.PI) / fatias(itens[0]);
  let ampliacao = 1;
  for (let nivel = 1; nivel <= NIVEL_DA_METRICA; nivel++) {
    const anel = itens.filter((no) => no.nivel === nivel);
    const espacoNecessario = 2 * RAIOS_DOS_ITENS[nivel] + FOLGA_ENTRE_ITENS;
    anel.forEach((no, posicao) => {
      const vizinho = anel[(posicao + 1) % anel.length];
      const angulo = ((fatias(no) + fatias(vizinho)) / 2) * anguloPorFatia;
      ampliacao = Math.max(ampliacao, espacoNecessario / (angulo * RAIOS_DOS_ANEIS[nivel]));
    });
  }
  return ampliacao;
}

function posicionar(itens) {
  const ampliacao = ampliacaoSemSobreposicao(itens);
  const distribuir = (no, inicio, fim) => {
    const angulo = (inicio + fim) / 2;
    const raio = RAIOS_DOS_ANEIS[no.nivel] * ampliacao;
    no.x = raio * Math.sin(angulo);
    no.y = -raio * Math.cos(angulo);
    let comeco = inicio;
    for (const filho of no.abaixo) {
      const termino = comeco + ((fim - inicio) * fatias(filho)) / fatias(no);
      distribuir(filho, comeco, termino);
      comeco = termino;
    }
  };
  distribuir(itens[0], 0, 2 * Math.PI);
  return RAIOS_DOS_ANEIS[NIVEL_DA_METRICA] * ampliacao + MARGEM;
}

function anuncio(no) {
  const { dado, nivel } = no;
  if (nivel === 0) return `Plano de ${dado.ano}`;
  if (nivel < NIVEL_DA_METRICA) return `${dado.nome}, ${NIVEIS[nivel]}`;
  const partes = [no.acima.dado.nome, `métrica de ${periodo(dado)}`];
  if (dado.progresso) partes.push(dado.progresso);
  if (dado.situacao === "atrasada") partes.push("atrasada");
  return partes.join(", ");
}

function desenharItem(no) {
  const raio = RAIOS_DOS_ITENS[no.nivel];
  const classes = [`nivel-${NIVEIS[no.nivel]}`];
  if (no.cor !== null) classes.push(`cor-${no.cor}`);
  if (!temMetrica(no)) classes.push("sem-metrica");
  if (no.dado.situacao === "atrasada") classes.push("atrasada");
  const grupo = elemento("g", {
    class: classes.join(" "),
    role: "treeitem",
    "data-item": no.chave,
    "aria-level": no.nivel + 1,
    "aria-label": anuncio(no),
    "aria-selected": false,
    tabindex: -1,
    transform: `translate(${no.x} ${no.y})`,
  });
  grupo.append(
    elemento("circle", { class: "destaque", r: raio + 7 }),
    elemento("circle", { class: "corpo", r: raio }),
  );
  if (no.nivel === 0) grupo.append(elemento("text", { class: "numero" }, no.dado.ano));
  if (no.dado.progresso) {
    const percentagem = Number.parseFloat(no.dado.progresso.replace(",", "."));
    grupo.append(
      elemento("circle", {
        class: "arco",
        r: raio,
        pathLength: 100,
        "stroke-dasharray": `${percentagem} 100`,
        transform: "rotate(-90)",
      }),
      elemento("text", { class: "numero" }, no.dado.progresso),
    );
  }
  if (no.dado.situacao === "atrasada") {
    const marca = elemento("g", { class: "marca", transform: `translate(${raio * 0.8} ${-raio * 0.8})` });
    marca.append(elemento("circle", { r: 8 }), elemento("text", {}, "!"));
    grupo.append(marca);
  }
  return grupo;
}

function desenharNome(no) {
  const peso = no.nivel === 1 && no.dado.peso ? ` ${no.dado.peso}` : "";
  const nome = elemento("text", { "data-alvo": no.chave, x: no.x }, no.dado.nome + peso);
  nome.dataset.base = no.y + RAIOS_DOS_ITENS[no.nivel];
  return nome;
}

export function desenhar(svg, itens) {
  const meioLado = posicionar(itens);
  const ligacoes = itens.slice(1).map((no) =>
    elemento("line", {
      class: `cor-${no.cor}`,
      "data-liga": no.chave,
      "data-acima": no.acima.chave,
      x1: no.acima.x,
      y1: no.acima.y,
      x2: no.x,
      y2: no.y,
    }),
  );
  const nomes = elemento("g", { class: "nomes", "aria-hidden": true });
  nomes.append(...itens.filter((no) => no.nivel > 0 && no.nivel < NIVEL_DA_METRICA).map(desenharNome));
  svg.replaceChildren(...ligacoes, ...itens.map(desenharItem), nomes);
  return meioLado;
}

const tocam = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;

export const contem = (area, caixa) =>
  caixa.left >= area.left &&
  caixa.right <= area.right &&
  caixa.top >= area.top &&
  caixa.bottom <= area.bottom;

export function ajustarNomes(svg) {
  const camada = svg.querySelector(".nomes");
  const area = svg.getBoundingClientRect();
  if (!camada || !area.width) return;
  const letra = LETRA_DOS_NOMES_EM_PIXELS / svg.getScreenCTM().a;
  camada.setAttribute("font-size", letra);
  const ocupados = [...svg.querySelectorAll(".corpo, .marca")].map((forma) => forma.getBoundingClientRect());
  for (const nome of camada.children) {
    nome.setAttribute("y", Number(nome.dataset.base) + letra);
    const caixa = nome.getBoundingClientRect();
    const cabe = contem(area, caixa) && !ocupados.some((ocupado) => tocam(ocupado, caixa));
    nome.setAttribute("visibility", cabe ? "visible" : "hidden");
    if (cabe) ocupados.push(caixa);
  }
}

export function destacar(svg, chave) {
  for (const item of svg.querySelectorAll("[data-item]")) {
    const escolhido = item.dataset.item === chave;
    item.classList.toggle("escolhido", escolhido);
    item.setAttribute("aria-selected", escolhido);
  }
}

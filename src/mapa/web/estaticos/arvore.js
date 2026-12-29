const SVG = "http://www.w3.org/2000/svg";
const NIVEIS = ["plano", "linha", "objetivo", "indicador", "metrica"];
const ITENS_ABAIXO = ["linhas", "objetivos", "indicadores", "metricas"];
const NIVEL_DO_INDICADOR = 3;
const NIVEL_DA_METRICA = 4;
const RAIOS_DOS_ANEIS = [0, 100, 180, 262, 310];
const RAIOS_DOS_ITENS = [46, 24, 13, 9, 13];
const DISTANCIA_DO_INDICADOR_A_METRICA = 48;
const FOLGA_ENTRE_ITENS = 6;
const FOLGA_DO_NOME = 9;
const INICIO_DOS_SETORES = 60;
const FRESTA_ENTRE_SETORES = 0.012;
const CORES = 8;

export const emData = (data) => data.split("-").reverse().join("/");

export const periodo = (metrica) => `${emData(metrica.inicio)} a ${emData(metrica.fim)}`;

export const emNumero = (percentagem) => Number.parseFloat(percentagem.replace(",", "."));

export function itensDoPlano(plano) {
  const visitar = (dado, nivel, acima, cor) => {
    const no = { chave: `${NIVEIS[nivel]}-${dado.id}`, nivel, dado, acima, cor, raio: RAIOS_DOS_ITENS[nivel] };
    no.abaixo = (dado[ITENS_ABAIXO[nivel]] ?? []).map((filho, posicao) =>
      visitar(filho, nivel + 1, no, nivel === 0 ? posicao % CORES : cor),
    );
    return no;
  };
  const itens = [visitar(plano, 0, null, null)];
  for (const no of itens) itens.push(...no.abaixo);
  return itens;
}

export const comDescendentes = (no) => [no, ...no.abaixo.flatMap(comDescendentes)];

export function elemento(tipo, atributos, texto) {
  const criado = document.createElementNS(SVG, tipo);
  for (const [nome, valor] of Object.entries(atributos)) criado.setAttribute(nome, valor);
  if (texto !== undefined) criado.textContent = texto;
  return criado;
}

const fatias = (no) => Math.max(1, no.abaixo.reduce((soma, filho) => soma + fatias(filho), 0));

const temMetrica = (no) => no.nivel === NIVEL_DA_METRICA || no.abaixo.some(temMetrica);

const noRaio = (raio, angulo) => ({ x: raio * Math.sin(angulo), y: -raio * Math.cos(angulo) });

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

function raiosDosAneis(itens) {
  const raios = RAIOS_DOS_ANEIS.map((raio) => raio * ampliacaoSemSobreposicao(itens));
  raios[NIVEL_DO_INDICADOR] = raios[NIVEL_DA_METRICA] - DISTANCIA_DO_INDICADOR_A_METRICA;
  return raios;
}

function posicionar(itens, raios) {
  const distribuir = (no, inicio, fim) => {
    no.angulo = (inicio + fim) / 2;
    no.abertura = fim - inicio;
    no.distancia = raios[no.nivel];
    Object.assign(no, noRaio(no.distancia, no.angulo));
    let comeco = inicio;
    for (const filho of no.abaixo) {
      const termino = comeco + (no.abertura * fatias(filho)) / fatias(no);
      distribuir(filho, comeco, termino);
      comeco = termino;
    }
  };
  distribuir(itens[0], 0, 2 * Math.PI);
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

function classesDoItem(no) {
  const classes = [`nivel-${NIVEIS[no.nivel]}`];
  if (no.cor !== null) classes.push(`cor-${no.cor}`);
  if (!temMetrica(no)) classes.push("sem-metrica");
  if (no.dado.situacao === "atrasada") classes.push("atrasada");
  if (no.dado.situacao === "alcançada") classes.push("alcancada");
  return classes.join(" ");
}

function numeroDoItem({ nivel, dado }) {
  if (nivel === 0) return dado.ano;
  return nivel === 1 ? dado.peso : dado.progresso;
}

function desenharItem(no) {
  const { raio, dado } = no;
  const grupo = elemento("g", {
    class: classesDoItem(no),
    role: "treeitem",
    "data-item": no.chave,
    "aria-level": no.nivel + 1,
    "aria-label": anuncio(no),
    "aria-selected": false,
    tabindex: -1,
    transform: `translate(${no.x} ${no.y})`,
  });
  grupo.append(
    elemento("circle", { class: "destaque", r: raio + 5 }),
    elemento("circle", { class: "corpo", r: raio }),
  );
  if (dado.progresso) {
    grupo.append(
      elemento("circle", {
        class: "arco",
        r: raio,
        pathLength: 100,
        "stroke-dasharray": `${emNumero(dado.progresso)} 100`,
        transform: "rotate(-90)",
      }),
    );
  }
  const numero = numeroDoItem(no);
  if (numero) grupo.append(elemento("text", { class: "numero" }, numero));
  if (dado.situacao === "atrasada") {
    const marca = elemento("g", { class: "marca", transform: `translate(${raio * 0.8} ${-raio * 0.8})` });
    marca.append(elemento("circle", { r: 6 }), elemento("text", {}, "!"));
    grupo.append(marca);
  }
  return grupo;
}

function desenharLigacao(no) {
  const { acima } = no;
  const meio = (no.distancia + acima.distancia) / 2;
  const saida = noRaio(meio, acima.nivel === 0 ? no.angulo : acima.angulo);
  const chegada = noRaio(meio, no.angulo);
  return elemento("path", {
    class: `ligacao cor-${no.cor}`,
    "data-liga": no.chave,
    "data-acima": acima.chave,
    d: `M${acima.x} ${acima.y}C${saida.x} ${saida.y} ${chegada.x} ${chegada.y} ${no.x} ${no.y}`,
  });
}

function desenharSetor(linha, raio) {
  if (linha.abertura > 2 * Math.PI - FRESTA_ENTRE_SETORES) {
    return elemento("circle", { class: `setor cor-${linha.cor}`, r: raio });
  }
  const inicio = linha.angulo - linha.abertura / 2 + FRESTA_ENTRE_SETORES;
  const fim = linha.angulo + linha.abertura / 2 - FRESTA_ENTRE_SETORES;
  const grande = Number(fim - inicio > Math.PI);
  const ponto = (distancia, angulo) => Object.values(noRaio(distancia, angulo)).join(" ");
  return elemento("path", {
    class: `setor cor-${linha.cor}`,
    d: [
      `M${ponto(INICIO_DOS_SETORES, inicio)}`,
      `L${ponto(raio, inicio)}`,
      `A${raio} ${raio} 0 ${grande} 1 ${ponto(raio, fim)}`,
      `L${ponto(INICIO_DOS_SETORES, fim)}`,
      `A${INICIO_DOS_SETORES} ${INICIO_DOS_SETORES} 0 ${grande} 0 ${ponto(INICIO_DOS_SETORES, inicio)}Z`,
    ].join(""),
  });
}

export function desenhar(svg, itens, desenharNomes) {
  const raios = raiosDosAneis(itens);
  posicionar(itens, raios);
  const borda = raios[NIVEL_DA_METRICA] + RAIOS_DOS_ITENS[NIVEL_DA_METRICA] + FOLGA_DO_NOME;
  svg.replaceChildren(
    ...itens.filter((no) => no.nivel === 1).map((linha) => desenharSetor(linha, borda)),
    ...raios.slice(1).map((raio) => elemento("circle", { class: "anel", r: raio })),
    ...itens.slice(1).map(desenharLigacao),
    ...itens.map(desenharItem),
    desenharNomes(itens, borda),
  );
  return borda;
}

export function destacar(svg, no) {
  svg.classList.toggle("com-escolha", Boolean(no?.acima));
  const proximos = new Set(no ? comDescendentes(no).map(({ chave }) => chave) : []);
  for (let acima = no?.acima; acima; acima = acima.acima) proximos.add(acima.chave);
  for (const desenhado of svg.querySelectorAll("[data-item], [data-liga], [data-alvo]")) {
    const { item, liga, alvo } = desenhado.dataset;
    desenhado.classList.toggle("distante", !proximos.has(item ?? liga ?? alvo));
  }
  for (const item of svg.querySelectorAll("[data-item]")) {
    const escolhido = item.dataset.item === no?.chave;
    item.classList.toggle("escolhido", escolhido);
    item.setAttribute("aria-selected", escolhido);
  }
}

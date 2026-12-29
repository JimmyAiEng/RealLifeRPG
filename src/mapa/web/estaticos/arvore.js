const SVG = "http://www.w3.org/2000/svg";
const NIVEIS = ["plano", "linha", "objetivo", "indicador", "metrica"];
const ITENS_ABAIXO = ["linhas", "objetivos", "indicadores", "metricas"];
const NIVEL_DO_OBJETIVO = 2;
const NIVEL_DA_METRICA = 4;
const RAIOS_DOS_ANEIS = [0, 100, 180, 262, 310];
const RAIOS_DOS_ITENS = [46, 24, 13, 9, 13];
const RAIO_DO_INTERMEDIARIO = 10;
const DISTANCIA_ENTRE_INTERMEDIARIOS = 80;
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
    const etapa = acima?.nivel === nivel ? acima.etapa + 1 : 0;
    const no = {
      chave: `${NIVEIS[nivel]}-${dado.id}`,
      nivel,
      etapa,
      profundidade: acima ? acima.profundidade + 1 : 1,
      dado,
      acima,
      cor,
      raio: etapa ? RAIO_DO_INTERMEDIARIO : RAIOS_DOS_ITENS[nivel],
    };
    no.abaixo = [
      ...(dado[ITENS_ABAIXO[nivel]] ?? []).map((filho, posicao) =>
        visitar(filho, nivel + 1, no, nivel === 0 ? posicao % CORES : cor),
      ),
      ...(dado.intermediarios ?? []).map((intermediario) => visitar(intermediario, nivel, no, cor)),
    ];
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

function repartirAngulos(no, inicio, fim) {
  no.angulo = (inicio + fim) / 2;
  no.abertura = fim - inicio;
  let comeco = inicio;
  for (const filho of no.abaixo) {
    const termino = comeco + (no.abertura * fatias(filho)) / fatias(no);
    repartirAngulos(filho, comeco, termino);
    comeco = termino;
  }
}

function ampliacaoSemSobreposicao(itens, raios) {
  let ampliacao = 1;
  raios.forEach((raio, anel) => {
    if (anel === 0) return;
    const vizinhos = itens.filter((no) => no.anel === anel).sort((um, outro) => um.angulo - outro.angulo);
    vizinhos.forEach((no, posicao) => {
      const seguinte = vizinhos[posicao + 1];
      const angulo = seguinte ? seguinte.angulo - no.angulo : vizinhos[0].angulo + 2 * Math.PI - no.angulo;
      ampliacao = Math.max(ampliacao, (2 * no.raio + FOLGA_ENTRE_ITENS) / (angulo * raio));
    });
  });
  return ampliacao;
}

function raiosDosAneis(itens, maiorEtapa) {
  const intermediarios = Array.from(
    { length: maiorEtapa },
    (_, posicao) => RAIOS_DOS_ANEIS[NIVEL_DO_OBJETIVO] + (posicao + 1) * DISTANCIA_ENTRE_INTERMEDIARIOS,
  );
  const deFora = RAIOS_DOS_ANEIS.slice(NIVEL_DO_OBJETIVO + 1).map(
    (raio) => raio + maiorEtapa * DISTANCIA_ENTRE_INTERMEDIARIOS,
  );
  const raios = [...RAIOS_DOS_ANEIS.slice(0, NIVEL_DO_OBJETIVO + 1), ...intermediarios, ...deFora];
  const ampliacao = ampliacaoSemSobreposicao(itens, raios);
  const ampliados = raios.map((raio) => raio * ampliacao);
  ampliados[ampliados.length - 2] = ampliados.at(-1) - DISTANCIA_DO_INDICADOR_A_METRICA;
  return ampliados;
}

function posicionar(itens) {
  const maiorEtapa = Math.max(...itens.map((no) => no.etapa));
  for (const no of itens) {
    no.anel = no.nivel > NIVEL_DO_OBJETIVO ? no.nivel + maiorEtapa : no.nivel + no.etapa;
  }
  repartirAngulos(itens[0], 0, 2 * Math.PI);
  const raios = raiosDosAneis(itens, maiorEtapa);
  for (const no of itens) {
    no.distancia = raios[no.anel];
    Object.assign(no, noRaio(no.distancia, no.angulo));
  }
  return raios;
}

function anuncio(no) {
  const { dado, nivel } = no;
  if (nivel === 0) return `Plano de ${dado.ano}`;
  if (no.etapa) return `${dado.nome}, objetivo intermediário`;
  if (nivel < NIVEL_DA_METRICA) return `${dado.nome}, ${NIVEIS[nivel]}`;
  const partes = [no.acima.dado.nome, `métrica de ${periodo(dado)}`];
  if (dado.progresso) partes.push(dado.progresso);
  if (dado.situacao === "atrasada") partes.push("atrasada");
  return partes.join(", ");
}

function classesDoItem(no) {
  const classes = [`nivel-${NIVEIS[no.nivel]}`];
  if (no.cor !== null) classes.push(`cor-${no.cor}`);
  if (no.etapa) classes.push("intermediario");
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
    "aria-level": no.profundidade,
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

function desenharLigacao(no, raios) {
  const { acima } = no;
  const anelSeguinte = raios[acima.anel + 1];
  const curva = noRaio(anelSeguinte, no.angulo);
  const meio = (anelSeguinte + acima.distancia) / 2;
  const saida = noRaio(meio, acima.nivel === 0 ? no.angulo : acima.angulo);
  const chegada = noRaio(meio, no.angulo);
  return elemento("path", {
    class: `ligacao cor-${no.cor}`,
    "data-liga": no.chave,
    "data-acima": acima.chave,
    d: `M${acima.x} ${acima.y}C${saida.x} ${saida.y} ${chegada.x} ${chegada.y} ${curva.x} ${curva.y}L${no.x} ${no.y}`,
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
  const raios = posicionar(itens);
  const borda = raios.at(-1) + RAIOS_DOS_ITENS[NIVEL_DA_METRICA] + FOLGA_DO_NOME;
  svg.replaceChildren(
    ...itens.filter((no) => no.nivel === 1).map((linha) => desenharSetor(linha, borda)),
    ...raios.slice(1).map((raio) => elemento("circle", { class: "anel", r: raio })),
    ...itens.slice(1).map((no) => desenharLigacao(no, raios)),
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

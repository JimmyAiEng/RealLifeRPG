import { emData, emNumero, periodo } from "./arvore.js";

function elemento(tipo, filhos = [], atributos = {}) {
  const criado = document.createElement(tipo);
  for (const [nome, valor] of Object.entries(atributos)) criado.setAttribute(nome, valor);
  criado.append(...[filhos].flat());
  return criado;
}

const lista = (itens, classe) => elemento("ul", itens.map((item) => elemento("li", item)), { class: classe });

function botao(texto, destino, escolher) {
  const criado = elemento("button", texto, { type: "button", "data-destino": destino });
  criado.addEventListener("click", () => escolher(destino));
  return criado;
}

function substituir(painel, partes) {
  const emFoco = painel.contains(document.activeElement) ? document.activeElement.dataset.destino : null;
  painel.replaceChildren(...partes);
  if (emFoco) painel.querySelector(`[data-destino="${emFoco}"]`)?.focus({ preventScroll: true });
}

const comVirgula = (valor) => valor.replace(".", ",");

const comUnidade = (valor, unidade) => (unidade ? `${comVirgula(valor)} ${unidade}` : comVirgula(valor));

const comInicialMaiuscula = (texto) => texto.charAt(0).toUpperCase() + texto.slice(1);

const todasAsFaltas = (no) => [...no.dado.falta, ...no.abaixo.flatMap(todasAsFaltas)];

const fato = (rotulo, valor, complemento = "") =>
  elemento("p", [`${rotulo} `, elemento("strong", valor), complemento]);

const fatos = (itens) => elemento("div", itens, { class: "fatos" });

const barra = (progresso) =>
  elemento("progress", [], { max: 100, value: emNumero(progresso), "aria-label": "Progresso" });

const grupoDoAndamento = (rotulo, { conquistado, peso }) => fato(rotulo, `${conquistado} de ${peso}`);

function atrasos(andamento, escolher) {
  if (!andamento.atrasos.length) return elemento("p", "Nenhum atraso.");
  return lista(
    andamento.atrasos.map((atraso) =>
      botao(
        [elemento("strong", atraso.nome), ` até ${emData(atraso.fim)} ${atraso.progresso}`],
        `metrica-${atraso.metrica}`,
        escolher,
      ),
    ),
    "atrasos",
  );
}

function semAndamento(plano) {
  if (plano.estado === "encerrado") {
    return [elemento("p", "Este plano foi encerrado sem ser concluído e não tem andamento.")];
  }
  if (!plano.falta.length) return [];
  return [elemento("h3", "O que falta"), lista(plano.falta)];
}

export function mostrarResumo(painel, plano, escolher) {
  const { andamento } = plano;
  const corpo = andamento
    ? [
        fatos([
          grupoDoAndamento("Já encerrado", andamento.encerradas),
          grupoDoAndamento("Em andamento", andamento.em_andamento),
        ]),
        elemento("h3", "Atrasos"),
        atrasos(andamento, escolher),
      ]
    : semAndamento(plano);
  substituir(painel, [elemento("h2", `Plano de ${plano.ano}`), elemento("p", plano.estado, { class: "discreto" }), ...corpo]);
}

function caminho(no, escolher) {
  const acima = [];
  for (let atual = no.acima; atual.acima; atual = atual.acima) acima.unshift(atual);
  const partes = acima.flatMap((item) => [" › ", botao(item.dado.nome, item.chave, escolher)]);
  return elemento("nav", partes.slice(1), { "aria-label": "Caminho" });
}

function fatosDaMetrica({ dado, acima }) {
  const { unidade } = acima.dado;
  const alvo = fato("Alvo", comUnidade(dado.alvo, unidade));
  if (!dado.progresso) return [alvo];
  const atual = dado.atual === null ? "sem registro" : comUnidade(dado.atual, unidade);
  return [alvo, fato("Atual", atual), fato("Progresso", dado.progresso)];
}

function fatosDoItem(no) {
  const { dado, nivel } = no;
  const itens = nivel === 4 ? fatosDaMetrica(no) : [];
  if (dado.peso) itens.push(fato("Vale", dado.peso, " do ano"));
  if (dado.conquistado) itens.push(fato("Conquistado", dado.conquistado));
  return itens;
}

function situacaoDaMetrica(situacao) {
  const classe = situacao === "atrasada" ? "situacao atrasada" : "situacao";
  return elemento("p", comInicialMaiuscula(situacao), { class: classe });
}

function descricaoDoItem({ dado, nivel, etapa }) {
  if (nivel === 4) return dado.situacao ? [situacaoDaMetrica(dado.situacao)] : [];
  const descricao = elemento("p", dado.descricao);
  if (etapa) return [elemento("p", "Objetivo intermediário", { class: "discreto" }), descricao];
  if (nivel !== 3) return [descricao];
  const tipo =
    dado.tipo === "medida" ? `Medida em ${dado.unidade}, ${dado.direcao} é melhor` : "Contagem";
  return [descricao, elemento("p", tipo, { class: "discreto" })];
}

function metricasDoIndicador(no, escolher) {
  return [
    elemento("h3", "Métricas"),
    lista(
      no.abaixo.map(({ chave, dado }) =>
        botao([periodo(dado), dado.progresso, dado.situacao].filter(Boolean).join(" "), chave, escolher),
      ),
    ),
  ];
}

function registrosDoIndicador(registros, unidade) {
  const corpo = registros.length
    ? lista(
        registros.map(({ data, valor, texto }) => [
          elemento("span", emData(data), { class: "discreto" }),
          " ",
          elemento("span", comUnidade(valor, unidade), { class: "valor" }),
          " ",
          elemento("span", texto, { class: "texto" }),
        ]),
        "registros",
      )
    : elemento("p", "Nenhum registro ainda.");
  return [elemento("h3", "Registros"), corpo];
}

export function mostrarItem(painel, no, registros, escolher) {
  const { dado, nivel } = no;
  const numeros = fatosDoItem(no);
  const faltas = todasAsFaltas(no);
  const partes = [
    caminho(no, escolher),
    elemento("h2", nivel === 4 ? periodo(dado) : dado.nome),
    ...descricaoDoItem(no),
  ];
  if (dado.progresso) partes.push(barra(dado.progresso));
  if (numeros.length) partes.push(fatos(numeros));
  if (faltas.length) partes.push(elemento("h3", "O que falta"), lista(faltas));
  if (nivel === 3) partes.push(...metricasDoIndicador(no, escolher));
  if (registros) partes.push(...registrosDoIndicador(registros, dado.unidade));
  substituir(painel, partes);
}

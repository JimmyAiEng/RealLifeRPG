import { emData, periodo } from "./arvore.js";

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

function grupoDoAndamento(rotulo, { conquistado, peso }) {
  return elemento("p", [`${rotulo} `, elemento("strong", `${conquistado} de ${peso}`)]);
}

function atrasos(andamento, escolher) {
  if (!andamento.atrasos.length) return elemento("p", "Nenhum atraso.");
  return lista(
    andamento.atrasos.map((atraso) =>
      botao(`${atraso.nome} até ${emData(atraso.fim)} ${atraso.progresso}`, `metrica-${atraso.metrica}`, escolher),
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
        grupoDoAndamento("Já encerrado", andamento.encerradas),
        grupoDoAndamento("Em andamento", andamento.em_andamento),
        elemento("h3", "Atrasos"),
        atrasos(andamento, escolher),
      ]
    : semAndamento(plano);
  substituir(painel, [elemento("h2", `Plano de ${plano.ano}`), elemento("p", plano.estado), ...corpo]);
}

function caminho(no, escolher) {
  const acima = [];
  for (let atual = no.acima; atual.acima; atual = atual.acima) acima.unshift(atual);
  const partes = acima.flatMap((item) => [" › ", botao(item.dado.nome, item.chave, escolher)]);
  return elemento("nav", partes.slice(1), { "aria-label": "Caminho" });
}

function dadosDaMetrica({ dado, acima }) {
  const { unidade } = acima.dado;
  const linhas = [];
  if (dado.situacao) linhas.push(comInicialMaiuscula(dado.situacao));
  linhas.push(`Alvo ${comUnidade(dado.alvo, unidade)}`);
  if (dado.progresso) {
    const atual = dado.atual === null ? "sem registro" : comUnidade(dado.atual, unidade);
    linhas.push(`Atual ${atual}`, `Progresso ${dado.progresso}`);
  }
  return linhas;
}

function descricaoDoItem(no) {
  const { dado, nivel } = no;
  if (nivel === 4) return dadosDaMetrica(no);
  if (nivel !== 3) return [dado.descricao];
  const tipo =
    dado.tipo === "medida" ? `Medida em ${dado.unidade}, ${dado.direcao} é melhor` : "Contagem";
  return [dado.descricao, tipo];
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
          elemento("span", emData(data)),
          " ",
          elemento("span", comUnidade(valor, unidade)),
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
  const linhas = descricaoDoItem(no);
  if (dado.peso) linhas.push(`Vale ${dado.peso} do ano`);
  if (dado.conquistado) linhas.push(`Conquistado ${dado.conquistado}`);
  const faltas = todasAsFaltas(no);
  const partes = [
    caminho(no, escolher),
    elemento("h2", nivel === 4 ? periodo(dado) : dado.nome),
    ...linhas.map((linha) => elemento("p", linha)),
  ];
  if (faltas.length) partes.push(elemento("h3", "O que falta"), lista(faltas));
  if (nivel === 3) partes.push(...metricasDoIndicador(no, escolher));
  if (registros) partes.push(...registrosDoIndicador(registros, dado.unidade));
  substituir(painel, partes);
}

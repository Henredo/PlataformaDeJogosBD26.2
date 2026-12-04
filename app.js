const gameList = document.querySelector("#game-list");
const searchInput = document.querySelector("#search");
const categoryFilter = document.querySelector("#category-filter");
const sortSelect = document.querySelector("#sort-games");
const dialog = document.querySelector("#game-dialog");
const form = document.querySelector("#game-form");
const entityDialog = document.querySelector("#entity-dialog");
const entityForm = document.querySelector("#entity-form");
const entityType = document.querySelector("#entity-type");
const feedback = document.querySelector("#feedback");
const queryType = document.querySelector("#query-type");
const queryParameter = document.querySelector("#query-parameter");
const queryParameterLabel = document.querySelector("#query-parameter-label");
const queryForm = document.querySelector("#query-form");
const queryRelationFields = document.querySelector("#query-relation-fields");
const queryRelationA = document.querySelector("#query-relation-a");
const queryRelationB = document.querySelector("#query-relation-b");
const queryJoinType = document.querySelector("#query-join-type");
const queryHelp = document.querySelector("#query-help");
const queryResults = document.querySelector("#query-results");
let games = [];
const manageDialog = document.querySelector("#manage-dialog");
const manageType = document.querySelector("#manage-type");
const manageList = document.querySelector("#manage-list");
const manageFeedback = document.querySelector("#manage-feedback");

const entityConfig = {
  publishers: { id: "id_publicadora", name: "nome", label: "Publicadora", extra: ["pais", "site"] },
  franchises: { id: "id_franquia", name: "nome", label: "Franquia", extra: [] },
  developers: { id: "id_desenvolvedora", name: "nome", label: "Desenvolvedora", extra: ["pais", "site"] },
  categories: { id: "id_categoria", name: "nome_categoria", label: "Categoria", extra: ["descricao"] },
};
const regionalDialog = document.querySelector("#regional-dialog");
const regionalForm = document.querySelector("#regional-dialog-form");
const regionalList = document.querySelector("#regional-list");
const regionalFeedback = document.querySelector("#regional-feedback");
const regionalCountry = document.querySelector("#regional-country");
const regionalCurrency = document.querySelector("#regional-currency");
const regionalPrice = document.querySelector("#regional-price");
const regionalCancel = document.querySelector("#regional-cancel-edit");
let regionalGame = null;

const entityCache = { publishers: [], franchises: [], developers: [], categories: [] };

const relationTables = [
  ["jogo", "Jogos"],
  ["publicadora", "Publicadoras"],
  ["franquia", "Franquias"],
  ["desenvolvedora", "Desenvolvedoras"],
  ["categoria", "Categorias"],
  ["preco_regional", "Preços regionais"],
  ["jogo_categoria", "Relação jogo-categoria"],
  ["jogo_desenvolvedora", "Relação jogo-desenvolvedora"],
  ["auditoria_jogos", "Auditoria"],
];
const relatedTables = {
  jogo: ["publicadora", "franquia", "preco_regional", "jogo_categoria", "jogo_desenvolvedora"],
  publicadora: ["jogo"],
  franquia: ["jogo"],
  desenvolvedora: ["jogo_desenvolvedora"],
  categoria: ["jogo_categoria"],
  preco_regional: ["jogo"],
  jogo_categoria: ["jogo", "categoria"],
  jogo_desenvolvedora: ["jogo", "desenvolvedora"],
  auditoria_jogos: [],
};

const queryParameters = {
  search: ["Trecho do título", "Ex.: hollow knight"],
  "price-range": ["Preço mínimo,máximo", "Ex.: 10,100"],
  "games-with-regional-price": ["Moeda regional", "Ex.: BRL"],
  "some-regional": ["Moeda para comparar", "Ex.: BRL"],
  "all-regional": ["Moeda para comparar", "Ex.: BRL"],
  "function-search": ["Trecho do título (opcional)", "Deixe vazio para listar todos"],
  "function-publisher-count": ["ID da publicadora", "Ex.: 1"],
};

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: { "Content-Type": "application/json", ...options.headers },
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.erro || "Não foi possível concluir a operação.");
  return result;
}

function mostrarFeedback(texto = "", erro = false) {
  feedback.textContent = texto;
  feedback.classList.toggle("error", erro);
}

function selecionarValores(select) {
  return Array.from(select.selectedOptions, (option) => option.value);
}

function adicionarOpcao(select, id, label) {
  const option = document.createElement("option");
  option.value = id;
  option.textContent = label;
  select.append(option);
}

async function carregarOpcoes() {
  const [categories, publishers, developers, franchises] = await Promise.all([
    api("/api/categories"),
    api("/api/publishers"),
    api("/api/developers"),
    api("/api/franchises"),
  ]);
  Object.assign(entityCache, { categories, publishers, developers, franchises });
  const categoriaSelecionada = categoryFilter.value;
  categoryFilter.replaceChildren(new Option("Todas as categorias", ""));
  document.querySelector("#categories").replaceChildren();
  document.querySelector("#publisher").replaceChildren(new Option("Selecione uma publicadora", ""));
  document.querySelector("#developers").replaceChildren();
  document.querySelector("#franchise").replaceChildren(new Option("Jogo independente", ""));
  for (const item of categories) {
    adicionarOpcao(categoryFilter, item.id_categoria, item.nome_categoria);
    adicionarOpcao(document.querySelector("#categories"), item.id_categoria, item.nome_categoria);
  }
  categoryFilter.value = categoriaSelecionada;
  for (const item of publishers) adicionarOpcao(document.querySelector("#publisher"), item.id_publicadora, item.nome);
  for (const item of developers) adicionarOpcao(document.querySelector("#developers"), item.id_desenvolvedora, item.nome);
  for (const item of franchises) adicionarOpcao(document.querySelector("#franchise"), item.id_franquia, item.nome);
}

async function carregarMetricas() {
  const metrics = await api("/api/metrics");
  document.querySelector("#total-games").textContent = metrics.total_jogos;
  document.querySelector("#average-price").textContent = Number(metrics.preco_medio).toLocaleString("pt-BR", {
    style: "currency", currency: "BRL",
  });
  document.querySelector("#total-publishers").textContent = metrics.total_publicadoras;
}

function criarTag(texto) {
  const tag = document.createElement("span");
  tag.className = "tag";
  tag.textContent = texto;
  return tag;
}

function criarCartao(game, index) {
  const card = document.createElement("article");
  card.className = "game-card";
  const cover = document.createElement("div");
  cover.className = `cover-art cover-${index % 6}`;
  const initial = document.createElement("span");
  initial.className = "cover-initial";
  initial.textContent = (game.titulo || "?").trim().charAt(0).toUpperCase();
  const coverLabel = document.createElement("span");
  coverLabel.className = "cover-label";
  coverLabel.textContent = game.categorias?.split(",")[0] || "Em destaque";
  cover.append(initial, coverLabel);

  const body = document.createElement("div");
  body.className = "card-body";
  const top = document.createElement("div");
  top.className = "card-top";
  const title = document.createElement("h3");
  title.className = "game-title";
  title.textContent = game.titulo;
  const price = document.createElement("span");
  price.className = "price";
  price.textContent = Number(game.preco).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
  top.append(title, price);

  const meta = document.createElement("p");
  meta.className = "game-meta";
  meta.textContent = `${game.publicadora} · ${new Date(`${game.data_lancamento}T12:00:00`).toLocaleDateString("pt-BR")}`;
  const description = document.createElement("p");
  description.className = "game-description";
  description.textContent = game.descricao || "Descrição não informada.";
  const tags = document.createElement("div");
  tags.className = "tags";
  for (const value of (game.categorias || "").split(", ").filter(Boolean).slice(0, 3)) {
    tags.append(criarTag(value));
  }

  const footer = document.createElement("div");
  footer.className = "card-footer";
  const developer = document.createElement("span");
  developer.className = "card-developer";
  developer.textContent = game.desenvolvedoras || game.franquia || "Jogo independente";
  const actions = document.createElement("div");
  actions.className = "card-actions";
  const edit = document.createElement("button");
  edit.type = "button";
  edit.textContent = "Editar";
  edit.addEventListener("click", () => editarJogo(game.id_jogo));
  const remove = document.createElement("button");
  remove.type = "button";
  remove.textContent = "Excluir";
  remove.addEventListener("click", () => excluirJogo(game.id_jogo, game.titulo));
  const prices = document.createElement("button");
  prices.type = "button";
  prices.textContent = "Preços";
  prices.addEventListener("click", () => abrirPrecosRegionais(game));
  actions.append(prices, edit, remove);
  footer.append(developer, actions);
  body.append(top, meta, description, tags, footer);
  card.append(cover, body);
  return card;
}

function renderizarJogos() {
  gameList.replaceChildren(...games.map(criarCartao));
  document.querySelector("#empty-state").hidden = games.length > 0;
}

async function carregarJogos() {
  const query = new URLSearchParams();
  const termo = searchInput.value.trim();
  if (termo) query.set("busca", termo);
  if (categoryFilter.value) query.set("categoria", categoryFilter.value);
  query.set("ordem", sortSelect.value);
  try {
    games = await api(`/api/games?${query}`);
    renderizarJogos();
    mostrarFeedback(`${games.length} jogo(s) encontrado(s).`);
  } catch (error) {
    mostrarFeedback(error.message, true);
  }
}

function limparSelecao(select) {
  for (const option of select.options) option.selected = false;
}

function abrirNovoJogo() {
  form.reset();
  document.querySelector("#game-id").value = "";
  document.querySelector("#dialog-title").textContent = "Cadastrar jogo";
  document.querySelector("#form-error").textContent = "";
  limparSelecao(document.querySelector("#categories"));
  limparSelecao(document.querySelector("#developers"));
  dialog.showModal();
}

function atualizarCamposEntidade() {
  const tipo = entityType.value;
  document.querySelector("#entity-company-fields").hidden = !["publishers", "developers"].includes(tipo);
  document.querySelector("#entity-category-field").hidden = tipo !== "categories";
  document.querySelector("#entity-name").maxLength = {
    publishers: 100,
    franchises: 150,
    developers: 100,
    categories: 40,
  }[tipo];
}

function abrirNovoCadastro(tipo = "publishers", item = null) {
  const config = entityConfig[tipo];
  entityForm.reset();
  entityType.value = tipo;
  entityType.disabled = item !== null;
  document.querySelector("#entity-id").value = item ? item[config.id] : "";
  document.querySelector("#entity-dialog-title").textContent = item ? `Editar ${config.label.toLowerCase()}` : "Novo cadastro";
  document.querySelector("#entity-form-error").textContent = "";
  atualizarCamposEntidade();
  if (item) {
    document.querySelector("#entity-name").value = item[config.name] || "";
    document.querySelector("#entity-country").value = item.pais || "";
    document.querySelector("#entity-site").value = item.site || "";
    document.querySelector("#entity-description").value = item.descricao || "";
  }
  entityDialog.showModal();
}

function formatarMoeda(valor, moeda) {
  try {
    return Number(valor).toLocaleString("pt-BR", { style: "currency", currency: moeda });
  } catch (erro) {
    return `${moeda} ${Number(valor).toFixed(2)}`;
  }
}

function sairEdicaoRegional() {
  regionalForm.reset();
  regionalCountry.readOnly = false;
  regionalCancel.hidden = true;
}

async function carregarPrecosRegionais() {
  const precos = await api(`/api/games/${regionalGame.id_jogo}/regional-prices`);
  regionalList.replaceChildren();
  if (!precos.length) {
    const vazio = document.createElement("li");
    vazio.className = "manage-empty";
    vazio.textContent = "Nenhum preço regional cadastrado para este jogo.";
    regionalList.append(vazio);
    return;
  }
  for (const item of precos) {
    const linha = document.createElement("li");
    linha.className = "manage-item";
    const texto = document.createElement("div");
    const titulo = document.createElement("strong");
    titulo.textContent = formatarMoeda(item.preco, item.moeda);
    const detalhe = document.createElement("small");
    detalhe.textContent = `${item.pais} · ${item.moeda}`;
    texto.append(titulo, detalhe);
    const acoes = document.createElement("div");
    acoes.className = "card-actions";
    const editar = document.createElement("button");
    editar.type = "button";
    editar.textContent = "Editar";
    editar.addEventListener("click", () => {
      regionalCountry.value = item.pais;
      regionalCountry.readOnly = true;
      regionalCurrency.value = item.moeda;
      regionalPrice.value = item.preco;
      regionalCancel.hidden = false;
      regionalFeedback.textContent = "";
      regionalPrice.focus();
    });
    const excluir = document.createElement("button");
    excluir.type = "button";
    excluir.className = "danger";
    excluir.textContent = "Excluir";
    excluir.addEventListener("click", () => excluirPrecoRegional(item));
    acoes.append(editar, excluir);
    linha.append(texto, acoes);
    regionalList.append(linha);
  }
}

async function abrirPrecosRegionais(game) {
  regionalGame = game;
  regionalFeedback.textContent = "";
  sairEdicaoRegional();
  document.querySelector("#regional-dialog-title").textContent = game.titulo;
  document.querySelector("#regional-base-price").textContent =
    `Preço base: ${formatarMoeda(game.preco, "BRL")}`;
  regionalList.replaceChildren();
  regionalDialog.showModal();
  try {
    await carregarPrecosRegionais();
  } catch (error) {
    regionalFeedback.textContent = error.message;
  }
}

async function excluirPrecoRegional(item) {
  if (!window.confirm(`Excluir o preço de ${item.pais} (${item.moeda})?`)) return;
  regionalFeedback.textContent = "";
  try {
    await api(`/api/games/${regionalGame.id_jogo}/regional-prices/${item.pais}`, { method: "DELETE" });
    sairEdicaoRegional();
    await carregarPrecosRegionais();
  } catch (error) {
    regionalFeedback.textContent = error.message;
  }
}

function descricaoCadastro(tipo, item) {
  const config = entityConfig[tipo];
  const partes = config.extra.map((campo) => item[campo]).filter(Boolean);
  return partes.join(" · ");
}

function renderizarCadastros() {
  const tipo = manageType.value;
  const config = entityConfig[tipo];
  manageList.replaceChildren();
  const itens = entityCache[tipo];
  if (!itens.length) {
    const vazio = document.createElement("li");
    vazio.className = "manage-empty";
    vazio.textContent = "Nenhum cadastro encontrado.";
    manageList.append(vazio);
    return;
  }
  for (const item of itens) {
    const linha = document.createElement("li");
    linha.className = "manage-item";
    const texto = document.createElement("div");
    const nome = document.createElement("strong");
    nome.textContent = item[config.name];
    texto.append(nome);
    const detalhe = descricaoCadastro(tipo, item);
    if (detalhe) {
      const small = document.createElement("small");
      small.textContent = detalhe;
      texto.append(small);
    }
    const acoes = document.createElement("div");
    acoes.className = "card-actions";
    const editar = document.createElement("button");
    editar.type = "button";
    editar.textContent = "Editar";
    editar.addEventListener("click", () => abrirNovoCadastro(tipo, item));
    const excluir = document.createElement("button");
    excluir.type = "button";
    excluir.className = "danger";
    excluir.textContent = "Excluir";
    excluir.addEventListener("click", () => excluirCadastro(tipo, item));
    acoes.append(editar, excluir);
    linha.append(texto, acoes);
    manageList.append(linha);
  }
}

function abrirGerenciarCadastros() {
  manageFeedback.textContent = "";
  renderizarCadastros();
  manageDialog.showModal();
}

async function recarregarAposCadastro() {
  await carregarOpcoes();
  renderizarCadastros();
  await Promise.all([carregarJogos(), carregarMetricas()]);
}

async function excluirCadastro(tipo, item) {
  const config = entityConfig[tipo];
  if (!window.confirm(`Excluir ${config.label.toLowerCase()} "${item[config.name]}"?`)) return;
  manageFeedback.textContent = "";
  try {
    const result = await api(`/api/${tipo}/${item[config.id]}`, { method: "DELETE" });
    await recarregarAposCadastro();
    mostrarFeedback(result.mensagem);
  } catch (error) {
    manageFeedback.textContent = error.message;
  }
}

async function editarJogo(id) {
  try {
    const game = await api(`/api/games/${id}`);
    document.querySelector("#game-id").value = game.id_jogo;
    document.querySelector("#title").value = game.titulo;
    document.querySelector("#price").value = game.preco;
    document.querySelector("#release-date").value = game.data_lancamento;
    document.querySelector("#publisher").value = game.id_publicadora;
    document.querySelector("#franchise").value = game.id_franquia || "";
    document.querySelector("#rating").value = game.classificacao || "";
    document.querySelector("#description").value = game.descricao || "";
    for (const [selectId, selected] of [["categories", game.categorias], ["developers", game.desenvolvedoras]]) {
      const select = document.querySelector(`#${selectId}`);
      for (const option of select.options) option.selected = selected.includes(Number(option.value));
    }
    document.querySelector("#dialog-title").textContent = "Editar jogo";
    document.querySelector("#form-error").textContent = "";
    dialog.showModal();
  } catch (error) {
    mostrarFeedback(error.message, true);
  }
}

async function excluirJogo(id, titulo) {
  if (!window.confirm(`Excluir "${titulo}" do catálogo?`)) return;
  try {
    await api(`/api/games/${id}`, { method: "DELETE" });
    mostrarFeedback("Jogo removido do catálogo.");
    await Promise.all([carregarJogos(), carregarMetricas()]);
  } catch (error) {
    mostrarFeedback(error.message, true);
  }
}

function configurarParametroConsulta() {
  const configuracao = queryParameters[queryType.value];
  const customRelations = queryType.value === "custom-relations";
  queryParameterLabel.hidden = !configuracao;
  queryRelationFields.hidden = !customRelations;
  queryForm.classList.toggle("custom-relations", customRelations);
  queryParameter.required = Boolean(configuracao && queryType.value !== "function-search");
  if (configuracao) {
    queryParameterLabel.firstChild.textContent = `${configuracao[0]} `;
    queryParameter.placeholder = configuracao[1];
  } else {
    queryParameter.value = "";
  }
}

function atualizarOpcoesRelacao() {
  const principal = queryRelationA.value;
  const vizinhas = relatedTables[principal];
  for (const option of queryJoinType.options) {
    option.disabled = vizinhas.length === 0 && option.value !== "cross";
  }
  if (vizinhas.length === 0) queryJoinType.value = "cross";
  const opcoes = queryJoinType.value === "cross"
    ? relationTables.filter(([id]) => id !== principal).map(([id]) => id)
    : vizinhas;
  const atual = queryRelationB.value;
  queryRelationB.replaceChildren(...opcoes.map((id) => {
    const [value, label] = relationTables.find(([table]) => table === id);
    return new Option(label, value);
  }));
  queryRelationB.value = opcoes.includes(atual) ? atual : (opcoes[0] || "");
}

function formatarCelula(valor) {
  if (valor === null || valor === undefined || valor === "") return "—";
  if (typeof valor === "object") return JSON.stringify(valor);
  return String(valor);
}

function renderizarConsulta(resultado) {
  queryResults.replaceChildren();
  if (!resultado.linhas.length) {
    queryHelp.textContent = "Consulta concluída; nenhum registro corresponde aos parâmetros.";
    return;
  }
  const table = document.createElement("table");
  const head = document.createElement("thead");
  const headRow = document.createElement("tr");
  for (const coluna of resultado.colunas) {
    const cell = document.createElement("th");
    cell.scope = "col";
    cell.textContent = coluna.replaceAll("_", " ");
    headRow.append(cell);
  }
  head.append(headRow);
  const body = document.createElement("tbody");
  for (const linha of resultado.linhas) {
    const row = document.createElement("tr");
    for (const coluna of resultado.colunas) {
      const cell = document.createElement("td");
      cell.textContent = formatarCelula(linha[coluna]);
      row.append(cell);
    }
    body.append(row);
  }
  table.append(head, body);
  queryResults.append(table);
  queryHelp.textContent = `${resultado.linhas.length} registro(s) retornado(s). O resultado é limitado a 500 linhas.`;
}

async function executarConsulta() {
  const query = new URLSearchParams({ tipo: queryType.value });
  if (queryType.value === "custom-relations") {
    query.set("relacao_a", queryRelationA.value);
    query.set("relacao_b", queryRelationB.value);
    query.set("juncao", queryJoinType.value);
  } else if (!queryParameterLabel.hidden) {
    query.set("valor", queryParameter.value);
  }
  queryHelp.classList.remove("feedback", "error");
  queryHelp.textContent = "Executando consulta…";
  queryResults.replaceChildren();
  try {
    renderizarConsulta(await api(`/api/advanced/query?${query}`));
  } catch (error) {
    queryHelp.textContent = error.message;
    queryHelp.classList.add("feedback", "error");
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const id = document.querySelector("#game-id").value;
  const payload = {
    titulo: document.querySelector("#title").value,
    preco: document.querySelector("#price").value,
    data_lancamento: document.querySelector("#release-date").value,
    id_publicadora: document.querySelector("#publisher").value,
    id_franquia: document.querySelector("#franchise").value || null,
    classificacao: document.querySelector("#rating").value,
    descricao: document.querySelector("#description").value,
    categorias: selecionarValores(document.querySelector("#categories")),
    desenvolvedoras: selecionarValores(document.querySelector("#developers")),
  };
  try {
    await api(id ? `/api/games/${id}` : "/api/games", {
      method: id ? "PUT" : "POST",
      body: JSON.stringify(payload),
    });
    dialog.close();
    mostrarFeedback(id ? "Jogo atualizado." : "Jogo cadastrado.");
    await Promise.all([carregarJogos(), carregarMetricas()]);
  } catch (error) {
    document.querySelector("#form-error").textContent = error.message;
  }
});

document.querySelector("#new-game").addEventListener("click", abrirNovoJogo);
document.querySelector("#close-dialog").addEventListener("click", () => dialog.close());
document.querySelector("#cancel-dialog").addEventListener("click", () => dialog.close());
document.querySelector("#new-entity").addEventListener("click", abrirGerenciarCadastros);
document.querySelector("#close-manage-dialog").addEventListener("click", () => manageDialog.close());
document.querySelector("#close-regional-dialog").addEventListener("click", () => regionalDialog.close());
regionalCancel.addEventListener("click", sairEdicaoRegional);
regionalForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  regionalFeedback.textContent = "";
  const payload = {
    id_jogo: regionalGame.id_jogo,
    pais: regionalCountry.value,
    moeda: regionalCurrency.value,
    preco: regionalPrice.value,
  };
  try {
    await api("/api/advanced/regional-price", { method: "POST", body: JSON.stringify(payload) });
    sairEdicaoRegional();
    await carregarPrecosRegionais();
  } catch (error) {
    regionalFeedback.textContent = error.message;
  }
});
document.querySelector("#manage-new").addEventListener("click", () => abrirNovoCadastro(manageType.value));
manageType.addEventListener("change", () => {
  manageFeedback.textContent = "";
  renderizarCadastros();
});
document.querySelector("#close-entity-dialog").addEventListener("click", () => entityDialog.close());
document.querySelector("#cancel-entity-dialog").addEventListener("click", () => entityDialog.close());
entityType.addEventListener("change", atualizarCamposEntidade);
entityForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const tipo = entityType.value;
  const payload = { nome: document.querySelector("#entity-name").value };
  if (["publishers", "developers"].includes(tipo)) {
    payload.pais = document.querySelector("#entity-country").value;
    payload.site = document.querySelector("#entity-site").value;
  }
  if (tipo === "categories") {
    payload.descricao = document.querySelector("#entity-description").value;
  }
  const idEdicao = document.querySelector("#entity-id").value;
  try {
    const result = idEdicao
      ? await api(`/api/${tipo}/${idEdicao}`, { method: "PUT", body: JSON.stringify(payload) })
      : await api(`/api/${tipo}`, { method: "POST", body: JSON.stringify(payload) });
    entityDialog.close();
    entityForm.reset();
    manageType.value = tipo;
    await recarregarAposCadastro();
    mostrarFeedback(result.mensagem);
  } catch (error) {
    document.querySelector("#entity-form-error").textContent = error.message;
  }
});
categoryFilter.addEventListener("change", carregarJogos);
sortSelect.addEventListener("change", carregarJogos);
queryType.addEventListener("change", configurarParametroConsulta);
queryRelationA.addEventListener("change", atualizarOpcoesRelacao);
queryJoinType.addEventListener("change", atualizarOpcoesRelacao);
document.querySelector("#query-form").addEventListener("submit", (event) => {
  event.preventDefault();
  executarConsulta();
});
document.querySelector("#refresh-reports").addEventListener("click", async (event) => {
  event.currentTarget.disabled = true;
  queryHelp.classList.remove("feedback", "error");
  queryHelp.textContent = "Atualizando visões materializadas…";
  try {
    const result = await api("/api/advanced/refresh", { method: "POST" });
    queryHelp.textContent = result.mensagem;
  } catch (error) {
    queryHelp.textContent = error.message;
    queryHelp.classList.add("feedback", "error");
  } finally {
    event.currentTarget.disabled = false;
  }
});
document.querySelector("#regional-price-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.currentTarget));
  const button = event.currentTarget.querySelector("button");
  button.disabled = true;
  queryHelp.classList.remove("feedback", "error");
  try {
    const result = await api("/api/advanced/regional-price", {
      method: "POST",
      body: JSON.stringify(data),
    });
    queryHelp.textContent = result.mensagem;
    event.currentTarget.reset();
  } catch (error) {
    queryHelp.textContent = error.message;
    queryHelp.classList.add("feedback", "error");
  } finally {
    button.disabled = false;
  }
});

let temporizador;
searchInput.addEventListener("input", () => {
  clearTimeout(temporizador);
  temporizador = setTimeout(carregarJogos, 200);
});

async function iniciar() {
  const dot = document.querySelector("#status-dot");
  const statusText = document.querySelector("#status-text");
  atualizarOpcoesRelacao();
  configurarParametroConsulta();
  atualizarCamposEntidade();
  try {
    await api("/api/status");
    dot.classList.add("online");
    statusText.textContent = "Banco conectado";
    await carregarOpcoes();
    await Promise.all([carregarJogos(), carregarMetricas()]);
  } catch (error) {
    dot.classList.add("offline");
    statusText.textContent = "Banco indisponível";
    mostrarFeedback(error.message, true);
  }
}

iniciar();

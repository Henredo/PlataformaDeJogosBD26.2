const gameList = document.querySelector("#game-list");
const searchInput = document.querySelector("#search");
const categoryFilter = document.querySelector("#category-filter");
const dialog = document.querySelector("#game-dialog");
const form = document.querySelector("#game-form");
const feedback = document.querySelector("#feedback");
let games = [];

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
  for (const item of categories) {
    adicionarOpcao(categoryFilter, item.id_categoria, item.nome_categoria);
    adicionarOpcao(document.querySelector("#categories"), item.id_categoria, item.nome_categoria);
  }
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

function criarCartao(game) {
  const card = document.createElement("article");
  card.className = "game-card";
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
  for (const value of (game.categorias || "").split(", ").filter(Boolean).slice(0, 4)) {
    tags.append(criarTag(value));
  }

  const footer = document.createElement("div");
  footer.className = "card-footer";
  const developer = document.createElement("span");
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
  actions.append(edit, remove);
  footer.append(developer, actions);
  card.append(top, meta, description, tags, footer);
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
categoryFilter.addEventListener("change", carregarJogos);
let temporizador;
searchInput.addEventListener("input", () => {
  clearTimeout(temporizador);
  temporizador = setTimeout(carregarJogos, 200);
});

async function iniciar() {
  const dot = document.querySelector("#status-dot");
  const statusText = document.querySelector("#status-text");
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

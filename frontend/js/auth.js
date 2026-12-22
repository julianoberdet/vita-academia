const token = localStorage.getItem("gymcontrol_token");
if (!token) {
  window.location.href = "/login.html";
}

// Controle de acesso por perfil: cada cargo na sua área
const cargo = localStorage.getItem("gymcontrol_cargo");
const caminho = window.location.pathname;
const naAreaDoAluno = caminho.includes("/pasta_aluno/");
const naAreaDoProfessor = caminho.includes("/pasta_professor/");

if (cargo === "aluno" && !naAreaDoAluno) {
  window.location.href = "/pasta_aluno/inicio.html";
}
if (cargo === "professor" && !naAreaDoProfessor) {
  window.location.href = "/pasta_professor/inicio.html";
}
if (cargo === "admin" && (naAreaDoAluno || naAreaDoProfessor)) {
  window.location.href = "/dashboard.html";
}
if (!["admin", "professor", "aluno"].includes(cargo)) {
  localStorage.removeItem("gymcontrol_token");
  localStorage.removeItem("gymcontrol_user");
  localStorage.removeItem("gymcontrol_cargo");
  window.location.href = "/login.html";
}

// Cabeçalho de autenticação para as requisições à API
function headersAuth(extra = {}) {
  return { ...extra, "Authorization": "Bearer " + token };
}

// Sessão expirada: limpa os dados locais e retorna ao login
const fetchOriginal = window.fetch;
window.fetch = async function(...args){
  let resposta = await fetchOriginal(...args);
  if(resposta.status === 401){
    localStorage.removeItem("gymcontrol_token");
    localStorage.removeItem("gymcontrol_user");
    localStorage.removeItem("gymcontrol_cargo");
    window.location.href = "/login.html";
  }
  return resposta;
};

document.addEventListener("DOMContentLoaded", () => {

  // Botão de menu para telas reduzidas
  // A exibição é controlada pelo CSS, visível apenas no celular
  let sidebar = document.querySelector(".sidebar");
  if (sidebar) {
    let botaoMenu = document.createElement("button");
    botaoMenu.className = "btn-menu";
    botaoMenu.innerHTML = "☰";
    botaoMenu.setAttribute("aria-label", "Abrir menu");
    botaoMenu.onclick = () => sidebar.classList.toggle("menu-aberto");

    let logo = sidebar.querySelector(".logo");
    if (logo) logo.appendChild(botaoMenu);
    else sidebar.prepend(botaoMenu);
  }

  // Identificação do usuário logado no topo da página
  let usuario = {};
  try { usuario = JSON.parse(localStorage.getItem("gymcontrol_user")) || {}; } catch(e) {}

  let nome = usuario.nome || usuario.name || "";
  if (!nome && usuario.email) nome = usuario.email.split("@")[0];
  if (!nome) return;

  let partes = nome.trim().split(/\s+/);
  let iniciais = partes[0][0] + (partes.length > 1 ? partes[partes.length - 1][0] : "");
  const cargosTexto = { admin: "Administrador", professor: "Professor", aluno: "Aluno" };
  let cargoTexto = cargosTexto[cargo] || "";

  let div = document.createElement("div");
  div.className = "usuario-topo";
  div.innerHTML = `
    <div class="usuario-avatar">${iniciais.toUpperCase()}</div>
    <div>
      <div class="usuario-nome"></div>
      <div class="usuario-cargo">${cargoTexto}</div>
    </div>
  `;
  // Nome entra como texto, não como HTML
  div.querySelector(".usuario-nome").textContent = nome;

  let topo = document.querySelector(".topo");
  if (topo) topo.appendChild(div);
  else document.body.appendChild(div);
});

// Avatar com iniciais e cor derivada do nome
function avatarHTML(nome){
  if (!nome) return "";
  let partes = nome.trim().split(/\s+/);
  let iniciais = partes[0][0] + (partes.length > 1 ? partes[partes.length - 1][0] : "");

  let cores = ["#16a34a", "#2563eb", "#9333ea", "#ea580c", "#0891b2", "#db2777", "#65a30d"];
  let soma = 0;
  for (let letra of nome) soma += letra.charCodeAt(0);
  let cor = cores[soma % cores.length];

  return `<span class="avatar-lista" style="background:${cor}">${iniciais.toUpperCase()}</span>`;
}

// Encerramento da sessão
function sair(){
  localStorage.removeItem("gymcontrol_token");
  localStorage.removeItem("gymcontrol_user");
  localStorage.removeItem("gymcontrol_cargo");
  window.location.href = "/login.html";
}
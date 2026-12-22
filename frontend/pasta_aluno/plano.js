const API_BASE = "http://127.0.0.1:8000";

function sair() {
  localStorage.removeItem("gymcontrol_token");
  localStorage.removeItem("gymcontrol_user");
  window.location.href = "/login.html";
}

function dataBR(d) {
  return d ? d.split("T")[0].split("-").reverse().join("/") : "-";
}

function dinheiro(v) {
  return v == null ? "-" : "R$ " + Number(v).toFixed(2).replace(".", ",");
}

async function carregarPlano() {
  const estado = document.getElementById("estado");
  const detalhes = document.getElementById("detalhes");

  // Sem token, nem tenta: volta pro login
  if (!localStorage.getItem("gymcontrol_token")) {
    window.location.href = "/login.html";
    return;
  }

  try {
    const res = await fetch(`${API_BASE}/aluno/inicio`, {
      headers: headersAuth()
    });

    // Token vencido ou sem permissão: limpa e volta pro login
    if (res.status === 401 || res.status === 403) {
      sair();
      return;
    }
    if (!res.ok) throw new Error("Erro ao carregar");

    const dados = await res.json();
    const a = dados.aluno || {};

    if (!a.plano_nome) {
      estado.textContent = "Você ainda não tem plano. Fala com a recepção!";
      return;
    }

    // textContent, nunca innerHTML com dado do banco: evita XSS
    document.getElementById("plano-nome").textContent = a.plano_nome;
    document.getElementById("plano-valor").textContent = dinheiro(a.plano_valor);
    document.getElementById("plano-duracao").textContent =
      a.plano_duracao_dias ? a.plano_duracao_dias + " dias" : "-";
    document.getElementById("plano-desde").textContent = dataBR(a.data_inicio);
    document.getElementById("plano-status").textContent = a.status || "-";

    // Próximo vencimento: o pendente mais antigo
    const pendentes = (dados.pagamentos || [])
      .filter(p => p.situacao === "pendente" && p.data_vencimento)
      .sort((x, y) => x.data_vencimento.localeCompare(y.data_vencimento));

    document.getElementById("proximo-vencimento").textContent =
      pendentes.length ? dataBR(pendentes[0].data_vencimento) : "Nenhum pendente";

    estado.hidden = true;
    detalhes.hidden = false;
  } catch (e) {
    estado.textContent = "Não foi possível carregar seu plano. Tenta de novo em instantes.";
  }
}

carregarPlano();
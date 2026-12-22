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
  return "R$ " + Number(v || 0).toFixed(2).replace(".", ",");
}

async function carregarPagamentos() {
  const estado = document.getElementById("estado");
  const lista = document.getElementById("lista-pagamentos");

  if (!localStorage.getItem("gymcontrol_token")) {
    window.location.href = "/login.html";
    return;
  }

  try {
    const res = await fetch(`${API_BASE}/aluno/inicio`, { headers: headersAuth() });
    if (res.status === 401 || res.status === 403) { sair(); return; }
    if (!res.ok) throw new Error("Erro ao carregar");

    const dados = await res.json();
    const pagamentos = dados.pagamentos || [];
    const hoje = new Date().toISOString().split("T")[0];

    let pago = 0, pendente = 0, atrasado = 0;

    pagamentos.forEach(p => {
      const venc = p.data_vencimento ? p.data_vencimento.split("T")[0] : "";
      const estaAtrasado = p.situacao === "pendente" && venc && venc < hoje;

      if (p.situacao === "pago") pago += Number(p.valor || 0);
      else if (estaAtrasado) atrasado += Number(p.valor || 0);
      else pendente += Number(p.valor || 0);

      // Monta com createElement e textContent: nada de innerHTML com dado do banco
      const linha = document.createElement("div");
      linha.className = "linha";

      const esquerda = document.createElement("span");
      esquerda.textContent =
        "Vence " + dataBR(p.data_vencimento) + " - " + dinheiro(p.valor) +
        (p.descricao ? " - " + p.descricao : "") +
        (p.situacao === "pago" && p.data_pagamento ? " (pago em " + dataBR(p.data_pagamento) + ")" : "");

      const badge = document.createElement("span");
      badge.className = p.situacao === "pago" ? "badge-ativo" : (estaAtrasado ? "badge-atrasado" : "badge-pendente");
      badge.textContent = p.situacao === "pago" ? "pago" : (estaAtrasado ? "vencido" : "pendente");

      linha.appendChild(esquerda);
      linha.appendChild(badge);
      lista.appendChild(linha);
    });

    document.getElementById("total-pago").textContent = dinheiro(pago);
    document.getElementById("total-pendente").textContent = dinheiro(pendente);
    document.getElementById("total-atrasado").textContent = dinheiro(atrasado);

    estado.textContent = pagamentos.length ? "" : "Nenhum pagamento ainda.";
    if (!pagamentos.length) estado.className = "texto-vazio-aluno";
  } catch (e) {
    estado.textContent = "Não foi possível carregar seus pagamentos. Tenta de novo em instantes.";
  }
}
carregarPagamentos();
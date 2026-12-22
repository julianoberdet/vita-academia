const API_BASE = "http://127.0.0.1:8000";

function sair() {
  localStorage.removeItem("gymcontrol_token");
  localStorage.removeItem("gymcontrol_user");
  window.location.href = "/login.html";
}
function dataBR(d) {
  return d ? d.split("T")[0].split("-").reverse().join("/") : "-";
}

async function carregarTreinos() {
  const estado = document.getElementById("estado");
  const lista = document.getElementById("lista-treinos");

  if (!localStorage.getItem("gymcontrol_token")) {
    window.location.href = "/login.html";
    return;
  }

  try {
    const res = await fetch(`${API_BASE}/aluno/inicio`, { headers: headersAuth() });
    if (res.status === 401 || res.status === 403) { sair(); return; }
    if (!res.ok) throw new Error("Erro ao carregar");

    const dados = await res.json();
    const treinos = dados.treinos || [];

    if (!treinos.length) {
      estado.textContent = "Seu professor ainda não montou seu treino.";
      estado.className = "secao texto-vazio-aluno";
      return;
    }

    estado.remove();

    treinos.forEach(t => {
      const secao = document.createElement("div");
      secao.className = "secao";

      const titulo = document.createElement("h3");
      titulo.textContent = t.titulo || "Treino";

      const data = document.createElement("p");
      data.className = "subtitulo";
      data.textContent = "Montado em " + dataBR(t.data_treino);

      secao.appendChild(titulo);
      secao.appendChild(data);

      // Só mostra se o treino tem professor (treino antigo pode não ter)
      if (t.professor_nome) {
        const professor = document.createElement("p");
        professor.className = "subtitulo";
        professor.textContent = "Professor: " + t.professor_nome;
        secao.appendChild(professor);
      }

      const exercicios = document.createElement("p");
      exercicios.style.whiteSpace = "pre-line";
      exercicios.style.marginTop = "12px";
      exercicios.style.fontSize = "14px";
      exercicios.style.lineHeight = "1.6";
      exercicios.textContent = t.exercicios || "Sem exercícios cadastrados.";

      secao.appendChild(exercicios);
      lista.appendChild(secao);
    });
  } catch (e) {
    estado.textContent = "Não foi possível carregar seu treino. Tenta de novo em instantes.";
  }
}
carregarTreinos();
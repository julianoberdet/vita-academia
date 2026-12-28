const API_BASE_VITA = "";

function abrirVita(){
  let v = document.getElementById('vita-box');
  v.style.display = v.style.display == 'none' || v.style.display == '' ? 'block' : 'none';
}

// Cria a mensagem sem innerHTML: o texto nunca vira código na página
function adicionarMensagemVita(quem, texto){
  let box = document.getElementById('vita-mensagens');
  let linha = document.createElement('div');
  let nome = document.createElement('b');
  nome.textContent = quem + ': ';
  linha.appendChild(nome);
  linha.appendChild(document.createTextNode(texto));
  box.appendChild(linha);
  box.scrollTop = box.scrollHeight;
}

async function enviarVita(){
  let input = document.getElementById('vita-input');
  let texto = input.value.trim(); if(!texto) return;
  adicionarMensagemVita('Você', texto);
  input.value = '';

  try {
    let resp = await fetch(`${API_BASE_VITA}/vita`, {
      method: 'POST',
      headers: headersAuth({'Content-Type': 'application/json'}),
      body: JSON.stringify({pergunta: texto})
    }).then(r => r.json());

    adicionarMensagemVita('Vita', resp.resposta || 'Não consegui responder agora.');
  } catch (e) {
    adicionarMensagemVita('Vita', 'Deu um erro aqui, tenta de novo.');
  }
}

// Liga o Enter automaticamente, em qualquer página
document.addEventListener('DOMContentLoaded', () => {
  let input = document.getElementById('vita-input');
  if(input){
    input.addEventListener('keydown', (e) => {
      if(e.key === 'Enter') enviarVita();
    });
  }

  // Mensagem de boas-vindas com o nome de quem tá logado
  let box = document.getElementById('vita-mensagens');
  if(box){
    let usuario = JSON.parse(localStorage.getItem("gymcontrol_user") || "{}");
    let primeiroNome = usuario.nome ? usuario.nome.split(" ")[0] : "";
    box.innerHTML = '';
    adicionarMensagemVita('Vita', `Oi${primeiroNome ? ", " + primeiroNome : ""}! O que posso ajudar?`);
  }
});
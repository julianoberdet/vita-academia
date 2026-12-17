const API_BASE_VITA = "http://127.0.0.1:8000";

function abrirVita(){
  let v = document.getElementById('vita-box');
  v.style.display = v.style.display == 'none' || v.style.display == '' ? 'block' : 'none';
}

async function enviarVita(){
  let input = document.getElementById('vita-input');
  let box = document.getElementById('vita-mensagens');
  let texto = input.value.trim(); if(!texto) return;
  box.innerHTML += `<div><b>Você:</b> ${texto}</div>`; input.value='';

  let resp = await fetch(`${API_BASE_VITA}/vita`, {
    method: 'POST',
    headers: headersAuth({'Content-Type': 'application/json'}),
    body: JSON.stringify({pergunta: texto})
  }).then(r => r.json());

  box.innerHTML += `<div><b>Vita:</b> ${resp.resposta}</div>`;
  box.scrollTop = box.scrollHeight;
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
    box.innerHTML = `<div><b>Vita:</b> Oi${primeiroNome ? ", " + primeiroNome : ""}! O que posso ajudar?</div>`;
  }
});
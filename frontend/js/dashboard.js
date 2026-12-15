const API_BASE = "http://127.0.0.1:8000";

// Mostra / esconde o chat da Vita
function abrirVita(){
  let v = document.getElementById('vita-box');
  v.style.display = v.style.display == 'none' || v.style.display == '' ? 'block' : 'none';
}

// Envia a mensagem da Vita com Enter
document.getElementById('vita-input').addEventListener('keydown', function(e){
  if(e.key === 'Enter'){ enviarVita(); }
});

// Carrega cards, alunos, planos e receita a partir da API
async function carregar(){
  let resumo = await fetch(`${API_BASE}/dashboard/resumo`).then(r=>r.json());
  let a = await fetch(`${API_BASE}/alunos`).then(r=>r.json());
  let planos = await fetch(`${API_BASE}/planos`).then(r=>r.json());
  let pags = await fetch(`${API_BASE}/pagamentos`).then(r=>r.json());

  // Cards
  document.getElementById('total-alunos').innerText = resumo.alunos_ativos;
  document.getElementById('total-pendentes').innerText = 'R$ ' + Number(resumo.pagamentos_atrasados).toFixed(2).replace('.', ',');
  document.getElementById('total-hoje').innerText = resumo.vencimentos_hoje;
  document.getElementById('info-alunos').innerText = resumo.alunos_ativos + ' alunos cadastrados';
  document.getElementById('info-atrasados').innerText = resumo.pagamentos_atrasados == 0 ? 'Nenhum atraso' : 'Valor em atraso';
  document.getElementById('info-hoje').innerText = resumo.vencimentos_hoje == 0 ? 'Nenhum vencimento hoje' : resumo.vencimentos_hoje + ' vencimento(s) hoje';

  // plano_id -> nome do plano. Se plano_id for null, exibe "Sem plano"
  let mapaPlano = {};
  planos.forEach(pl => mapaPlano[pl.id] = pl.nome);

  document.getElementById('lista-alunos').innerHTML = a.map(x=>{
    let nomePlano = x.plano_id ? (mapaPlano[x.plano_id] || 'Plano ' + x.plano_id) : 'Sem plano';
    let badge = x.plano_id ? '<span class="badge">Ativo</span>' : '<span class="badge-cinza">Sem plano</span>';
    return `<tr><td>${x.nome}</td><td>${nomePlano}</td><td>${badge}</td></tr>`;
  }).join('');

  // Receita: apenas situacao='pago' (minúsculo), agrupado por mês de data_pagamento
  let pagos = pags.filter(p => p.situacao === 'pago');
  let totalPago = pagos.reduce((s,p)=> s + Number(p.valor), 0);
  document.getElementById('texto-receita').innerText = pagos.length === 0
    ? 'Nenhum pagamento recebido ainda.'
    : 'Total recebido: R$ ' + totalPago.toFixed(2).replace('.', ',') + ' em ' + pagos.length + ' pagamento(s)';

  let porMes = {};
  pagos.forEach(p=>{
    let mes = p.data_pagamento ? p.data_pagamento.slice(0,7) : 'sem-data';
    porMes[mes] = (porMes[mes] || 0) + Number(p.valor);
  });
  let meses = Object.keys(porMes).slice(-6);
  let max = Math.max(...Object.values(porMes), 1);
  document.getElementById('grafico-receita').innerHTML = meses.length === 0
    ? '<div class="barra-vazia">Sem dados</div>'
    : meses.map(m=>{
        let h = Math.max(5, Math.round(porMes[m]/max*100));
        return `<div style="height:${h}%">R$ ${porMes[m].toFixed(0)}<br>${m}</div>`;
      }).join('');
}
carregar();

// Vita: responde com dados reais da API
// Comandos: "quantos alunos tem?", "quanto já recebeu?", "quem está devendo?"
async function enviarVita(){
  let input=document.getElementById('vita-input');
  let box=document.getElementById('vita-mensagens');
  let texto=input.value.trim(); if(!texto) return;
  box.innerHTML+=`<div><b>Você:</b> ${texto}</div>`; input.value='';
  let t=texto.toLowerCase(); let resposta="Ainda estou aprendendo! Tenta 'quem está devendo?', 'quantos alunos tem?' ou 'quanto já recebeu?'";
  if(t.includes("oi")||t.includes("ola")) resposta="Oi! Tudo bem? Pergunta 'quem está devendo?' que eu te falo!";

  if(t.includes("quantos") && t.includes("aluno")){
    let resumo = await fetch(`${API_BASE}/dashboard/resumo`).then(r=>r.json());
    resposta = `Tem ${resumo.alunos_ativos} alunos cadastrados.`;
  }
  if(t.includes("quanto") && (t.includes("recebeu") || t.includes("recebido"))){
    let resumo = await fetch(`${API_BASE}/dashboard/resumo`).then(r=>r.json());
    resposta = `Já recebeu R$ ${Number(resumo.total_recebido).toFixed(2).replace('.', ',')}.`;
  }
  if(t.includes("devendo")||t.includes("pendente")){
    let pags=await fetch(`${API_BASE}/pagamentos`).then(r=>r.json());
    let alunos=await fetch(`${API_BASE}/alunos`).then(r=>r.json());
    let mapa={}; alunos.forEach(a=>mapa[a.id]=a.nome);
    let dev=pags.filter(p=>p.situacao=="pendente");
    resposta=dev.length==0?"Ninguém está devendo! Todo mundo em dia!":`Quem está devendo: ${dev.map(p=>mapa[p.aluno_id] || ('Aluno ' + p.aluno_id)).join(', ')}`;
  }
  box.innerHTML+=`<div><b>Vita:</b> ${resposta}</div>`;
  box.scrollTop=box.scrollHeight;
}
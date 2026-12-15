const API_BASE = "http://127.0.0.1:8000";
let listaAlunos = [];
let listaPagamentos = [];

// Abrir / fechar modal
function abrirModal() {
  document.getElementById('modal').classList.add('open');
  // Limpa os campos quando abre de novo
  document.getElementById('infoPlano').textContent = '';
  document.getElementById('inputDescricao').value = '';
}
function fecharModal() { document.getElementById('modal').classList.remove('open'); }

// Abrir / fechar chat da Vita
function abrirVita(){
  let v = document.getElementById('vita-box');
  v.style.display = v.style.display == 'none' || v.style.display == '' ? 'block' : 'none';
}
document.getElementById('vita-input').addEventListener('keydown', function(e){
  if(e.key === 'Enter'){ enviarVita(); }
});

// Carrega alunos e pagamentos da API
async function carregar() {
  const resAlunos = await fetch(`${API_BASE}/alunos`);
  listaAlunos = await resAlunos.json();
  const select = document.getElementById('selectAluno');
  select.innerHTML = '<option value="">Selecione o aluno...</option>';
  listaAlunos.forEach(a => {
    const opt = document.createElement('option');
    opt.value = a.id;
    opt.textContent = a.nome + (a.plano_nome ? ' - ' + a.plano_nome : '');
    select.appendChild(opt);
  });
  const resPag = await fetch(`${API_BASE}/pagamentos`);
  listaPagamentos = await resPag.json();
  renderPagamentos(listaPagamentos);
}

// Monta a tabela e calcula os totais dos cards
function renderPagamentos(pags) {
  const tbody = document.getElementById('tbodyPagamentos');
  tbody.innerHTML = '';
  let totalRecebido = 0, totalAtrasado = 0, qtdPago = 0, vencHoje = 0, qtdAtrasado = 0;
  const hoje = new Date().toISOString().split('T')[0];
  pags.forEach(p => {
    const tr = document.createElement('tr');
    const venc = p.data_vencimento ? p.data_vencimento.split('T')[0] : '';
    const vencBR = venc ? venc.split('-').reverse().join('/') : '-';
    let acao = '';
    // Botões: se já pagou mostra Estornar, se não mostra Dar Baixa
    if (p.situacao === 'pago') {
      acao = `<button class="btn-acao cinza" onclick="estornarPagamento(${p.id})">↩ Estornar</button><button class="btn-acao laranja" onclick="excluirPagamento(${p.id})">Excluir</button>`;
    } else {
      acao = `<button class="btn-acao verde" onclick="darBaixa(${p.id})">✓ Dar Baixa</button><button class="btn-acao laranja" onclick="excluirPagamento(${p.id})">Excluir</button>`;
    }
    // Situação: pago / atrasado (se venceu e ainda tá pendente) / pendente
    let badge = '';
    if (p.situacao === 'pago') {
      badge = `<span class="badge">pago</span>`;
    } else if (venc && venc < hoje) {
      badge = `<span class="badge-atrasado">atrasado</span>`;
    } else {
      badge = `<span class="badge-pendente">pendente</span>`;
    }
    tr.innerHTML = `<td>${p.aluno_nome || '-'}</td><td>R$ ${Number(p.valor).toFixed(2).replace('.', ',')}</td><td>${vencBR}</td><td>${badge}</td><td>${acao}</td>`;
    tbody.appendChild(tr);
    if (p.situacao === 'pago') { totalRecebido += Number(p.valor); qtdPago++; }
    if (p.situacao === 'pendente' && venc && venc < hoje) { totalAtrasado += Number(p.valor); qtdAtrasado++; }
    if (p.situacao === 'pendente' && venc === hoje) { vencHoje++; }
  });
  document.getElementById('totalRecebido').textContent = 'R$ ' + totalRecebido.toFixed(2).replace('.', ',');
  document.getElementById('qtdPago').textContent = qtdPago + ' pagamentos';
  document.getElementById('totalAtrasado').textContent = 'R$ ' + totalAtrasado.toFixed(2).replace('.', ',');
  document.getElementById('qtdAtrasado').textContent = qtdAtrasado + ' em atraso';
  document.getElementById('vencHoje').textContent = vencHoje;
}

// Quando escolhe o aluno, já preenche tudo pelo plano dele
// Vencimento = Data de Início do aluno + dias do plano
document.getElementById('selectAluno').addEventListener('change', (e) => {
  const alunoId = parseInt(e.target.value);
  const aluno = listaAlunos.find(a => a.id === alunoId);
  const info = document.getElementById('infoPlano');
  if (!aluno) {
    info.textContent = '';
    return;
  }
  // Se não tem plano, avisa e deixa preencher na mão
  if (!aluno.plano_nome) {
    info.textContent = 'Aluno sem plano - preenche valor e vencimento na mão';
    return;
  }
  const dias = aluno.plano_duracao_dias || 30;
  // Pega a Data de Início do aluno, se não tiver usa hoje
  const inicioStr = aluno.data_inicio ? aluno.data_inicio.split('T')[0] : new Date().toISOString().split('T')[0];
  const venc = new Date(inicioStr + 'T12:00:00');
  venc.setDate(venc.getDate() + dias);
  const vencBR = venc.toLocaleDateString('pt-BR');
  const inicioBR = inicioStr.split('-').reverse().join('/');
  // Mostra tudo: início, plano, valor, dias e data de vencimento
  info.textContent = `Início: ${inicioBR} - Plano: ${aluno.plano_nome} - R$ ${Number(aluno.plano_valor).toFixed(2).replace('.', ',')} - ${dias} dias - Vence em ${vencBR}`;
  // Preenche os campos sozinhos
  document.getElementById('inputValor').value = aluno.plano_valor;
  document.getElementById('inputVencimento').value = venc.toISOString().split('T')[0];
  document.getElementById('inputDescricao').value = `Mensalidade - ${aluno.plano_nome}`;
});

// Salva novo pagamento
async function salvarPagamento() {
  const aluno_id = parseInt(document.getElementById('selectAluno').value);
  const valor = parseFloat(document.getElementById('inputValor').value);
  const data_vencimento = document.getElementById('inputVencimento').value || null;
  const situacao = document.getElementById('selectSituacao').value;
  const descricao = document.getElementById('inputDescricao').value || null;
  if (!aluno_id || !valor) { alert('Escolha o aluno e o valor'); return; }
  const res = await fetch(`${API_BASE}/pagamentos`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ aluno_id, valor, data_vencimento, data_pagamento: null, situacao, descricao })
  });
  if (res.ok) { fecharModal(); carregar(); }
  else { alert('Erro ao salvar. Tente de novo'); }
}

// Dar Baixa = pendente -> pago
// Estornar = pago -> pendente
// Excluir = apagar para sempre
async function darBaixa(id) {
  const p = listaPagamentos.find(x => x.id === id);
  if (!p) return;
  const res = await fetch(`${API_BASE}/pagamentos/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ aluno_id: p.aluno_id, valor: p.valor, data_vencimento: p.data_vencimento, data_pagamento: new Date().toISOString().split('T')[0], situacao: "pago", descricao: p.descricao })
  });
  if (res.ok) { carregar(); } else { alert('Falta PUT /pagamentos/{id} no main.py'); }
}
async function estornarPagamento(id) {
  const p = listaPagamentos.find(x => x.id === id);
  if (!p) return;
  const res = await fetch(`${API_BASE}/pagamentos/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ aluno_id: p.aluno_id, valor: p.valor, data_vencimento: p.data_vencimento, data_pagamento: null, situacao: "pendente", descricao: p.descricao })
  });
  if (res.ok) { carregar(); } else { alert('Falta PUT /pagamentos/{id} no main.py'); }
}
async function excluirPagamento(id) {
  if (!confirm('Excluir esse pagamento?')) return;
  const res = await fetch(`${API_BASE}/pagamentos/${id}`, { method: "DELETE" });
  if (res.ok) { carregar(); } else { alert('Falta DELETE /pagamentos/{id} no main.py'); }
}
carregar();

// Vita - responde sobre alunos, recebidos e quem está devendo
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
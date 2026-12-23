const API_BASE = "";
let todosProfessores = [];
let editandoId = null;

function esc(v){
  return String(v ?? '').replace(/[&<>"']/g, c => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[c]));
}

function abrirForm(){
  editandoId = null;
  document.getElementById('form-titulo').innerText = 'Novo Professor';
  ['f-nome','f-email','f-telefone','f-especialidade'].forEach(id => document.getElementById(id).value = '');
  document.getElementById('f-status').value = 'ativo';
  document.getElementById('form-professor').style.display = 'block';
}
function fecharForm(){
  document.getElementById('form-professor').style.display = 'none';
  document.getElementById('msg-form').innerText = '';
  editandoId = null;
}

async function carregar(){
  let resposta = await fetch(`${API_BASE}/professores`, { headers: headersAuth() });
  if(!resposta.ok){
    document.getElementById('subtitulo').innerText = 'Não consegui carregar os professores.';
    return;
  }
  let professores = await resposta.json();
  todosProfessores = professores;
  document.getElementById('subtitulo').innerText = professores.length + ' professor(es) cadastrados';
  renderizar(professores);
}

function renderizar(lista){
  document.getElementById('vazio').style.display = lista.length === 0 ? 'block' : 'none';
  document.getElementById('lista-professores').innerHTML = lista.map(p=>`
    <div class="plano">
      <h3>${esc(p.nome)}</h3>
      <p>${esc(p.especialidade || 'Sem especialidade')}</p>
      <p>${esc(p.email || 'Sem e-mail')}</p>
      <p>${esc(p.telefone || 'Sem telefone')}</p>
      <p class="valor-dia">${p.qtd_alunos || 0} aluno(s) - ${esc(p.status || '-')}</p>
      <button class="btn-cinza" onclick="editarProfessor(${p.id})">Editar</button>
      <button class="btn-cinza" onclick="gerarAcesso(${p.id})">Gerar acesso</button>
      <button class="btn-vermelho" onclick="excluirProfessor(${p.id})">Excluir</button>
    </div>
  `).join('');
}

function filtrar(){
  let t = document.getElementById('pesquisa').value.toLowerCase();
  renderizar(todosProfessores.filter(p =>
    p.nome.toLowerCase().includes(t) ||
    (p.especialidade || '').toLowerCase().includes(t)
  ));
}

function mostrarAcesso(acesso, nome){
  if(!acesso) return;
  document.getElementById('msg-acesso').innerText = acesso.email_enviado
    ? `Acesso de ${nome}:\nCódigo enviado para ${acesso.email}\nVálido até: ${acesso.valido_ate}`
    : `Acesso de ${nome}:\nO e-mail NÃO foi enviado para ${acesso.email}. Confere o e-mail e gera o acesso de novo.`;
}

async function salvarProfessor(){
  let nome = document.getElementById('f-nome').value.trim();
  if(!nome){
    document.getElementById('msg-form').innerText = 'Preencha o nome.';
    return;
  }
  let dados = {
    nome: nome,
    email: document.getElementById('f-email').value.trim().toLowerCase() || null,
    telefone: document.getElementById('f-telefone').value.trim() || null,
    especialidade: document.getElementById('f-especialidade').value.trim() || null,
    status: document.getElementById('f-status').value
  };

  let url = editandoId ? `${API_BASE}/professores/${editandoId}` : `${API_BASE}/professores`;
  let r = await fetch(url, {
    method: editandoId ? 'PUT' : 'POST',
    headers: headersAuth({'Content-Type': 'application/json'}),
    body: JSON.stringify(dados)
  });
  let resposta = await r.json().catch(() => ({}));
  if(!r.ok){
    document.getElementById('msg-form').innerText = resposta.detail || 'Erro ao salvar. Tente de novo.';
    return;
  }
  fecharForm();
  mostrarAcesso(resposta.acesso, nome);
  carregar();
}

function editarProfessor(id){
  let p = todosProfessores.find(x => x.id === id);
  if(!p) return;
  editandoId = id;
  document.getElementById('form-titulo').innerText = 'Editar Professor';
  document.getElementById('f-nome').value = p.nome || '';
  document.getElementById('f-email').value = p.email || '';
  document.getElementById('f-telefone').value = p.telefone || '';
  document.getElementById('f-especialidade').value = p.especialidade || '';
  document.getElementById('f-status').value = p.status || 'ativo';
  document.getElementById('form-professor').style.display = 'block';
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

async function gerarAcesso(id){
  if(!confirm('Gerar um código novo? O acesso atual dele para de funcionar.')) return;
  let r = await fetch(`${API_BASE}/professores/${id}/gerar-acesso`, {
    method: 'POST', headers: headersAuth()
  });
  let resposta = await r.json().catch(() => ({}));
  if(!r.ok){
    document.getElementById('msg-acesso').innerText = resposta.detail || 'Não consegui gerar o acesso.';
    return;
  }
  let p = todosProfessores.find(x => x.id === id);
  mostrarAcesso(resposta, p ? p.nome : '');
}

async function excluirProfessor(id){
  if(!confirm('Excluir este professor? Os alunos dele ficam sem professor.')) return;
  let r = await fetch(`${API_BASE}/professores/${id}`, { method: 'DELETE', headers: headersAuth() });
  if(!r.ok){
    let resposta = await r.json().catch(() => ({}));
    document.getElementById('msg-acesso').innerText = resposta.detail || 'Não consegui excluir.';
    return;
  }
  carregar();
}
carregar();
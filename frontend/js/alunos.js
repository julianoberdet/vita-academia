const API_BASE = "";

let todosAlunos = [];
let todosPlanos = [];
let todosProfessores = [];
let editandoId = null; // null = criando novo, número = editando esse id

function esc(v){
  return String(v ?? '').replace(/[&<>"']/g, c => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[c]));
}

function abrirFormNovo(){
  editandoId = null;
  document.getElementById('titulo-form').innerText = 'Cadastrar Novo Aluno';
  document.getElementById('f-nome').value = '';
  document.getElementById('f-cpf').value = '';
  document.getElementById('f-nascimento').value = '';
  document.getElementById('f-email').value = '';
  document.getElementById('f-telefone').value = '';
  document.getElementById('f-plano').value = '';
  document.getElementById('f-inicio').value = new Date().toLocaleDateString('en-CA');
  document.getElementById('f-professor').value = '';
  document.getElementById('f-status').value = 'ativo';
  document.getElementById('msg-form').innerText = '';
  document.getElementById('form-aluno').style.display = 'block';
}
function fecharForm(){ document.getElementById('form-aluno').style.display = 'none'; }

// BOTÃO EDITAR: preenche o formulário com os dados que já existem
function editarAluno(id){
  let a = todosAlunos.find(x => x.id === id);
  if(!a) return;
  editandoId = id;
  document.getElementById('titulo-form').innerText = 'Editar Aluno - ' + a.nome;
  document.getElementById('f-nome').value = a.nome || '';
  document.getElementById('f-cpf').value = a.cpf || '';
  document.getElementById('f-nascimento').value = a.data_nascimento ? a.data_nascimento.split('T')[0] : '';
  document.getElementById('f-email').value = a.email || '';
  document.getElementById('f-telefone').value = a.telefone || '';
  document.getElementById('f-plano').value = a.plano_id || '';
  document.getElementById('f-inicio').value = a.data_inicio ? a.data_inicio.split('T')[0] : '';
  document.getElementById('f-professor').value = a.professor_id || '';
  document.getElementById('f-status').value = a.status || 'ativo';
  document.getElementById('msg-form').innerText = '';
  document.getElementById('form-aluno').style.display = 'block';
  window.scrollTo({top:0, behavior:'smooth'});
}

async function carregar(){
  todosPlanos = await fetch(`${API_BASE}/planos`, { headers: headersAuth() }).then(r=>r.json());
  // Preenche o select de planos: id = valor, nome = texto
  document.getElementById('f-plano').innerHTML = '<option value="">Sem plano</option>' +
    todosPlanos.map(p=>`<option value="${p.id}">${esc(p.nome)} - R$ ${Number(p.valor).toFixed(2).replace('.', ',')}</option>`).join('');

  // Mesmo esquema pros professores
  todosProfessores = await fetch(`${API_BASE}/professores`, { headers: headersAuth() }).then(r=>r.json());
  document.getElementById('f-professor').innerHTML = '<option value="">Sem professor</option>' +
    todosProfessores.map(p=>`<option value="${p.id}">${esc(p.nome)}${p.especialidade ? ' - ' + esc(p.especialidade) : ''}</option>`).join('');

  todosAlunos = await fetch(`${API_BASE}/alunos`, { headers: headersAuth() }).then(r=>r.json());
  document.getElementById('subtitulo').innerText = todosAlunos.length + ' aluno(s) cadastrados';
  renderizar(todosAlunos);
}

function nomePlano(id){
  if(!id) return 'Sem plano';
  let p = todosPlanos.find(x => x.id === id);
  return p ? p.nome : 'Sem plano';
}

function nomeProfessor(id){
  if(!id) return 'Sem professor';
  let p = todosProfessores.find(x => x.id === id);
  return p ? p.nome : 'Sem professor';
}

// Formata a data sem converter fuso, pra não voltar um dia
function formatarData(data){
  if(!data) return '—';
  let [ano, mes, dia] = data.split('T')[0].split('-');
  return `${dia}/${mes}/${ano}`;
}

function renderizar(lista){
  document.getElementById('vazio').style.display = lista.length === 0 ? 'block' : 'none';
  document.getElementById('lista-alunos').innerHTML = lista.map(a=>`
    <tr>
      <td><div class="celula-aluno">${avatarHTML(a.nome)}<div><b>${esc(a.nome)}</b><br><span class="cpf-texto">${esc(a.cpf || '')}</span></div></div></td>
      <td>${esc(a.telefone || '')}</td>
      <td>${esc(nomePlano(a.plano_id))}</td>
      <td>${esc(nomeProfessor(a.professor_id))}</td>
      <td>${formatarData(a.data_inicio)}</td>
      <td><span class="badge ${a.plano_id ? 'badge-ativo' : 'badge-sem'}">${esc(a.status || (a.plano_id ? 'Ativo' : 'Sem plano'))}</span></td>
      <td>
        <button class="btn-editar" onclick="editarAluno(${a.id})">✏️ Editar</button>
        <button class="btn-editar" onclick="gerarAcessoAluno(${a.id})">📧 Acesso</button>
        <button class="btn-excluir" onclick="excluirAluno(${a.id})" style="background:#ff4444; color:white; border:none; padding:6px 10px; border-radius:8px; cursor:pointer; margin-left:5px"> Excluir</button>
      </td>
    </tr>
  `).join('');
}

function filtrar(){
  let t = document.getElementById('pesquisa').value.toLowerCase();
  renderizar(todosAlunos.filter(a =>
    (a.nome||'').toLowerCase().includes(t) ||
    nomeProfessor(a.professor_id).toLowerCase().includes(t)
  ));
}

async function salvarAluno(){
  let dados = {
    nome: document.getElementById('f-nome').value.trim(),
    cpf: document.getElementById('f-cpf').value || null,
    data_nascimento: document.getElementById('f-nascimento').value || null,
    email: document.getElementById('f-email').value.trim().toLowerCase() || null,
    telefone: document.getElementById('f-telefone').value || null,
    plano_id: document.getElementById('f-plano').value ? Number(document.getElementById('f-plano').value) : null,
    data_inicio: document.getElementById('f-inicio').value || null,
    professor_id: document.getElementById('f-professor').value ? Number(document.getElementById('f-professor').value) : null,
    status: document.getElementById('f-status').value
  };
  if(!dados.nome){ document.getElementById('msg-form').innerText = 'Preencha o nome.'; return; }

  // Se editandoId tem número = PUT (editar), se é null = POST (criar novo)
  let url = editandoId ? `${API_BASE}/alunos/${editandoId}` : `${API_BASE}/alunos`;
  let metodo = editandoId ? 'PUT' : 'POST';
  let r = await fetch(url, { method: metodo, headers: headersAuth({'Content-Type':'application/json'}), body: JSON.stringify(dados) });
  let resposta = await r.json().catch(() => ({}));
  if(!r.ok){
    document.getElementById('msg-form').innerText = resposta.detail || 'Erro ao salvar. Tente de novo.';
    return;
  }
  // Aluno novo com e-mail: o código foi direto pro e-mail dele
  if(resposta.acesso){
    alert(resposta.acesso.email_enviado
      ? `Aluno criado!\nO código de acesso foi enviado para ${resposta.acesso.email}\nVálido até: ${resposta.acesso.valido_ate}`
      : `Aluno criado, mas o e-mail NÃO foi enviado para ${resposta.acesso.email}.\nConfere o e-mail e usa o botão 📧 Acesso pra tentar de novo.`);
  }
  fecharForm();
  carregar();
}

async function gerarAcessoAluno(id){
  let a = todosAlunos.find(x => x.id === id);
  if(!a || !a.email){ alert('Esse aluno não tem e-mail cadastrado. Edita ele e cadastra o e-mail antes.'); return; }
  if(!confirm(`Enviar um código de acesso novo para ${a.email}? O código e a senha atuais dele param de funcionar.`)) return;
  let r = await fetch(`${API_BASE}/alunos/${id}/gerar-acesso`, { method: 'POST', headers: headersAuth() });
  let resposta = await r.json().catch(() => ({}));
  if(!r.ok){ alert(resposta.detail || 'Não consegui gerar o acesso.'); return; }
  alert(resposta.email_enviado
    ? `Código enviado para ${resposta.email}\nVálido até: ${resposta.valido_ate}`
    : `O e-mail NÃO foi enviado para ${resposta.email}. Confere o e-mail e tenta de novo.`);
}

async function excluirAluno(id){
  let a = todosAlunos.find(x => x.id === id);
  let nome = a ? a.nome : 'esse aluno';
  if(!confirm(`Tem certeza que quer excluir ${nome}? Vai apagar os pagamentos e treinos dele também!`)){
    return;
  }
  let r = await fetch(`${API_BASE}/alunos/${id}`, { method: 'DELETE', headers: headersAuth() });
  if(!r.ok){ alert('Não consegui excluir.'); return; }
  alert('Aluno excluído!');
  carregar();
}

carregar();
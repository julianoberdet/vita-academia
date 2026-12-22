function dataBR(d){
  return d ? d.split('T')[0].split('-').reverse().join('/') : '-';
}

// Nome, título e exercícios são texto digitado por gente:
// entram escapados pra ninguém injetar HTML na página dos outros
function esc(v){
  return String(v ?? '').replace(/[&<>"']/g, c => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[c]));
}

async function carregar(){
  let resposta = await fetch('/professor/inicio', { headers: headersAuth() });
  if (!resposta.ok) {
    document.getElementById('resumo').innerHTML = '<p class="texto-vazio-aluno">Não consegui carregar seus dados. Tenta de novo.</p>';
    return;
  }
  let r = await resposta.json();
  let p = r.professor || {};

  document.getElementById('saudacao').innerText = 'Oi, ' + (p.nome ? p.nome.split(' ')[0] : '') + '!';

  document.getElementById('resumo').innerHTML = `
    <div class="linha"><span>Meus alunos</span><b>${r.alunos.length}</b></div>
    <div class="linha"><span>Especialidade</span><b>${esc(p.especialidade || '-')}</b></div>
    <div class="linha"><span>Status</span><span class="badge-ativo">${esc(p.status || '-')}</span></div>
  `;

  document.getElementById('meus-alunos').innerHTML = r.alunos.length ? r.alunos.map(a => `
    <div class="linha">
      <span><b class="linha-nome">${esc(a.nome)}</b><br>${esc(a.plano_nome || 'Sem plano')}</span>
      <span class="${a.status === 'ativo' ? 'badge-ativo' : 'badge-pendente'}">${esc(a.status || '-')}</span>
    </div>
  `).join('') : '<p class="texto-vazio-aluno">Você ainda não tem alunos. Pede pra recepção vincular alunos a você.</p>';

  document.getElementById('treinos-recentes').innerHTML = r.treinos.length ? r.treinos.map(t => `
    <div class="treino-item">
      <div class="treino-topo">
        <b>${esc(t.titulo)} - ${esc(t.aluno_nome || '')}</b>
        <small>${dataBR(t.data_treino)}</small>
      </div>
      <p>${esc(t.exercicios || '')}</p>
    </div>
  `).join('') : '<p class="texto-vazio-aluno">Você ainda não montou nenhum treino.</p>';
}
carregar();
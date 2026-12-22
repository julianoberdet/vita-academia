function esc(v){
  return String(v ?? '').replace(/[&<>"']/g, c => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[c]));
}

async function carregar(){
  let resposta = await fetch('/professor/inicio', { headers: headersAuth() });
  if (!resposta.ok) {
    document.getElementById('lista-alunos').innerHTML = '<p class="texto-vazio-aluno">Não consegui carregar seus alunos. Tenta de novo.</p>';
    return;
  }
  let r = await resposta.json();

  document.getElementById('resumo-alunos').textContent =
    r.alunos.length === 1 ? 'Você tem 1 aluno' : `Você tem ${r.alunos.length} alunos`;

  document.getElementById('lista-alunos').innerHTML = r.alunos.length ? r.alunos.map(a => `
    <div class="linha">
      <span>
        <b>${esc(a.nome)}</b>
        <span class="${a.status === 'ativo' ? 'badge-ativo' : 'badge-pendente'}">${esc(a.status || '-')}</span><br>
        ${esc(a.plano_nome || 'Sem plano')}${a.telefone ? ' - ' + esc(a.telefone) : ''}${a.email ? '<br>' + esc(a.email) : ''}
      </span>
      <a class="btn-treino" href="treino.html?aluno=${a.id}">Montar treino</a>
    </div>
  `).join('') : '<p class="texto-vazio-aluno">Você ainda não tem alunos. Pede pra recepção vincular alunos a você.</p>';
}
carregar();
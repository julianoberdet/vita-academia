function dataBR(d){
  return d ? d.split('T')[0].split('-').reverse().join('/') : '-';
}

function esc(v){
  return String(v ?? '').replace(/[&<>"']/g, c => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[c]));
}

const selectAluno = document.getElementById('aluno');
const mensagem = document.getElementById('mensagem');

function mostrarMensagem(texto, cor = '#b91c1c'){
  mensagem.style.color = cor;
  mensagem.textContent = texto;
}

async function carregar(){
  let resposta = await fetch('/professor/inicio', { headers: headersAuth() });
  if (!resposta.ok) {
    mostrarMensagem('Não consegui carregar seus alunos.');
    return;
  }
  let r = await resposta.json();

  selectAluno.innerHTML = r.alunos.length
    ? '<option value="">Selecione o aluno</option>' + r.alunos.map(a =>
        `<option value="${a.id}">${esc(a.nome)}</option>`).join('')
    : '<option value="">Você ainda não tem alunos</option>';

  // Veio da tela Meus Alunos? Já deixa o aluno selecionado
  const alunoDaUrl = new URLSearchParams(window.location.search).get('aluno');
  if (alunoDaUrl) selectAluno.value = alunoDaUrl;

  document.getElementById('meus-treinos').innerHTML = r.treinos.length ? r.treinos.map(t => `
    <div class="linha">
      <span><b>${esc(t.titulo)}</b> - ${esc(t.aluno_nome || '')}<br>${esc(t.exercicios || '').replace(/\n/g, '<br>')}<br><small>${dataBR(t.data_treino)}</small></span>
      <button class="btn-excluir" onclick="excluirTreino(${t.id})">Excluir</button>
    </div>
  `).join('') : '<p class="texto-vazio-aluno">Você ainda não montou nenhum treino.</p>';
}

document.getElementById('form-treino').addEventListener('submit', async (e) => {
  e.preventDefault();
  const btn = document.getElementById('btn-salvar');
  btn.disabled = true;
  btn.textContent = 'Salvando...';
  mostrarMensagem('');

  try {
    let resposta = await fetch('/professor/treinos', {
      method: 'POST',
      headers: headersAuth({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({
        aluno_id: Number(selectAluno.value),
        titulo: document.getElementById('titulo').value,
        exercicios: document.getElementById('exercicios').value
      })
    });
    let dados = await resposta.json();

    if (!resposta.ok) {
      mostrarMensagem(dados.detail || 'Não consegui salvar o treino.');
      return;
    }

    mostrarMensagem('Treino salvo! O aluno já consegue ver.', '#059669');
    document.getElementById('titulo').value = '';
    document.getElementById('exercicios').value = '';
    carregar();
  } catch (erro) {
    mostrarMensagem('Erro ao conectar com o servidor.');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Salvar treino';
  }
});

async function excluirTreino(id){
  if (!confirm('Excluir esse treino?')) return;
  let resposta = await fetch('/professor/treinos/' + id, {
    method: 'DELETE',
    headers: headersAuth()
  });
  if (resposta.ok) carregar();
  else mostrarMensagem('Não consegui excluir o treino.');
}

carregar();
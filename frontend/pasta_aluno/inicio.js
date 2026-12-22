// Sem API_BASE: endereço relativo funciona no teu computador
// e continua funcionando quando hospedar, sem trocar nada.
// O sair() repetido saiu daqui, quem cuida disso é o auth.js,
// que chama o /logout pra apagar o cookie.

function dataBR(d){
  return d ? d.split('T')[0].split('-').reverse().join('/') : '-';
}
function dinheiro(v){
  return 'R$ ' + Number(v).toFixed(2).replace('.', ',');
}

// Nome, título e exercícios são texto digitado por gente:
// entram escapados pra ninguém injetar HTML na página dos outros
function esc(v){
  return String(v ?? '').replace(/[&<>"']/g, c => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[c]));
}

async function carregar(){
  let r = await fetch("/aluno/inicio", { headers: headersAuth() }).then(res => res.json());
  let a = r.aluno || {};
  let hoje = new Date().toISOString().split('T')[0];

  document.getElementById('saudacao').innerText = 'Oi, ' + (a.nome ? a.nome.split(' ')[0] : '') + '!';

  document.getElementById('meu-plano').innerHTML = a.plano_nome ? `
    <div class="linha"><span>Plano</span><b>${esc(a.plano_nome)}</b></div>
    <div class="linha"><span>Valor</span><b>${dinheiro(a.plano_valor)}</b></div>
    <div class="linha"><span>Desde</span><b>${dataBR(a.data_inicio)}</b></div>
    <div class="linha"><span>Status</span><span class="badge-ativo">${esc(a.status || '-')}</span></div>
  ` : '<p class="texto-vazio-aluno">Você ainda não tem plano. Fala com a recepção!</p>';

  document.getElementById('meus-pagamentos').innerHTML = r.pagamentos.length ? r.pagamentos.map(p => {
    let vencido = p.situacao === 'pendente' && p.data_vencimento && p.data_vencimento.split('T')[0] < hoje;
    let classe = p.situacao === 'pago' ? 'badge-ativo' : (vencido ? 'badge-atrasado' : 'badge-pendente');
    let texto = p.situacao === 'pago' ? 'pago' : (vencido ? 'vencido' : 'pendente');
    return `
    <div class="linha">
      <span>Vence ${dataBR(p.data_vencimento)} - ${dinheiro(p.valor)}</span>
      <span class="${classe}">${texto}</span>
    </div>`;
  }).join('') : '<p class="texto-vazio-aluno">Nenhum pagamento ainda.</p>';

  document.getElementById('meu-treino').innerHTML = r.treinos.length ? r.treinos.map(t => `
    <div class="treino-item">
      <div class="treino-topo">
        <b>${esc(t.titulo)}</b>
        <small>${dataBR(t.data_treino)}</small>
      </div>
      <p>${esc(t.exercicios || '')}</p>
    </div>
  `).join('') : '<p class="texto-vazio-aluno">Seu professor ainda não montou seu treino.</p>';
}
carregar();
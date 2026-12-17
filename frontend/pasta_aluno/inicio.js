const API_BASE = "http://127.0.0.1:8000";

function sair(){
  localStorage.removeItem("gymcontrol_token");
  localStorage.removeItem("gymcontrol_user");
  window.location.href = "/login.html";
}

function dataBR(d){
  return d ? d.split('T')[0].split('-').reverse().join('/') : '-';
}
function dinheiro(v){
  return 'R$ ' + Number(v).toFixed(2).replace('.', ',');
}

async function carregar(){
  let r = await fetch(`${API_BASE}/aluno/inicio`, { headers: headersAuth() }).then(res => res.json());
  let a = r.aluno || {};
  let hoje = new Date().toISOString().split('T')[0];

  document.getElementById('saudacao').innerText = 'Oi, ' + (a.nome ? a.nome.split(' ')[0] : '') + '!';

  document.getElementById('meu-plano').innerHTML = a.plano_nome ? `
    <div class="linha"><span>Plano</span><b>${a.plano_nome}</b></div>
    <div class="linha"><span>Valor</span><b>${dinheiro(a.plano_valor)}</b></div>
    <div class="linha"><span>Desde</span><b>${dataBR(a.data_inicio)}</b></div>
    <div class="linha"><span>Status</span><span class="badge-ativo">${a.status || '-'}</span></div>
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
    <div class="linha"><span><b>${t.titulo}</b><br>${t.exercicios || ''}</span><span>${dataBR(t.data_treino)}</span></div>
  `).join('') : '<p class="texto-vazio-aluno">Seu professor ainda não montou seu treino.</p>';
}
carregar();
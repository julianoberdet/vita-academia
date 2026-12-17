const API_BASE = "http://127.0.0.1:8000";
let todosPlanos = [];
function abrirForm(){ document.getElementById('form-plano').style.display = 'block'; }
function fecharForm(){ document.getElementById('form-plano').style.display = 'none'; document.getElementById('msg-form').innerText = ''; }
async function carregar(){
  let planos = await fetch(`${API_BASE}/planos`, { headers: headersAuth() }).then(r=>r.json());
  todosPlanos = planos;
  document.getElementById('subtitulo').innerText = planos.length + ' plano(s) cadastrados';
  renderizar(planos);
}
function renderizar(lista){
  document.getElementById('vazio').style.display = lista.length === 0 ? 'block' : 'none';
  document.getElementById('lista-planos').innerHTML = lista.map(p=>`
    <div class="plano">
      <h3>${p.nome}</h3>
      <h2>R$ ${Number(p.valor).toFixed(2).replace('.', ',')}</h2>
      <p>${p.duracao_dias} dias de duração</p>
      <p class="valor-dia">R$ ${(Number(p.valor)/Number(p.duracao_dias)).toFixed(2).replace('.', ',')} por dia</p>
      <button class="btn-vermelho" onclick="excluirPlano(${p.id})">Excluir</button>
    </div>
  `).join('');
}
function filtrar(){
  let t = document.getElementById('pesquisa').value.toLowerCase();
  renderizar(todosPlanos.filter(p => p.nome.toLowerCase().includes(t)));
}
async function salvarPlano(){
  let nome = document.getElementById('f-nome').value.trim();
  let valor = document.getElementById('f-valor').value;
  let dias = document.getElementById('f-dias').value;
  if(!nome || !valor || !dias){
    document.getElementById('msg-form').innerText = 'Preencha nome, valor e duração.';
    return;
  }
  // Manda exatamente o que o PlanoCreate espera: nome, valor, duracao_dias
  let r = await fetch(`${API_BASE}/planos`, {
    method: 'POST',
    headers: headersAuth({'Content-Type': 'application/json'}),
    body: JSON.stringify({ nome: nome, valor: Number(valor), duracao_dias: Number(dias) })
  });
  if(!r.ok){ document.getElementById('msg-form').innerText = 'Erro ao salvar. Tente de novo.'; return; }
  document.getElementById('f-nome').value = '';
  document.getElementById('f-valor').value = '';
  document.getElementById('f-dias').value = '';
  fecharForm();
  carregar();
}
async function excluirPlano(id){
  if(!confirm('Excluir este plano?')) return;
  await fetch(`${API_BASE}/planos/${id}`, { method: 'DELETE', headers: headersAuth() });
  carregar();
}
carregar();
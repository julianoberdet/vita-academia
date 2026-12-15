const API_BASE = "http://127.0.0.1:8000";

function carregarConfig(){
  let cfg = JSON.parse(localStorage.getItem('gymcontrol_config') || '{}');
  document.getElementById('cfg-nome').value = cfg.nome || 'GymControl';
  document.getElementById('cfg-telefone').value = cfg.telefone || '';
  document.getElementById('cfg-email').value = cfg.email || '';
  document.getElementById('cfg-endereco').value = cfg.endereco || '';
}

function salvarConfig(){
  let cfg = {
    nome: document.getElementById('cfg-nome').value.trim(),
    telefone: document.getElementById('cfg-telefone').value.trim(),
    email: document.getElementById('cfg-email').value.trim(),
    endereco: document.getElementById('cfg-endereco').value.trim()
  };
  localStorage.setItem('gymcontrol_config', JSON.stringify(cfg));
  document.getElementById('msg-config').innerText = '✅ Salvo com sucesso!';
  setTimeout(() => document.getElementById('msg-config').innerText = '', 3000);
}

async function carregarInfo(){
  try {
    let r = await fetch(`${API_BASE}/dashboard/resumo`).then(res => res.json());
    document.getElementById('info-banco').innerText = 
      `📊 ${r.alunos_ativos} alunos ativos | R$ ${Number(r.total_recebido).toFixed(2).replace('.', ',')} recebidos | ${r.vencimentos_hoje} vencimento(s) hoje`;
  } catch(e){
    document.getElementById('info-banco').innerText = '⚠️ API offline - liga o uvicorn';
  }
}

carregarConfig();
carregarInfo();
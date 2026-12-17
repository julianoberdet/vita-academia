const API_BASE = "http://127.0.0.1:8000";

async function carregar(){
  let r = await fetch(`${API_BASE}/relatorios`, { headers: headersAuth() }).then(res => res.json());

  document.getElementById('total-alunos').innerText = r.total_alunos;
  document.getElementById('info-alunos').innerText = r.alunos_ativos + ' ativos';

  document.getElementById('total-mes').innerText = 'R$ ' + Number(r.total_mes).toFixed(2).replace('.', ',');
  document.getElementById('info-mes').innerText = 'neste mês';

  document.getElementById('total-geral').innerText = 'R$ ' + Number(r.total_geral).toFixed(2).replace('.', ',');
  document.getElementById('info-geral').innerText = r.qtd_pago + ' pagamento(s) pagos';

  document.getElementById('total-pendente').innerText = 'R$ ' + Number(r.total_pendente).toFixed(2).replace('.', ',');
  document.getElementById('info-pendente').innerText = r.qtd_pendente + ' pagamento(s) pendente(s)';

  document.getElementById('lista-planos').innerHTML = r.por_plano.map(p => 
    `<tr><td>${p.plano}</td><td>${p.qtd}</td></tr>`
  ).join('');

  document.getElementById('texto-pagamentos').innerText = 
    `${r.qtd_pago} pago(s) / ${r.qtd_pendente} pendente(s)`;
}
carregar();
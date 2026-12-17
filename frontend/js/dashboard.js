const API_BASE = "http://127.0.0.1:8000";

// Carrega cards, alunos, planos e receita a partir da API
async function carregar(){
  let resumo = await fetch(`${API_BASE}/dashboard/resumo`, { headers: headersAuth() }).then(r=>r.json());
  let a = await fetch(`${API_BASE}/alunos`, { headers: headersAuth() }).then(r=>r.json());
  let planos = await fetch(`${API_BASE}/planos`, { headers: headersAuth() }).then(r=>r.json());
  let pags = await fetch(`${API_BASE}/pagamentos`, { headers: headersAuth() }).then(r=>r.json());

  // Cards
  document.getElementById('total-alunos').innerText = resumo.alunos_ativos;
  document.getElementById('total-pendentes').innerText = 'R$ ' + Number(resumo.pagamentos_atrasados).toFixed(2).replace('.', ',');
  document.getElementById('total-hoje').innerText = resumo.vencimentos_hoje;
  document.getElementById('info-alunos').innerText = resumo.alunos_ativos + ' alunos cadastrados';
  document.getElementById('info-atrasados').innerText = resumo.pagamentos_atrasados == 0 ? 'Nenhum atraso' : 'Valor em atraso';
  document.getElementById('info-hoje').innerText = resumo.vencimentos_hoje == 0 ? 'Nenhum vencimento hoje' : resumo.vencimentos_hoje + ' vencimento(s) hoje';

  // plano_id -> nome do plano. Se plano_id for null, exibe "Sem plano"
  let mapaPlano = {};
  planos.forEach(pl => mapaPlano[pl.id] = pl.nome);

  document.getElementById('lista-alunos').innerHTML = a.map(x=>{
    let nomePlano = x.plano_id ? (mapaPlano[x.plano_id] || 'Plano ' + x.plano_id) : 'Sem plano';
    let badge = x.plano_id ? '<span class="badge">Ativo</span>' : '<span class="badge-cinza">Sem plano</span>';
    return `<tr><td><div class="celula-aluno">${avatarHTML(x.nome)}${x.nome}</div></td><td>${nomePlano}</td><td>${badge}</td></tr>`;
  }).join('');

  // Receita: apenas situacao='pago' (minúsculo), agrupado por mês de data_pagamento
  let pagos = pags.filter(p => p.situacao === 'pago');
  let totalPago = pagos.reduce((s,p)=> s + Number(p.valor), 0);
  document.getElementById('texto-receita').innerText = pagos.length === 0
    ? 'Nenhum pagamento recebido ainda.'
    : 'Total recebido: R$ ' + totalPago.toFixed(2).replace('.', ',') + ' em ' + pagos.length + ' pagamento(s)';

  let porMes = {};
  pagos.forEach(p=>{
    let mes = p.data_pagamento ? p.data_pagamento.slice(0,7) : 'sem-data';
    porMes[mes] = (porMes[mes] || 0) + Number(p.valor);
  });
  let meses = Object.keys(porMes).slice(-6);
  let max = Math.max(...Object.values(porMes), 1);
  document.getElementById('grafico-receita').innerHTML = meses.length === 0
    ? '<div class="barra-vazia">Sem dados</div>'
    : meses.map(m=>{
        let h = Math.max(5, Math.round(porMes[m]/max*100));
        return `<div style="height:${h}%">R$ ${porMes[m].toFixed(0)}<br>${m}</div>`;
      }).join('');
}
carregar();
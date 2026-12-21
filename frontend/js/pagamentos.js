const API_BASE = "http://127.0.0.1:8000";
let listaAlunos = [];
let listaPagamentos = [];
let filtroAtual = 'pendente';   // a tela abre nos pendentes
let buscaAtual = '';

// ---------- Utilidades ----------
function escaparHTML(texto) {
  return String(texto ?? '').replace(/[&<>"']/g, c => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[c]));
}
function normalizar(texto) {
  return String(texto ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
}
function hojeLocal() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}
function dataISO(valor) {
  return valor ? String(valor).split('T')[0] : '';
}
function formatarValor(valor) {
  return 'R$ ' + (Number(valor) || 0).toFixed(2).replace('.', ',');
}
async function tratarResposta(res) {
  if (res.status === 401 || res.status === 403) {
    alert('Sessão expirada ou sem permissão. Faça login de novo.');
    if (typeof sair === 'function') sair();
    throw new Error('sem permissao');
  }
  if (!res.ok) throw new Error('erro ' + res.status);
  return res;
}

// Abrir / fechar modal
function abrirModal() {
  document.getElementById('modal').classList.add('open');
  document.getElementById('infoPlano').textContent = '';
  document.getElementById('inputDescricao').value = '';
}
function fecharModal() { document.getElementById('modal').classList.remove('open'); }

// Carrega alunos e pagamentos da API
async function carregar() {
  try {
    const resAlunos = await tratarResposta(await fetch(`${API_BASE}/alunos`, { headers: headersAuth() }));
    listaAlunos = await resAlunos.json();
    const select = document.getElementById('selectAluno');
    select.innerHTML = '<option value="">Selecione o aluno...</option>';
    listaAlunos.forEach(a => {
      const opt = document.createElement('option');
      opt.value = a.id;
      opt.textContent = a.nome + (a.plano_nome ? ' - ' + a.plano_nome : '');
      select.appendChild(opt);
    });
    const resPag = await tratarResposta(await fetch(`${API_BASE}/pagamentos`, { headers: headersAuth() }));
    listaPagamentos = await resPag.json();
    atualizarCards();
    renderPagamentos();
  } catch (e) {
    if (e.message !== 'sem permissao') alert('Erro ao carregar pagamentos.');
  }
}

// Cards sempre da lista COMPLETA, nunca do filtro
function atualizarCards() {
  const hoje = hojeLocal();
  let totalRecebido = 0, totalAtrasado = 0, qtdPago = 0, vencHoje = 0, qtdAtrasado = 0;
  listaPagamentos.forEach(p => {
    const venc = dataISO(p.data_vencimento);
    if (p.situacao === 'pago') { totalRecebido += Number(p.valor) || 0; qtdPago++; }
    if (p.situacao === 'pendente' && venc && venc < hoje) { totalAtrasado += Number(p.valor) || 0; qtdAtrasado++; }
    if (p.situacao === 'pendente' && venc === hoje) { vencHoje++; }
  });
  document.getElementById('totalRecebido').textContent = formatarValor(totalRecebido);
  document.getElementById('qtdPago').textContent = qtdPago + ' pagamentos';
  document.getElementById('totalAtrasado').textContent = formatarValor(totalAtrasado);
  document.getElementById('qtdAtrasado').textContent = qtdAtrasado + ' em atraso';
  document.getElementById('vencHoje').textContent = vencHoje;
}

// Botões de filtro e busca
function filtrarPagamentos(filtro, botao) {
  filtroAtual = filtro;
  document.querySelectorAll('.btn-filtro').forEach(b => b.classList.remove('ativo'));
  if (botao) botao.classList.add('ativo');
  renderPagamentos();
}
function buscarPagamento(texto) {
  buscaAtual = normalizar(texto);
  renderPagamentos();
}

// Aplica filtro + busca + ordenação
// Pendentes = ainda vai vencer | Atrasados = venceu e não pagou
function pagamentosVisiveis() {
  const hoje = hojeLocal();
  let lista = listaPagamentos.filter(p => {
    const venc = dataISO(p.data_vencimento);
    const atrasado = p.situacao === 'pendente' && venc && venc < hoje;
    if (filtroAtual === 'atrasado' && !atrasado) return false;
    if (filtroAtual === 'pendente' && (p.situacao !== 'pendente' || atrasado)) return false;
    if (filtroAtual === 'pago' && p.situacao !== 'pago') return false;
    if (buscaAtual && !normalizar(p.aluno_nome).includes(buscaAtual)) return false;
    return true;
  });
  lista.sort((a, b) => {
    const va = dataISO(a.data_vencimento) || '9999-12-31';
    const vb = dataISO(b.data_vencimento) || '9999-12-31';
    // Pagos: mais recente primeiro. Pendentes/Atrasados: quem vence antes, primeiro.
    return filtroAtual === 'pago' ? vb.localeCompare(va) : va.localeCompare(vb);
  });
  return lista;
}

// Monta a tabela
function renderPagamentos() {
  const tbody = document.getElementById('tbodyPagamentos');
  tbody.innerHTML = '';
  const hoje = hojeLocal();
  const pags = pagamentosVisiveis();

  if (pags.length === 0) {
    const tr = document.createElement('tr');
    tr.innerHTML = `<td colspan="5" class="linha-vazia">Nenhum pagamento aqui.</td>`;
    tbody.appendChild(tr);
    return;
  }

  pags.forEach(p => {
    const id = Number(p.id);
    const venc = dataISO(p.data_vencimento);
    const vencBR = venc ? venc.split('-').reverse().join('/') : '-';
    let acao = '';
    // Pago NÃO tem Excluir: histórico não se apaga, só estorna
    if (p.situacao === 'pago') {
      acao = `<button class="btn-acao cinza" onclick="estornarPagamento(${id})">↩ Estornar</button>`;
    } else {
      acao = `<button class="btn-acao verde" onclick="darBaixa(${id})">✓ Dar Baixa</button><button class="btn-acao laranja" onclick="excluirPagamento(${id})">Excluir</button>`;
    }
    let badge = '';
    if (p.situacao === 'pago') {
      badge = `<span class="badge">pago</span>`;
    } else if (venc && venc < hoje) {
      badge = `<span class="badge-atrasado">atrasado</span>`;
    } else {
      badge = `<span class="badge-pendente">pendente</span>`;
    }
    const tr = document.createElement('tr');
    tr.innerHTML = `<td><div class="celula-aluno">${avatarHTML(escaparHTML(p.aluno_nome || ''))}${escaparHTML(p.aluno_nome || '-')}</div></td><td>${formatarValor(p.valor)}</td><td>${vencBR}</td><td>${badge}</td><td>${acao}</td>`;
    tbody.appendChild(tr);
  });
}

// Quando escolhe o aluno, já preenche tudo pelo plano dele
document.getElementById('selectAluno').addEventListener('change', (e) => {
  const alunoId = parseInt(e.target.value);
  const aluno = listaAlunos.find(a => a.id === alunoId);
  const info = document.getElementById('infoPlano');
  if (!aluno) { info.textContent = ''; return; }
  if (!aluno.plano_nome) {
    info.textContent = 'Aluno sem plano - preenche valor e vencimento na mão';
    return;
  }
  const dias = aluno.plano_duracao_dias || 30;
  const inicioStr = dataISO(aluno.data_inicio) || hojeLocal();
  const venc = new Date(inicioStr + 'T12:00:00');
  venc.setDate(venc.getDate() + dias);
  const vencISO = `${venc.getFullYear()}-${String(venc.getMonth() + 1).padStart(2, '0')}-${String(venc.getDate()).padStart(2, '0')}`;
  const vencBR = vencISO.split('-').reverse().join('/');
  const inicioBR = inicioStr.split('-').reverse().join('/');
  info.textContent = `Início: ${inicioBR} - Plano: ${aluno.plano_nome} - ${formatarValor(aluno.plano_valor)} - ${dias} dias - Vence em ${vencBR}`;
  document.getElementById('inputValor').value = aluno.plano_valor;
  document.getElementById('inputVencimento').value = vencISO;
  document.getElementById('inputDescricao').value = `Mensalidade - ${aluno.plano_nome}`;
});

// Salva novo pagamento
async function salvarPagamento() {
  const aluno_id = parseInt(document.getElementById('selectAluno').value);
  const valor = parseFloat(document.getElementById('inputValor').value);
  const data_vencimento = document.getElementById('inputVencimento').value || null;
  const situacao = document.getElementById('selectSituacao').value;
  const descricao = document.getElementById('inputDescricao').value.trim() || null;
  if (!aluno_id || !valor || valor <= 0) { alert('Escolha o aluno e um valor maior que zero'); return; }
  if (!data_vencimento) { alert('Escolha a data de vencimento'); return; }
  try {
    await tratarResposta(await fetch(`${API_BASE}/pagamentos`, {
      method: "POST",
      headers: headersAuth({ "Content-Type": "application/json" }),
      body: JSON.stringify({ aluno_id, valor, data_vencimento, data_pagamento: situacao === 'pago' ? hojeLocal() : null, situacao, descricao })
    }));
    fecharModal();
    carregar();
  } catch (e) {
    if (e.message !== 'sem permissao') alert('Erro ao salvar. Tente de novo');
  }
}

// Dar Baixa = pendente -> pago (o servidor cria o próximo sozinho)
// Estornar = pago -> pendente
// Excluir = só pendente lançado errado
async function darBaixa(id) {
  const p = listaPagamentos.find(x => Number(x.id) === id);
  if (!p) return;
  try {
    await tratarResposta(await fetch(`${API_BASE}/pagamentos/${id}`, {
      method: "PUT",
      headers: headersAuth({ "Content-Type": "application/json" }),
      body: JSON.stringify({ aluno_id: p.aluno_id, valor: p.valor, data_vencimento: dataISO(p.data_vencimento) || null, data_pagamento: hojeLocal(), situacao: "pago", descricao: p.descricao })
    }));
    carregar();
  } catch (e) {
    if (e.message !== 'sem permissao') alert('Erro ao dar baixa.');
  }
}
async function estornarPagamento(id) {
  const p = listaPagamentos.find(x => Number(x.id) === id);
  if (!p) return;
  if (!confirm('Estornar esse pagamento? Ele volta pra pendente. Atenção: o próximo pagamento que foi criado na baixa continua existindo.')) return;
  try {
    await tratarResposta(await fetch(`${API_BASE}/pagamentos/${id}`, {
      method: "PUT",
      headers: headersAuth({ "Content-Type": "application/json" }),
      body: JSON.stringify({ aluno_id: p.aluno_id, valor: p.valor, data_vencimento: dataISO(p.data_vencimento) || null, data_pagamento: null, situacao: "pendente", descricao: p.descricao })
    }));
    carregar();
  } catch (e) {
    if (e.message !== 'sem permissao') alert('Erro ao estornar.');
  }
}
async function excluirPagamento(id) {
  const p = listaPagamentos.find(x => Number(x.id) === id);
  if (!p || p.situacao === 'pago') return;
  if (!confirm('Excluir esse pagamento pendente?')) return;
  try {
    await tratarResposta(await fetch(`${API_BASE}/pagamentos/${id}`, { method: "DELETE", headers: headersAuth() }));
    carregar();
  } catch (e) {
    if (e.message !== 'sem permissao') alert('Erro ao excluir.');
  }
}
carregar();
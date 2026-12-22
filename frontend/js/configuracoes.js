const API_BASE = "http://127.0.0.1:8000";

const ICONE_OK = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" style="width:16px;height:16px;vertical-align:-3px;margin-right:6px"><path d="M20 6L9 17l-5-5"/></svg>';
const ICONE_ERRO = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="width:16px;height:16px;vertical-align:-3px;margin-right:6px"><circle cx="12" cy="12" r="9"/><path d="M12 8v4M12 16h.01"/></svg>';
const ICONE_GRAFICO = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="width:16px;height:16px;vertical-align:-3px;margin-right:6px"><path d="M3 3v18h18"/><path d="M7 16l4-5 3 3 5-6"/></svg>';

function mostrarMsg(texto, ok){
  const msg = document.getElementById('msg-config');
  msg.style.color = ok ? '#059669' : '#b91c1c';
  msg.innerHTML = (ok ? ICONE_OK : ICONE_ERRO) + texto;
}

async function carregarConfig(){
  try {
    let r = await fetch(`${API_BASE}/configuracoes`, { headers: headersAuth() });
    if(!r.ok) throw new Error();
    let cfg = await r.json();
    document.getElementById('cfg-nome').value = cfg.nome || '';
    document.getElementById('cfg-telefone').value = cfg.telefone || '';
    document.getElementById('cfg-email').value = cfg.email || '';
    document.getElementById('cfg-endereco').value = cfg.endereco || '';
  } catch(e){
    mostrarMsg('Não consegui carregar as configurações.', false);
  }
}

async function salvarConfig(){
  const btn = document.getElementById('btn-salvar-config');
  let cfg = {
    nome: document.getElementById('cfg-nome').value.trim(),
    telefone: document.getElementById('cfg-telefone').value.trim() || null,
    email: document.getElementById('cfg-email').value.trim() || null,
    endereco: document.getElementById('cfg-endereco').value.trim() || null
  };
  if(cfg.nome.length < 2){ mostrarMsg('Informe o nome da academia.', false); return; }
  if(cfg.email && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(cfg.email)){
    mostrarMsg('Esse e-mail não parece válido.', false); return;
  }

  btn.disabled = true;
  btn.innerText = 'Salvando...';
  try {
    let r = await fetch(`${API_BASE}/configuracoes`, {
      method: 'PUT',
      headers: headersAuth({'Content-Type':'application/json'}),
      body: JSON.stringify(cfg)
    });
    let dados = await r.json().catch(() => ({}));
    if(!r.ok){
      let detalhe = Array.isArray(dados.detail) ? dados.detail[0].msg : dados.detail;
      mostrarMsg(detalhe || 'Não consegui salvar. Tenta de novo.', false);
      return;
    }
    mostrarMsg('Configurações salvas.', true);
    setTimeout(() => document.getElementById('msg-config').innerHTML = '', 3000);
  } catch(e){
    mostrarMsg('Erro ao conectar com o servidor.', false);
  } finally {
    btn.disabled = false;
    btn.innerText = 'Salvar';
  }
}

async function carregarInfo(){
  const info = document.getElementById('info-banco');
  try {
    let r = await fetch(`${API_BASE}/dashboard/resumo`, { headers: headersAuth() });
    if(!r.ok) throw new Error();
    let dados = await r.json();
    info.innerHTML = ICONE_GRAFICO +
      `${dados.alunos_ativos} alunos ativos | R$ ${Number(dados.total_recebido).toFixed(2).replace('.', ',')} recebidos | ${dados.vencimentos_hoje} vencimento(s) hoje`;
  } catch(e){
    info.innerHTML = ICONE_ERRO + 'Não consegui carregar os dados do sistema.';
  }
}

carregarConfig();
carregarInfo();
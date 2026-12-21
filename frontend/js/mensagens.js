const API_BASE = "http://127.0.0.1:8000";

async function carregar(){
  let alunos = await fetch(`${API_BASE}/alunos`, { headers: headersAuth() }).then(r => r.json());
  let pags = await fetch(`${API_BASE}/pagamentos`, { headers: headersAuth() }).then(r => r.json());

  let mapa = {};
  alunos.forEach(a => mapa[a.id] = a);

  // HOJE no formato YYYY-MM-DD
  let hoje = new Date().toISOString().split('T')[0];

  // SÓ mostra quem tá pendente E já venceu (vencimento < hoje OU = hoje)
  let dev = pags.filter(p => {
    if(p.situacao !== 'pendente') return false;
    if(!p.data_vencimento) return false;
    let venc = p.data_vencimento.split('T')[0];
    return venc <= hoje;
  });

  let total = dev.reduce((s,p) => s + Number(p.valor), 0);

  document.getElementById('total-devendo').innerText = dev.length;
  document.getElementById('info-devendo').innerText = dev.length + ' pagamento(s) em atraso';
  document.getElementById('total-pendente').innerText = 'R$ ' + total.toFixed(2).replace('.', ',');
  document.getElementById('vazio').style.display = dev.length === 0 ? 'block' : 'none';

  document.getElementById('lista-mensagens').innerHTML = dev.map(p => {
    let a = mapa[p.aluno_id] || {};
    let venc = p.data_vencimento ? p.data_vencimento.split('T')[0].split('-').reverse().join('/') : '-';
    let msg = `Oi ${a.nome || ''}! Tudo bem? Aqui é da academia GymControl. Sua mensalidade de R$ ${Number(p.valor).toFixed(2).replace('.', ',')} venceu em ${venc}. Consegue acertar essa semana? Obrigado!`;
    return `
    <div class="plano" style="text-align:left">
      <h3>${a.nome || 'Aluno ' + p.aluno_id}</h3>
      <p>📱 ${a.telefone || 'sem telefone'} - Venceu: ${venc} - R$ ${Number(p.valor).toFixed(2).replace('.', ',')}</p>
      <p style="background:#f0f0f0; padding:10px; border-radius:8px; font-size:14px">${msg}</p>
      <button class="btn" onclick="copiarMsg(this)">📋 Copiar Mensagem</button>
      <button class="btn-cinza" onclick="abrirZap('${a.telefone || ''}', \`${msg}\`)"><img src="https://cdn.simpleicons.org/whatsapp/25D366" width="18" height="18" style="vertical-align:-3px"> Abrir WhatsApp</button>
    </div>`;
  }).join('');
}

function copiarMsg(btn){
  let texto = btn.parentElement.querySelector('p:nth-child(3)').innerText;
  navigator.clipboard.writeText(texto);
  btn.innerText = '✅ Copiado!';
  setTimeout(() => btn.innerText = '📋 Copiar Mensagem', 2000);
}

function abrirZap(tel, msg){
  let num = tel.replace(/\D/g, '');
  if(!num){ alert('Aluno sem telefone cadastrado'); return; }
  // Só bota o 55 se ainda não tiver (evita virar 5555...)
  if(!(num.startsWith('55') && num.length >= 12)) num = '55' + num;
  window.open(`https://wa.me/${num}?text=${encodeURIComponent(msg)}`, '_blank');
}

carregar();
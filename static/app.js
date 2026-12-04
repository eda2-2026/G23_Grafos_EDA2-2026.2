const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const api = (u, b) => fetch(u, b ? {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(b)} : {}).then(r => r.json());
const minhas = () => JSON.parse(localStorage.getItem("minhas") || "{}");
const jaAjudou = () => JSON.parse(localStorage.getItem("ajudei") || "[]");
const estrelas = n => "★".repeat(Math.round(n||0)) + "☆".repeat(5 - Math.round(n||0));
let DISC = [], DUV = [], filtro = "", abertas = new Set(), tt;
function toast(msg, erro){ const t = $("toast"); t.textContent = msg; t.className = "on" + (erro ? " erro" : ""); clearTimeout(tt); tt = setTimeout(() => t.className = "", 3800); }

/* ---------- abas ---------- */
const ABAS = ["mural","rede","disciplinas","avisos"];
function aba(){
  const a = ABAS.includes(location.hash.slice(1)) ? location.hash.slice(1) : "mural";
  ABAS.forEach(x => $("aba-"+x).hidden = x !== a);
  document.querySelectorAll("nav a").forEach(l => l.classList.toggle("on", l.dataset.aba === a));
  if(a === "rede") redeCarregar();
}
window.onhashchange = aba;

/* ---------- seletor de disciplina (combobox) ---------- */
function combo(root, onPick){
  const inp = root.querySelector("input"), lista = root.querySelector(".combo-list"), limpa = root.querySelector(".limpa");
  const mostrar = () => {
    const q = inp.value.toLowerCase().replace(/ · /g, " ");
    const itens = DISC.filter(d => (d.codigo + " " + d.nome).toLowerCase().includes(q)).slice(0, 40);
    lista.innerHTML = itens.map(d => `<div class="opt" data-c="${d.codigo}"><b>${d.codigo}</b><span>${esc(d.nome)}</span><small>${d.duvidas} dúvida(s)</small></div>`).join("") || `<div class="opt">Nenhuma disciplina encontrada</div>`;
    lista.hidden = false;
  };
  root.pick = c => {
    const d = DISC.find(x => x.codigo === c);
    inp.value = d ? `${d.codigo} · ${d.nome}` : ""; root.dataset.cod = d ? c : ""; lista.hidden = true;
    if(limpa) limpa.hidden = !d; onPick && onPick(root.dataset.cod);
  };
  inp.onfocus = () => { inp.select(); mostrar(); };
  inp.oninput = () => { root.dataset.cod = ""; if(limpa) limpa.hidden = !inp.value; mostrar(); if(!inp.value && onPick) onPick(""); };
  inp.onblur = () => setTimeout(() => { lista.hidden = true; if(!root.dataset.cod && onPick && limpa) { inp.value = ""; limpa.hidden = true; } }, 150);
  lista.onmousedown = e => { const o = e.target.closest(".opt[data-c]"); if(o){ e.preventDefault(); root.pick(o.dataset.c); } };
  if(limpa) limpa.onclick = () => root.pick("");
}

/* ---------- mural ---------- */
function chips(){
  const top = DISC.filter(d => d.duvidas > 0).sort((a, b) => b.duvidas - a.duvidas).slice(0, 8);
  const total = DISC.reduce((s, d) => s + d.duvidas, 0);
  $("chips").innerHTML = `<button class="chip ${!filtro ? "on" : ""}" data-c="">Todas<i>${total}</i></button>` +
    top.map(d => `<button class="chip ${filtro === d.codigo ? "on" : ""}" data-c="${d.codigo}">${d.codigo}<i>${d.duvidas}</i></button>`).join("");
}
$("chips").onclick = e => { const b = e.target.closest(".chip"); if(b) $("cFiltro").pick(b.dataset.c); };

async function mural(){
  DUV = await api("/api/duvidas" + (filtro ? "?disciplina=" + filtro : ""));
  $("contaMural").textContent = `${DUV.length} dúvida(s) no mural`;
  chips();
  $("mural").innerHTML = DUV.length ? DUV.map(d => `
   <article class="nota" data-id="${d.id}">
    <div class="cab"><span class="badge">${d.disciplina}</span><b>${esc(d.nome_disciplina)}</b></div>
    <p>${esc(d.texto)}</p>
    <div class="sub">${d.criado} · anônimo</div>
    <div class="acoes" style="margin-top:10px">
     <button class="verde b-ajudar" ${jaAjudou().includes(d.id) ? "disabled" : ""}>Consigo ajudar · ${d.ajudantes}</button>
     <button class="leve b-conv">${abertas.has(d.id) ? "Ocultar" : "Responder"} · ${d.respostas.length}</button>
     ${minhas()[d.id] ? `<button class="perigo b-apagar">Apagar minha dúvida</button>` : ""}
    </div>
    ${abertas.has(d.id) ? `<div class="conversa">${d.respostas.map(x => `<div class="resp">${esc(x.texto)} <span class="sub">${x.criado}</span></div>`).join("")}
      <div class="linha"><input placeholder="Escreva uma resposta" maxlength="1000"><button class="b-resp">Enviar</button></div></div>` : ""}
   </article>`).join("") : `<div class="card vazio">Nenhuma dúvida${filtro ? " nesta disciplina" : ""} ainda. Seja o primeiro a perguntar.</div>`;
}
$("mural").onclick = async e => {
  const nota = e.target.closest(".nota"); if(!nota) return; const id = +nota.dataset.id;
  if(e.target.classList.contains("b-ajudar")){
    await api(`/api/duvidas/${id}/ajudar`, {}); localStorage.setItem("ajudei", JSON.stringify([...jaAjudou(), id])); toast("Obrigado por se oferecer para ajudar."); mural();
  } else if(e.target.classList.contains("b-apagar")){
    if(!confirm("Apagar esta dúvida e todas as respostas? Não dá para desfazer.")) return;
    const r = await api(`/api/duvidas/${id}/apagar`, {token:minhas()[id]});
    if(r.erro) return toast(r.erro, true);
    const m = minhas(); delete m[id]; localStorage.setItem("minhas", JSON.stringify(m));
    toast("Dúvida apagada."); await carregar(); mural(); stats(); if(!$("aba-rede").hidden) redeCarregar();
  } else if(e.target.classList.contains("b-conv")){
    abertas.has(id) ? abertas.delete(id) : abertas.add(id); mural();
  } else if(e.target.classList.contains("b-resp")){
    const t = nota.querySelector("input").value; if(t.trim().length < 2) return toast("Escreva uma resposta.", true);
    await api(`/api/duvidas/${id}/respostas`, {texto:t}); toast("Resposta publicada."); mural();
  }
};

/* ---------- nova dúvida ---------- */
$("abrirDuvida").onclick = () => { $("dlgDuvida").showModal(); };
$("fechaDuvida").onclick = () => $("dlgDuvida").close();
$("btnDuvida").onclick = async () => {
  const r = await api("/api/duvidas", {disciplina:$("cNova").dataset.cod || "", texto:$("dTexto").value, email:$("dEmail").value});
  if(r.erro) return toast(r.erro, true);
  const m = minhas(); m[r.id] = r.token_apagar; localStorage.setItem("minhas", JSON.stringify(m));
  $("dlgDuvida").close(); $("dTexto").value = ""; $("cNova").pick("");
  toast("Dúvida publicada no mural." + (r.avisados ? ` ${r.avisados} possível(is) ajudante(s) avisado(s).` : "") + (r.autor_notificado ? " Enviamos um e-mail de confirmação; você será avisado das respostas." : (r.email_aviso ? " " + r.email_aviso : "")), !!r.email_aviso);
  await carregar(); mural(); stats();
};

async function stats(){
  const s = await api("/api/stats");
  $("stats").innerHTML = [["disciplinas", s.disciplinas], ["turmas em 2026.2", s.turmas], ["dúvidas", s.duvidas], ["avaliações", s.avaliacoes]]
    .map(([l, n]) => `<div class="stat"><b>${n}</b><span>${l}</span></div>`).join("");
}

/* ---------- rede (grafo) ---------- */
const cv = $("rede"), ctx = cv.getContext("2d");
let N = [], E = [], ix = {}, adj = {}, sel = null, hov = null, arrasta = null, quente = 0, W = 800, H = 520;
const COR = {disciplina:"#00963f", docente:"#003366", duvida:"#f5b700", assinante:"#ffffff"};
const RAIO = {disciplina:13, docente:9, duvida:7, assinante:7};
function ajusta(){ const r = cv.getBoundingClientRect(), dpr = devicePixelRatio || 1; W = r.width; H = r.height; cv.width = W * dpr; cv.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0); }
async function redeCarregar(){
  ajusta();
  const g = await api("/api/grafo"), velho = ix; ix = {}; adj = {};
  N = g.nos.map(n => { const o = velho[n.id] || {x:W/2 + (Math.random()-.5)*200, y:H/2 + (Math.random()-.5)*200, vx:0, vy:0}; Object.assign(o, n); ix[n.id] = o; adj[n.id] = []; return o; });
  E = g.arestas.map(e => { adj[e.a].push(e.b); adj[e.b].push(e.a); return {a:ix[e.a], b:ix[e.b], tipo:e.tipo}; });
  $("redeVazia").hidden = N.length > 0; quente = 400; if(sel && !ix[sel]) sel = null;
  info();
}
function fisica(){
  for(const a of N) for(const b of N){ if(a === b) continue;
    const dx = a.x-b.x, dy = a.y-b.y, d = Math.hypot(dx, dy) || 1, f = 3200/(d*d); a.vx += dx/d*f; a.vy += dy/d*f; }
  for(const e of E){ const dx = e.b.x-e.a.x, dy = e.b.y-e.a.y, d = Math.hypot(dx, dy) || 1, f = (d - (e.tipo === "ensina" ? 120 : 70)) * 0.03;
    e.a.vx += dx/d*f; e.a.vy += dy/d*f; e.b.vx -= dx/d*f; e.b.vy -= dy/d*f; }
  for(const n of N){ if(n === arrasta) continue; n.vx += (W/2 - n.x)*0.004; n.vy += (H/2 - n.y)*0.004;
    n.x += n.vx*0.5; n.y += n.vy*0.5; n.vx *= .6; n.vy *= .6; n.x = Math.max(16, Math.min(W-16, n.x)); n.y = Math.max(16, Math.min(H-16, n.y)); }
}
function desenha(){
  if(quente-- > 0) fisica();
  ctx.clearRect(0, 0, W, H);
  const foco = sel || hov, viz = foco ? new Set([foco, ...adj[foco]]) : null;
  for(const e of E){ const on = !viz || (viz.has(e.a.id) && viz.has(e.b.id) && (e.a.id === foco || e.b.id === foco));
    ctx.globalAlpha = on ? 1 : .12; ctx.strokeStyle = e.tipo === "ensina" ? "#003366" : e.tipo === "ajuda" ? "#0a4d94" : "#d99f00";
    ctx.lineWidth = on && foco ? 2.4 : 1.4; ctx.setLineDash(e.tipo === "ajuda" ? [4,3] : []);
    ctx.beginPath(); ctx.moveTo(e.a.x, e.a.y); ctx.lineTo(e.b.x, e.b.y); ctx.stroke(); }
  ctx.setLineDash([]);
  for(const n of N){ ctx.globalAlpha = !viz || viz.has(n.id) ? 1 : .2;
    ctx.beginPath(); ctx.arc(n.x, n.y, RAIO[n.tipo] + (n.id === sel ? 3 : 0), 0, 7); ctx.fillStyle = COR[n.tipo]; ctx.fill();
    ctx.lineWidth = n.tipo === "assinante" ? 2 : 1.5; ctx.strokeStyle = n.tipo === "assinante" ? "#0a4d94" : "#fff"; ctx.stroke();
    const rot = n.tipo === "disciplina" ? n.id.slice(5) : (n.tipo === "docente" ? n.nome.split(" ")[0] : (n.id === foco ? n.nome.slice(0, 40) : ""));
    if(rot){ ctx.fillStyle = "#1a2433"; ctx.font = "600 11px system-ui"; ctx.fillText(rot, n.x + RAIO[n.tipo] + 4, n.y + 4); } }
  ctx.globalAlpha = 1; requestAnimationFrame(desenha);
}
const pos = e => { const r = cv.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
const achar = (x, y) => [...N].reverse().find(n => Math.hypot(n.x-x, n.y-y) <= RAIO[n.tipo] + 5);
cv.onmousedown = e => { const n = achar(...pos(e)); if(n){ arrasta = n; sel = n.id; quente = 200; info(); cv.style.cursor = "grabbing"; } else { sel = null; info(); } };
cv.onmousemove = e => { const [x, y] = pos(e); if(arrasta){ arrasta.x = x; arrasta.y = y; quente = 60; } const n = achar(x, y); hov = n ? n.id : null; if(!arrasta) cv.style.cursor = n ? "pointer" : "grab"; };
window.onmouseup = () => { arrasta = null; cv.style.cursor = "grab"; };
cv.onmouseleave = () => hov = null;
window.onresize = () => { if(!$("aba-rede").hidden) ajusta(); };
function distancias(origem){ const d = {[origem]:0}, f = [origem]; while(f.length){ const n = f.shift(); if(d[n] >= 4) continue; for(const v of adj[n]) if(!(v in d)){ d[v] = d[n]+1; f.push(v); } } return d; }
function info(){
  const n = ix[sel]; if(!n){ $("redeInfo").textContent = "Clique em um nó para ver detalhes."; return; }
  if(n.tipo === "duvida"){
    const d = distancias(n.id), mesma = Object.entries(d).filter(([k, v]) => k.startsWith("sub:") && v === 2).length, via = Object.entries(d).filter(([k, v]) => k.startsWith("sub:") && v === 4).length;
    $("redeInfo").innerHTML = `<b>Dúvida:</b> ${esc(n.nome)}<br><span class="sub">Caminho da busca: dúvida, disciplina, ajudantes. Ajudantes na mesma disciplina: <b>${mesma}</b>. Via professor em comum: <b>${via}</b>.</span>`;
  } else if(n.tipo === "disciplina"){
    const v = adj[n.id], c = t => v.filter(x => x.startsWith(t)).length;
    $("redeInfo").innerHTML = `<b>${n.id.slice(5)} · ${esc(n.nome)}</b><br><span class="sub">${c("duv:")} dúvida(s) · ${c("sub:")} ajudante(s) · ${c("doc:")} professor(es)</span>`;
  } else if(n.tipo === "docente"){
    $("redeInfo").innerHTML = `<b>${esc(n.nome)}</b><br><span class="sub">Disciplinas ligadas na rede: ${adj[n.id].map(x => x.slice(5)).join(", ")}</span>`;
  } else $("redeInfo").innerHTML = `<b>Ajudante anônimo</b><br><span class="sub">Cadastrou-se para receber avisos em ${adj[n.id].map(x => x.slice(5)).join(", ")}. Nenhum dado pessoal é exibido.</span>`;
}

/* ---------- disciplinas e professores ---------- */
function livres(d){ return d.turmas.reduce((s, t) => s + Math.max(0, t.vagas - t.ocupadas), 0); }
function mediaDisc(d){ const v = Object.values(d.notas).filter(x => x.n > 0); return v.length ? v.reduce((s, x) => s + x.media, 0) / v.length : 0; }
function blocoProf(nome, nt){
  return `<div class="prof" data-doc="${esc(nome)}">
   <div class="prof-cab"><b>${esc(nome)}</b>
    <span class="estrelas">${nt.n ? estrelas(nt.media) : ""}</span>
    <span class="sub">${nt.n ? nt.media + " · " + nt.n + " avaliação(ões)" : "Sem avaliações"}</span></div>
   <details><summary>Avaliar este professor (anônimo) e ver avaliações</summary>
    <div class="linha" style="margin-top:8px"><span>${[1,2,3,4,5].map(n => `<span class="star" data-n="${n}">★</span>`).join("")}</span></div>
    <textarea class="cmt" maxlength="500" placeholder="Comentário opcional. Sua avaliação é anônima."></textarea>
    <label>E-mail para receber pedidos de ajuda desta disciplina <span class="opc">opcional · não fica ligado à sua avaliação</span></label>
    <input class="aval-email" type="email" placeholder="seu@email.com">
    <button class="verde b-aval">Enviar avaliação</button>
    <div class="lista-aval"></div></details></div>`;
}
function cardDisc(d){
  const tur = d.turmas.map(t => { const p = Math.min(100, Math.round(t.ocupadas / t.vagas * 100)), lv = t.vagas - t.ocupadas;
    return `<tr><td><b>${t.turma}</b></td><td>${t.docentes.map(esc).join("<br>")}</td>
    <td>${esc(t.horario.texto)}<div class="sub">${esc(t.horario.codigo)}</div></td>
    <td>${lv > 0 ? lv + " livres" : '<span class="cheia-t">Lotada</span>'}<div class="barra"><i class="${lv <= 0 ? "cheia" : ""}" style="width:${p}%"></i></div><div class="sub">${t.ocupadas}/${t.vagas}</div></td>
    <td>${esc(t.local)}</td></tr>`; }).join("");
  return `<div class="card" data-cod="${d.codigo}">
   <div><span class="badge">${d.codigo}</span><h3 style="display:inline">${esc(d.nome)}</h3></div>
   <div class="sub" style="margin-top:6px">${d.turmas.length} turma(s) · ${livres(d)} vagas livres · ${d.duvidas} dúvida(s) no mural</div>
   <div class="wrap"><table><tr><th>Turma</th><th>Docente(s)</th><th>Horário</th><th>Vagas</th><th>Local</th></tr>${tur}</table></div>
   <button class="b-pedir">Pedir ajuda nesta disciplina</button>
   <h4 class="tit-prof">Professores</h4>
   ${d.docentes.map(p => blocoProf(p, d.notas[p])).join("")}</div>`;
}
function mostrarDisc(){
  const q = $("buscaDisc").value.toLowerCase(), ord = $("ordem").value;
  let l = DISC.filter(d => (!q || (d.codigo + " " + d.nome + " " + d.docentes.join(" ")).toLowerCase().includes(q)) && (!$("soVagas").checked || livres(d) > 0));
  if(ord === "nota") l.sort((a, b) => mediaDisc(b) - mediaDisc(a)); else if(ord === "vagas") l.sort((a, b) => livres(b) - livres(a));
  $("contaDisc").textContent = `${l.length} disciplina(s)`;
  $("listaDiscCards").innerHTML = l.map(cardDisc).join("") || `<div class="card vazio">Nenhuma disciplina encontrada.</div>`;
}
["buscaDisc","soVagas","ordem"].forEach(i => $(i).oninput = mostrarDisc);
$("listaDiscCards").onclick = async e => {
  const card = e.target.closest(".card"); if(!card) return; const cod = card.dataset.cod, prof = e.target.closest(".prof");
  if(e.target.classList.contains("b-pedir")){
    $("cNova").pick(cod); $("dlgDuvida").showModal(); $("dTexto").focus();
  } else if(prof && e.target.classList.contains("star")){
    prof.dataset.nota = e.target.dataset.n;
    prof.querySelectorAll(".star").forEach(s => s.classList.toggle("on", +s.dataset.n <= +prof.dataset.nota));
  } else if(prof && e.target.classList.contains("b-aval")){
    if(!prof.dataset.nota) return toast("Escolha de 1 a 5 estrelas.", true);
    const doc = prof.dataset.doc;
    const r = await api("/api/avaliacoes", {docente:doc, disciplina:cod, nota:+prof.dataset.nota, comentario:prof.querySelector(".cmt").value, email:prof.querySelector(".aval-email").value});
    if(r.erro) return toast(r.erro, true);
    toast("Avaliação do professor enviada anonimamente." + (r.notificacoes ? (r.email_enviado ? " Avisos ativados: confirmação enviada ao seu e-mail." : " Avisos salvos, mas: " + r.email_aviso) : ""), r.notificacoes && !r.email_enviado);
    await carregar(); mostrarDisc(); stats();
    const n = [...document.querySelectorAll(`[data-cod="${cod}"] .prof`)].find(x => x.dataset.doc === doc); n.querySelector("details").open = true; listarAval(n);
  }
};
$("listaDiscCards").addEventListener("toggle", e => { if(e.target.open) listarAval(e.target.closest(".prof")); }, true);
async function listarAval(prof){
  const l = await api("/api/avaliacoes?docente=" + encodeURIComponent(prof.dataset.doc));
  prof.querySelector(".lista-aval").innerHTML = l.map(a => `<div class="resp"><span class="estrelas">${estrelas(a.nota)}</span> ${esc(a.comentario)} <span class="sub">${a.criado}</span></div>`).join("") || "<p class='sub'>Seja o primeiro a avaliar este professor.</p>";
}

/* ---------- avisos ---------- */
function listaAvisos(){
  const q = $("aBusca").value.toLowerCase(), m = new Set([...document.querySelectorAll("#aLista input:checked")].map(i => i.value));
  $("aLista").innerHTML = DISC.filter(d => m.has(d.codigo) || !q || (d.codigo + d.nome).toLowerCase().includes(q))
    .map(d => `<label><input type="checkbox" value="${d.codigo}" ${m.has(d.codigo) ? "checked" : ""}>${d.codigo} — ${esc(d.nome)}</label>`).join("");
}
$("aBusca").oninput = listaAvisos;
$("btnAvisos").onclick = async () => {
  const r = await api("/api/assinaturas", {email:$("aEmail").value, relacionadas:$("aRel").checked,
    disciplinas:[...document.querySelectorAll("#aLista input:checked")].map(i => i.value)});
  if(r.erro) return toast(r.erro, true);
  r.email_enviado ? toast("Avisos ativados. Enviamos uma confirmação para o seu e-mail (veja também o spam).") : toast("Avisos salvos, mas o e-mail de confirmação não saiu: " + r.email_aviso, true);
  carregar();
};

async function emailStatus(){ const s = await api("/api/email/status"); $("avisoEmail").hidden = s.configurado; }
async function carregar(){ DISC = await api("/api/disciplinas"); }
(async () => {
  await carregar();
  combo($("cFiltro"), c => { filtro = c; mural(); });
  combo($("cNova"));
  aba(); mostrarDisc(); listaAvisos(); mural(); stats(); emailStatus(); requestAnimationFrame(desenha);
})();

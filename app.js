/* ============================================================
 * app.js — Interfaz: tablero y partida en vivo entre DOS agentes.
 * El Rojo y el Negro son agentes independientes (cada uno con su
 * propio modelo). Empiezan sin saber nada y aprenden desde la
 * primera partida. Usa window.XQEngine y window.XQAgent.
 * ============================================================ */
(function () {
  'use strict';
  const XQ = window.XQEngine, A = window.XQAgent;
  const $ = id => document.getElementById(id);

  const UI_DEPTH = 2, PLY_CAP = 200;
  let LEARN = true;
  let agentR = A.createModel();      // agente Rojo (su propio cerebro)
  let agentB = A.createModel();      // agente Negro (otro cerebro distinto)
  let eps = 0.6;
  let stats = { games:0, red:0, black:0, draws:0 };

  /* ---------- Tablero (SVG) ---------- */
  const board = $('board'), piecesEl = $('pieces');
  const M = 0.9, Wt = 8 + 2*M, Ht = 9 + 2*M;
  const X = c => M + c, Y = r => M + (9 - r);
  const line = (x1,y1,x2,y2) => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}"/>`;
  const leftP = c => X(c)/Wt*100, topP = r => Y(r)/Ht*100;
  function buildSVG(){
    let g='';
    for (let r=0;r<=9;r++) g += line(X(0),Y(r),X(8),Y(r));
    g += line(X(0),Y(9),X(0),Y(0)) + line(X(8),Y(9),X(8),Y(0));
    for (let c=1;c<=7;c++) g += line(X(c),Y(9),X(c),Y(5)) + line(X(c),Y(4),X(c),Y(0));
    g += line(X(3),Y(0),X(5),Y(2)) + line(X(5),Y(0),X(3),Y(2));
    g += line(X(3),Y(9),X(5),Y(7)) + line(X(5),Y(9),X(3),Y(7));
    board.insertAdjacentHTML('afterbegin',
      `<svg viewBox="0 0 ${Wt} ${Ht}" preserveAspectRatio="none">`+
      `<g fill="none" stroke="var(--line)" stroke-width="0.045" stroke-linecap="square">${g}</g>`+
      `<text x="${X(2)}" y="${M+4.62}" fill="var(--line)" font-family="var(--font-cjk)" font-size="0.72" text-anchor="middle" opacity="0.8">楚 河</text>`+
      `<text x="${X(6)}" y="${M+4.62}" fill="var(--line)" font-family="var(--font-cjk)" font-size="0.72" text-anchor="middle" opacity="0.8">漢 界</text></svg>`);
  }
  function render(B,last){
    piecesEl.innerHTML='';
    if (last) for (const [r,c] of [[last.fr,last.fc],[last.tr,last.tc]]){
      const mk=document.createElement('div'); mk.className='mk'; mk.style.left=leftP(c)+'%'; mk.style.top=topP(r)+'%'; piecesEl.appendChild(mk);
    }
    for (let r=0;r<10;r++) for (let c=0;c<9;c++){ const p=B[r][c]; if (!p) continue;
      const d=document.createElement('div'); d.className='pc '+p[0]; d.textContent=XQ.CH[p[0]][p[1]];
      d.style.left=leftP(c)+'%'; d.style.top=topP(r)+'%'; piecesEl.appendChild(d);
    }
  }

  /* ---------- Partida: Rojo (agentR) vs Negro (agentB) ---------- */
  let st, running=false, timer=null;
  function newGame(){
    st = { B: XQ.initBoard(), turn:'r', ply:0, rec:[], over:false, last:null };
    render(st.B,null); updateTurn(); updateHUD();
    setBanner('', 'Nueva partida. El agente <b style="color:var(--red)">Rojo</b> mueve primero.');
  }
  function endGame(z, how){
    st.over = true; stats.games++;
    if (z>0) stats.red++; else if (z<0) stats.black++; else stats.draws++;
    if (LEARN){
      // cada agente aprende con SU resultado y SU perspectiva
      A.learn(agentR, st.rec, z);                               // Rojo: features rojo, z
      A.learn(agentB, st.rec.map(f => f.map(x => -x)), -z);     // Negro: features negro, −z
    }
    drawBars(); drawTally(); updateHUD();
    const who = z>0 ? '<b style="color:var(--red)">Rojo</b> gana' : z<0 ? '<b style="color:#e9e4da">Negro</b> gana' : 'Tablas';
    setBanner(z>0?'red':z<0?'black':'', `🏁 Partida ${stats.games}: ${who} (${how}) en ${st.ply} jugadas.`);
    eps = Math.max(0.05, eps*0.999);
    const resume = running; pause();
    setTimeout(() => { newGame(); if (resume) play(); }, 1100);
  }
  function stepGame(){
    if (st.over) return;
    const col = st.turn, agent = col==='r' ? agentR : agentB;
    const m = A.chooseMove(st.B, col, agent, eps, UI_DEPTH);
    if (!m){ endGame(col==='r'?-1:1, XQ.inCheck(st.B,col)?'jaque mate':'ahogado'); return; }
    st.B = XQ.applyMove(st.B, m); st.last = m; st.ply++;
    st.rec.push(XQ.featureVec(st.B));
    render(st.B, m);
    const en = XQ.opp(col), chk = XQ.inCheck(st.B, en);
    st.turn = en; updateTurn();
    if (st.ply >= PLY_CAP){ endGame(0, 'límite de jugadas'); return; }
    setBanner(chk?(en==='r'?'red':'black'):'',
      `${col==='r'?'Rojo':'Negro'} juega ${XQ.CH[col][st.B[m.tr][m.tc][1]]}${chk?` — ¡Jaque al ${en==='r'?'Rojo':'Negro'}!`:''}`);
    updateHUD();
  }

  /* ---------- UI ---------- */
  function barsHTML(model, mx){
    return A.relativeValues(model).map(v =>
      `<div class="bar"><div class="lab">${v.label} <small>${v.cjk}</small></div>`+
      `<div class="track"><div class="fill" style="width:${(v.value/mx*100).toFixed(1)}%"></div></div>`+
      `<div class="num">${v.value.toFixed(1)}</div></div>`).join('');
  }
  function drawBars(){
    const mx = Math.max(1, ...A.relativeValues(agentR).map(v=>v.value), ...A.relativeValues(agentB).map(v=>v.value));
    $('barsR').innerHTML = barsHTML(agentR, mx);
    $('barsB').innerHTML = barsHTML(agentB, mx);
  }
  function drawTally(){
    const tot=Math.max(1, stats.red+stats.draws+stats.black);
    $('segR').style.width=(stats.red/tot*100)+'%'; $('segD').style.width=(stats.draws/tot*100)+'%'; $('segB').style.width=(stats.black/tot*100)+'%';
    $('legR').textContent='Rojo '+stats.red; $('legD').textContent='Tablas '+stats.draws; $('legB').textContent='Negro '+stats.black;
  }
  const updateTurn = () => { $('sideR').classList.toggle('active', st.turn==='r'); $('sideB').classList.toggle('active', st.turn==='b'); };
  const updateHUD = () => { $('gamesV').textContent=stats.games; $('plyV').textContent=st?st.ply:0; $('epsV').textContent=eps.toFixed(2); };
  const setBanner = (mode,html) => { $('banner').className='card banner'+(mode?' '+mode:''); $('bannerText').innerHTML=html; };

  const delay = () => { const v=+$('speed').value; return Math.round(420*Math.pow(1-v/100,1.8))+8; };
  function loop(){ if (!running) return; stepGame(); if (st.over) return; timer=setTimeout(loop, delay()); }
  function play(){ running=true; $('run').textContent='⏸ Pausar'; loop(); }
  function pause(){ running=false; $('run').textContent='▶ Entrenar'; if (timer) clearTimeout(timer); }

  function wire(){
    $('run').onclick = () => running ? pause() : play();
    $('stepBtn').onclick = () => { pause(); if (st.over) newGame(); else stepGame(); };
    $('newGame').onclick = () => { const r=running; pause(); newGame(); if (r) play(); };
    $('resetAgent').onclick = () => { pause(); agentR=A.createModel(); agentB=A.createModel();
      stats={games:0,red:0,black:0,draws:0}; eps=0.6; newGame(); drawBars(); drawTally(); updateHUD();
      setBanner('','Dos agentes nuevos, desde cero. Pulsa ▶ Entrenar y mira cómo aprenden.'); };
    const lb=$('learn'); if (lb){ lb.checked=LEARN; lb.onchange=e=>LEARN=e.target.checked; }
    $('speed').oninput = () => { $('turboTag').textContent = delay()<16?'turbo':''; };
  }

  /* ---------- Arranque ---------- */
  buildSVG(); wire(); newGame(); drawBars(); drawTally(); updateHUD();
  setBanner('', 'Dos agentes <b>sin entrenar</b> (Rojo y Negro). Pulsa ▶ Entrenar y mira cómo aprenden desde la primera partida.');
  $('turboTag').textContent = delay()<16?'turbo':'';
})();

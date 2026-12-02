/* ============================================================
 * engine.js — Motor de reglas de Xiàngqí (ajedrez chino)
 * Lógica pura, sin interfaz. Funciona en navegador y en Node.
 *   Navegador:  window.XQEngine
 *   Node:       const XQ = require('./engine')
 * Tablero: matriz B[10][9]. B[r][c] = 'rX' / 'bX' / null
 *   color: 'r' (Rojo, abajo) | 'b' (Negro, arriba)
 *   tipo : G general, A consejero, E elefante, H caballo,
 *          R carro, C cañón, S soldado
 * Filas r=0..9 (0 = base roja abajo), columnas c=0..8.
 * ============================================================ */
(function (root, factory) {
  if (typeof module !== 'undefined' && module.exports) module.exports = factory();
  else root.XQEngine = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  // Carácter tradicional de cada pieza según color
  const CH = {
    r: { G:'帥', A:'仕', E:'相', H:'傌', R:'俥', C:'炮', S:'兵' },
    b: { G:'將', A:'士', E:'象', H:'馬', R:'車', C:'砲', S:'卒' }
  };
  // Tipos con "valor" aprendible (el general no cuenta como material)
  const TYPES = ['A','E','H','R','C','S'];

  const opp = c => c === 'r' ? 'b' : 'r';
  const inB = (r,c) => r>=0 && r<=9 && c>=0 && c<=8;
  const sgn = x => x>0 ? 1 : x<0 ? -1 : 0;

  function initBoard(){
    const B = Array.from({length:10}, () => Array(9).fill(null));
    const back = ['R','H','E','A','G','A','E','H','R'];
    for (let c=0;c<9;c++){ B[0][c]='r'+back[c]; B[9][c]='b'+back[c]; }
    B[2][1]='rC'; B[2][7]='rC'; B[7][1]='bC'; B[7][7]='bC';
    for (let c=0;c<9;c+=2){ B[3][c]='rS'; B[6][c]='bS'; }
    return B;
  }
  const clone = B => B.map(row => row.slice());
  const inPalace = (col,r,c) => c>=3 && c<=5 && (col==='r' ? (r>=0&&r<=2) : (r>=7&&r<=9));
  const crossed  = (col,r) => col==='r' ? r>=5 : r<=4;

  // Movimientos pseudo-legales de la pieza en (r,c) (sin considerar jaque propio)
  function pieceMoves(B,r,c){
    const p=B[r][c], col=p[0], t=p[1], mv=[];
    const own = x => x && x[0]===col;
    const push = (tr,tc) => { if (inB(tr,tc) && !own(B[tr][tc])) mv.push([tr,tc]); };
    if (t==='G'){
      for (const [dr,dc] of [[1,0],[-1,0],[0,1],[0,-1]]){ const tr=r+dr,tc=c+dc; if (inPalace(col,tr,tc)&&!own(B[tr][tc])) mv.push([tr,tc]); }
      const dir = col==='r'?1:-1; let rr=r+dir;                 // general volador
      while (rr>=0&&rr<=9){ const q=B[rr][c]; if (q){ if (q[0]!==col&&q[1]==='G') mv.push([rr,c]); break; } rr+=dir; }
    } else if (t==='A'){
      for (const [dr,dc] of [[1,1],[1,-1],[-1,1],[-1,-1]]){ const tr=r+dr,tc=c+dc; if (inPalace(col,tr,tc)&&!own(B[tr][tc])) mv.push([tr,tc]); }
    } else if (t==='E'){
      for (const [dr,dc] of [[2,2],[2,-2],[-2,2],[-2,-2]]){ const tr=r+dr,tc=c+dc;
        if (!inB(tr,tc)) continue; if (col==='r'&&tr>4) continue; if (col==='b'&&tr<5) continue; // no cruza el río
        if (B[r+dr/2][c+dc/2]) continue;                      // "ojo del elefante" bloqueado
        push(tr,tc); }
    } else if (t==='H'){
      const cand=[[2,1,1,0],[2,-1,1,0],[-2,1,-1,0],[-2,-1,-1,0],[1,2,0,1],[-1,2,0,1],[1,-2,0,-1],[-1,-2,0,-1]];
      for (const [dr,dc,lr,lc] of cand){ const tr=r+dr,tc=c+dc; if (!inB(tr,tc)) continue; if (B[r+lr][c+lc]) continue; push(tr,tc); } // pata bloqueada
    } else if (t==='R'){
      for (const [dr,dc] of [[1,0],[-1,0],[0,1],[0,-1]]){ let tr=r+dr,tc=c+dc;
        while (inB(tr,tc)){ if (!B[tr][tc]) mv.push([tr,tc]); else { if (B[tr][tc][0]!==col) mv.push([tr,tc]); break; } tr+=dr; tc+=dc; } }
    } else if (t==='C'){
      for (const [dr,dc] of [[1,0],[-1,0],[0,1],[0,-1]]){ let tr=r+dr,tc=c+dc, jumped=false;
        while (inB(tr,tc)){ if (!jumped){ if (!B[tr][tc]) mv.push([tr,tc]); else jumped=true; }
          else if (B[tr][tc]){ if (B[tr][tc][0]!==col) mv.push([tr,tc]); break; } tr+=dr; tc+=dc; } }
    } else if (t==='S'){
      const fwd = col==='r'?1:-1; push(r+fwd,c);
      if (crossed(col,r)){ push(r,c-1); push(r,c+1); }         // de lado tras cruzar el río
    }
    return mv;
  }

  function genPseudo(B,col){
    const list=[];
    for (let r=0;r<10;r++) for (let c=0;c<9;c++){ const p=B[r][c];
      if (p && p[0]===col) for (const [tr,tc] of pieceMoves(B,r,c)) list.push({fr:r,fc:c,tr,tc}); }
    return list;
  }
  function findGen(B,col){ for (let r=0;r<10;r++) for (let c=0;c<9;c++) if (B[r][c]===col+'G') return [r,c]; return null; }
  function applyMove(B,m){ const nb=clone(B); nb[m.tr][m.tc]=nb[m.fr][m.fc]; nb[m.fr][m.fc]=null; return nb; }

  // ¿La casilla (gr,gc) está atacada por el color `by`?  (dirigido, rápido)
  function attacked(B,gr,gc,by){
    // Carro / Cañón / General volador por ortogonales
    for (const [dr,dc] of [[1,0],[-1,0],[0,1],[0,-1]]){
      let r=gr+dr,c=gc+dc, first=null;
      while (inB(r,c)){ const q=B[r][c];
        if (q){ if (first===null){ first=q; if (q[0]===by && (q[1]==='R'||q[1]==='G')) return true; }
                else { if (q[0]===by && q[1]==='C') return true; break; } }
        r+=dr; c+=dc; }
    }
    // Caballo (con bloqueo de pata)
    for (const [dr,dc] of [[-2,-1],[-2,1],[2,-1],[2,1],[-1,-2],[1,-2],[-1,2],[1,2]]){
      const r=gr+dr,c=gc+dc; if (!inB(r,c) || B[r][c]!==by+'H') continue;
      const legR = Math.abs(dr)===2 ? r-sgn(dr) : r;
      const legC = Math.abs(dc)===2 ? c-sgn(dc) : c;
      if (!B[legR][legC]) return true;
    }
    // Soldado enemigo
    const fwd = by==='r'?1:-1;
    if (inB(gr-fwd,gc) && B[gr-fwd][gc]===by+'S') return true;
    for (const dc of [-1,1]){ const c=gc+dc; if (inB(gr,c) && B[gr][c]===by+'S' && crossed(by,gr)) return true; }
    return false;
  }
  const inCheck = (B,col) => { const g=findGen(B,col); if (!g) return true; return attacked(B,g[0],g[1],opp(col)); };

  // Movimientos legales: no dejan al general propio en jaque (ni enfrentado al rival)
  function legalMoves(B,col){
    const out=[]; for (const m of genPseudo(B,col)) if (!inCheck(applyMove(B,m),col)) out.push(m); return out;
  }
  // Vector de material (Rojo - Negro) por tipo [A,E,H,R,C,S]
  function featureVec(B){
    const f=[0,0,0,0,0,0];
    for (let r=0;r<10;r++) for (let c=0;c<9;c++){ const p=B[r][c]; if (!p) continue;
      const i=TYPES.indexOf(p[1]); if (i<0) continue; f[i]+= p[0]==='r'?1:-1; }
    return f;
  }

  return { CH, TYPES, opp, inB, initBoard, clone, inPalace, crossed,
           pieceMoves, genPseudo, findGen, applyMove, attacked, inCheck, legalMoves, featureVec };
});

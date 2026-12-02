#!/usr/bin/env node
/* ============================================================
 * train.js — Entrena a los DOS agentes (Rojo y Negro) jugando
 *            entre sí y guarda ambos modelos en model.json.
 *
 *   node train.js [partidas] [profundidad]
 *   ej:  node train.js 2000 1
 *
 * Cada agente es independiente (su propio cerebro) y ajusta sus
 * pesos según gane o pierda. Nota: la interfaz (index.html) ya
 * aprende desde cero en vivo; este script es opcional, para
 * pre-entrenar los modelos fuera del navegador.
 * ============================================================ */
const fs = require('fs');
const path = require('path');
const XQ = require('./engine');
const A  = require('./agent');

const GAMES = parseInt(process.argv[2], 10) || 2000;
const DEPTH = parseInt(process.argv[3], 10) || 1;
const PLY_CAP = 160;
const EPS0 = 0.6, EPS_MIN = 0.05, EPS_DECAY = 0.997;

function playGame(agentR, agentB, eps){
  let B = XQ.initBoard(), turn = 'r', ply = 0; const record = [];
  while (true){
    const agent = turn === 'r' ? agentR : agentB;
    const mv = A.chooseMove(B, turn, agent, eps, DEPTH);
    if (!mv) return { z: turn === 'r' ? -1 : 1, ply, record, how: XQ.inCheck(B,turn) ? 'mate' : 'ahogado' };
    B = XQ.applyMove(B, mv); record.push(XQ.featureVec(B));
    ply++; turn = XQ.opp(turn);
    if (ply >= PLY_CAP) return { z: 0, ply, record, how: 'límite' };
  }
}

const agentR = A.createModel(), agentB = A.createModel();
const stats = { red:0, black:0, draws:0 };
let eps = EPS0; const t0 = Date.now();
console.log(`Entrenando 2 agentes · ${GAMES} partidas (profundidad ${DEPTH})…\n`);

for (let g = 1; g <= GAMES; g++){
  const r = playGame(agentR, agentB, eps);
  A.learn(agentR, r.record, r.z);                         // Rojo: su perspectiva, su resultado
  A.learn(agentB, r.record.map(f => f.map(x => -x)), -r.z); // Negro: su perspectiva, su resultado
  if (r.z > 0) stats.red++; else if (r.z < 0) stats.black++; else stats.draws++;
  eps = Math.max(EPS_MIN, eps * EPS_DECAY);
  if (g % 250 === 0 || g === GAMES){
    const vr = A.relativeValues(agentR).map(v => `${v.label[0]}${v.value.toFixed(1)}`).join(' ');
    const vb = A.relativeValues(agentB).map(v => `${v.label[0]}${v.value.toFixed(1)}`).join(' ');
    console.log(`#${g} ε=${eps.toFixed(2)} [R ${stats.red}/N ${stats.black}/= ${stats.draws}]  Rojo:${vr}  Negro:${vb}`);
  }
}

const model = {
  r: agentR, b: agentB,
  meta: {
    games: GAMES, depth: DEPTH, plyCap: PLY_CAP, trainedAt: new Date().toISOString(),
    results: stats,
    valuesRed:  A.relativeValues(agentR).map(v => ({ label: v.label, value: +v.value.toFixed(3) })),
    valuesBlack:A.relativeValues(agentB).map(v => ({ label: v.label, value: +v.value.toFixed(3) }))
  }
};
const out = path.join(__dirname, 'model.json');
fs.writeFileSync(out, JSON.stringify(model, null, 2));
console.log(`\nListo en ${((Date.now()-t0)/1000).toFixed(1)}s. Modelos guardados en ${out}`);

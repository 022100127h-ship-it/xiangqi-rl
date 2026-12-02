/* ============================================================
 * agent.js — Agente de Aprendizaje por Refuerzo para Xiàngqí
 * ------------------------------------------------------------
 * Se usan DOS agentes independientes (uno Rojo, uno Negro): cada
 * uno tiene su propio modelo (sus propios pesos) y aprende por
 * separado. No es un agente jugando contra su copia, sino dos
 * jugadores que aprenden a la vez.
 *
 * MODELO (de cada agente) = función de valor lineal sobre el
 * material, desde la perspectiva de ese agente:
 *     V(estado) = Σ_i  w_i · (nº piezas propias_i − nº rivales_i)
 *   con i ∈ {Consejero, Elefante, Caballo, Carro, Cañón, Soldado}.
 *   Los 6 pesos `w` SON el modelo que se aprende por refuerzo.
 *
 * POLÍTICA: negamax con poda alfa-beta a `depth` jugadas usando V,
 *   más ε-greedy (exploración). Detecta jaque mate / ahogado.
 *
 * APRENDIZAJE (Monte-Carlo por resultado, estilo TD-Gammon):
 *   al terminar la partida, cada agente actualiza sus pesos hacia
 *   SU resultado (z = +1 si ganó, −1 si perdió, 0 tablas):
 *     p = tanh(scale·V),  w += α·(z − p)·(1 − p²)·scale·features
 *
 *   Navegador: window.XQAgent      Node: const A = require('./agent')
 * ============================================================ */
(function (root, factory) {
  if (typeof module !== 'undefined' && module.exports) module.exports = factory(require('./engine'));
  else root.XQAgent = factory(root.XQEngine);
})(typeof self !== 'undefined' ? self : this, function (XQ) {
  'use strict';
  const { opp, legalMoves, applyMove, featureVec, TYPES } = XQ;

  const DEFAULTS = { alpha: 0.02, scale: 0.08, depth: 2 };
  const LABELS = [ ['Consejero','仕/士'], ['Elefante','相/象'], ['Caballo','傌/馬'],
                   ['Carro','俥/車'], ['Cañón','炮/砲'], ['Soldado','兵/卒'] ];

  // Modelo nuevo: pesos ~1 con un pequeño ruido (rompe la simetría entre
  // los dos agentes para que aprendan por caminos distintos).
  const jitter = () => 1 + (Math.random() - 0.5) * 0.2;
  function createModel(){ return { weights: [jitter(),jitter(),jitter(),jitter(),jitter(),jitter()], meta: { games:0 } }; }

  // Features y valor DESDE LA PERSPECTIVA de `col` (ventaja material de col)
  const featuresFor = (B,col) => { const f = featureVec(B); return col==='r' ? f : f.map(x=>-x); };
  function evalFor(B,col,w){ const f = featuresFor(B,col); let s=0; for (let i=0;i<6;i++) s+=w[i]*f[i]; return s; }

  // negamax + alfa-beta con los pesos `w` del agente que piensa
  function ab(B,col,depth,a,b,w){
    const moves = legalMoves(B,col);
    if (!moves.length) return -1e6 - depth;                  // sin jugadas = perdió (mate/ahogado)
    if (depth===0) return evalFor(B,col,w);
    let best = -1e18;
    for (const m of moves){ const sc = -ab(applyMove(B,m), opp(col), depth-1, -b, -a, w);
      if (sc>best) best=sc; if (best>a) a=best; if (a>=b) break; }
    return best;
  }

  // Elige jugada para `col` usando SU modelo. eps = prob. de jugada aleatoria.
  function chooseMove(B, col, model, eps, depth){
    const w = model.weights, d = depth || DEFAULTS.depth;
    const moves = legalMoves(B,col);
    if (!moves.length) return null;
    if (eps && Math.random() < eps) return moves[(Math.random()*moves.length)|0];
    let bv=-1e18, best=[];
    for (const m of moves){ const sc = -ab(applyMove(B,m), opp(col), d-1, -1e18, 1e18, w);
      if (sc>bv){ bv=sc; best=[m]; } else if (sc===bv) best.push(m); }
    return best[(Math.random()*best.length)|0];
  }

  // Actualiza los pesos del agente. record = features DESDE SU perspectiva; z = SU resultado.
  function learn(model, record, z, opts){
    const o = Object.assign({}, DEFAULTS, opts||{});
    const w = model.weights;
    for (const f of record){
      let dot=0; for (let i=0;i<6;i++) dot += w[i]*f[i];
      const p = Math.tanh(o.scale*dot), err = z - p, g = err*(1-p*p)*o.scale;
      for (let i=0;i<6;i++){ w[i] += o.alpha*g*f[i]; if (w[i]<0.1) w[i]=0.1; if (w[i]>25) w[i]=25; }
    }
    return model;
  }

  function relativeValues(model){
    const w = model.weights, s = w[5] || 1;
    return TYPES.map((t,i) => ({ type:t, label:LABELS[i][0], cjk:LABELS[i][1], value: w[i]/s }));
  }

  return { createModel, featuresFor, evalFor, ab, chooseMove, learn, relativeValues, DEFAULTS, LABELS };
});

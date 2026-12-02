"""
agent.py — Agente de Aprendizaje por Refuerzo para Xiàngqí (Python).
Equivalente a agent.js. Se usan DOS agentes independientes (Rojo y Negro),
cada uno con su propio modelo (pesos) que aprende por separado.

MODELO = función de valor lineal sobre el material, desde la perspectiva del agente:
    V(estado) = Σ_i  w_i · (nº piezas propias_i − nº rivales_i)
    i ∈ {Consejero, Elefante, Caballo, Carro, Cañón, Soldado}
POLÍTICA = negamax con poda alfa-beta a `depth` jugadas + ε-greedy.
APRENDIZAJE = Monte-Carlo por resultado (estilo TD-Gammon):
    p = tanh(scale·V);  w += α·(z − p)·(1 − p²)·scale·features
"""
import math
import random

import engine as XQ

ALPHA = 0.02
SCALE = 0.08
DEPTH = 2
LABELS = [('Consejero', '仕/士'), ('Elefante', '相/象'), ('Caballo', '傌/馬'),
          ('Carro', '俥/車'), ('Cañón', '炮/砲'), ('Soldado', '兵/卒')]


def create_model():
    """Modelo nuevo: pesos ~1 con pequeño ruido (rompe la simetría entre agentes)."""
    return {'weights': [1 + (random.random() - 0.5) * 0.2 for _ in range(6)],
            'meta': {'games': 0}}


def features_for(B, col):
    f = XQ.feature_vec(B)
    return f if col == 'r' else [-x for x in f]


def eval_for(B, col, w):
    f = features_for(B, col)
    return sum(w[i] * f[i] for i in range(6))


def _ab(B, col, depth, a, b, w):
    moves = XQ.legal_moves(B, col)
    if not moves:
        return -1e6 - depth          # sin jugadas = perdió (mate/ahogado)
    if depth == 0:
        return eval_for(B, col, w)
    best = -1e18
    o = XQ.opp(col)
    for m in moves:
        sc = -_ab(XQ.apply_move(B, m), o, depth - 1, -b, -a, w)
        if sc > best:
            best = sc
        if best > a:
            a = best
        if a >= b:
            break
    return best


def choose_move(B, col, model, eps=0.0, depth=DEPTH):
    w = model['weights']
    moves = XQ.legal_moves(B, col)
    if not moves:
        return None
    if eps and random.random() < eps:
        return random.choice(moves)
    o = XQ.opp(col)
    bv = -1e18; best = []
    for m in moves:
        sc = -_ab(XQ.apply_move(B, m), o, depth - 1, -1e18, 1e18, w)
        if sc > bv:
            bv = sc; best = [m]
        elif sc == bv:
            best.append(m)
    return random.choice(best)


def learn(model, record, z, alpha=ALPHA, scale=SCALE):
    """record = features desde la perspectiva del agente; z = su resultado (+1/0/−1)."""
    w = model['weights']
    for f in record:
        dot = sum(w[i] * f[i] for i in range(6))
        p = math.tanh(scale * dot)
        g = (z - p) * (1 - p * p) * scale
        for i in range(6):
            w[i] += alpha * g * f[i]
            w[i] = min(25.0, max(0.1, w[i]))
    return model


def relative_values(model):
    w = model['weights']; s = w[5] or 1
    return [{'type': XQ.TYPES[i], 'label': LABELS[i][0], 'cjk': LABELS[i][1],
             'value': w[i] / s} for i in range(6)]

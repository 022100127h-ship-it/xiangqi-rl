#!/usr/bin/env python3
"""
train.py — Entrena a los DOS agentes (Rojo y Negro) jugando entre sí y guarda
ambos modelos en model_py.json. Equivalente a train.js.

Uso:
    python train.py [partidas] [profundidad]
    python train.py 1000 1
"""
import json
import os
import sys
import time

import engine as XQ
import agent as A

GAMES = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
DEPTH = int(sys.argv[2]) if len(sys.argv) > 2 else 1
PLY_CAP = 160
EPS0, EPS_MIN, EPS_DECAY = 0.6, 0.05, 0.997


def play_game(agent_r, agent_b, eps):
    B = XQ.init_board(); turn = 'r'; ply = 0; record = []
    while True:
        agent = agent_r if turn == 'r' else agent_b
        mv = A.choose_move(B, turn, agent, eps, DEPTH)
        if mv is None:
            how = 'mate' if XQ.in_check(B, turn) else 'ahogado'
            return (-1 if turn == 'r' else 1), ply, record, how
        B = XQ.apply_move(B, mv)
        record.append(XQ.feature_vec(B))
        ply += 1; turn = XQ.opp(turn)
        if ply >= PLY_CAP:
            return 0, ply, record, 'límite'


def main():
    agent_r = A.create_model(); agent_b = A.create_model()
    stats = {'red': 0, 'black': 0, 'draws': 0}
    eps = EPS0; t0 = time.time()
    print(f"Entrenando 2 agentes · {GAMES} partidas (profundidad {DEPTH})…\n")

    for g in range(1, GAMES + 1):
        z, ply, record, how = play_game(agent_r, agent_b, eps)
        A.learn(agent_r, record, z)                               # Rojo: su perspectiva, su resultado
        A.learn(agent_b, [[-x for x in f] for f in record], -z)  # Negro: su perspectiva, su resultado
        if z > 0:
            stats['red'] += 1
        elif z < 0:
            stats['black'] += 1
        else:
            stats['draws'] += 1
        eps = max(EPS_MIN, eps * EPS_DECAY)
        if g % 250 == 0 or g == GAMES:
            vr = ' '.join(f"{v['label'][0]}{v['value']:.1f}" for v in A.relative_values(agent_r))
            vb = ' '.join(f"{v['label'][0]}{v['value']:.1f}" for v in A.relative_values(agent_b))
            print(f"#{g} eps={eps:.2f} [R {stats['red']}/N {stats['black']}/= {stats['draws']}]  Rojo:{vr}  Negro:{vb}")

    model = {
        'r': agent_r, 'b': agent_b,
        'meta': {
            'games': GAMES, 'depth': DEPTH, 'plyCap': PLY_CAP,
            'trainedAt': time.strftime('%Y-%m-%dT%H:%M:%S'),
            'results': stats,
            'valuesRed': [{'label': v['label'], 'value': round(v['value'], 3)} for v in A.relative_values(agent_r)],
            'valuesBlack': [{'label': v['label'], 'value': round(v['value'], 3)} for v in A.relative_values(agent_b)],
        },
    }
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'model_py.json')
    with open(out, 'w', encoding='utf-8') as fh:
        json.dump(model, fh, ensure_ascii=False, indent=2)
    print(f"\nListo en {time.time() - t0:.1f}s. Modelos guardados en {out}")


if __name__ == '__main__':
    main()

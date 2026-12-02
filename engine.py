"""
engine.py — Motor de reglas de Xiàngqí (ajedrez chino). Lógica pura en Python.
Equivalente a engine.js. Tablero B = lista 10x9; B[r][c] = 'rX' / 'bX' / None.
  color: 'r' (Rojo, abajo) | 'b' (Negro, arriba)
  tipo : G general, A consejero, E elefante, H caballo, R carro, C cañón, S soldado
Filas r=0..9 (0 = base roja abajo), columnas c=0..8.
"""

# Carácter tradicional de cada pieza según color
CH = {
    'r': {'G': '帥', 'A': '仕', 'E': '相', 'H': '傌', 'R': '俥', 'C': '炮', 'S': '兵'},
    'b': {'G': '將', 'A': '士', 'E': '象', 'H': '馬', 'R': '車', 'C': '砲', 'S': '卒'},
}
# Tipos con "valor" aprendible (el general no cuenta como material)
TYPES = ['A', 'E', 'H', 'R', 'C', 'S']


def opp(c):
    return 'b' if c == 'r' else 'r'


def in_b(r, c):
    return 0 <= r <= 9 and 0 <= c <= 8


def _sgn(x):
    return 1 if x > 0 else (-1 if x < 0 else 0)


def init_board():
    B = [[None] * 9 for _ in range(10)]
    back = ['R', 'H', 'E', 'A', 'G', 'A', 'E', 'H', 'R']
    for c in range(9):
        B[0][c] = 'r' + back[c]
        B[9][c] = 'b' + back[c]
    B[2][1] = 'rC'; B[2][7] = 'rC'; B[7][1] = 'bC'; B[7][7] = 'bC'
    for c in range(0, 9, 2):
        B[3][c] = 'rS'; B[6][c] = 'bS'
    return B


def clone(B):
    return [row[:] for row in B]


def in_palace(col, r, c):
    return 3 <= c <= 5 and (0 <= r <= 2 if col == 'r' else 7 <= r <= 9)


def crossed(col, r):
    return r >= 5 if col == 'r' else r <= 4


def piece_moves(B, r, c):
    """Movimientos pseudo-legales de la pieza en (r,c) (sin considerar jaque propio)."""
    p = B[r][c]; col = p[0]; t = p[1]; mv = []
    own = lambda x: x is not None and x[0] == col

    def push(tr, tc):
        if in_b(tr, tc) and not own(B[tr][tc]):
            mv.append((tr, tc))

    if t == 'G':
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            tr, tc = r + dr, c + dc
            if in_palace(col, tr, tc) and not own(B[tr][tc]):
                mv.append((tr, tc))
        d = 1 if col == 'r' else -1  # general volador
        rr = r + d
        while 0 <= rr <= 9:
            q = B[rr][c]
            if q is not None:
                if q[0] != col and q[1] == 'G':
                    mv.append((rr, c))
                break
            rr += d
    elif t == 'A':
        for dr, dc in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            tr, tc = r + dr, c + dc
            if in_palace(col, tr, tc) and not own(B[tr][tc]):
                mv.append((tr, tc))
    elif t == 'E':
        for dr, dc in ((2, 2), (2, -2), (-2, 2), (-2, -2)):
            tr, tc = r + dr, c + dc
            if not in_b(tr, tc):
                continue
            if col == 'r' and tr > 4:
                continue
            if col == 'b' and tr < 5:
                continue
            if B[r + dr // 2][c + dc // 2] is not None:  # ojo del elefante
                continue
            push(tr, tc)
    elif t == 'H':
        for dr, dc, lr, lc in ((2, 1, 1, 0), (2, -1, 1, 0), (-2, 1, -1, 0), (-2, -1, -1, 0),
                               (1, 2, 0, 1), (-1, 2, 0, 1), (1, -2, 0, -1), (-1, -2, 0, -1)):
            tr, tc = r + dr, c + dc
            if not in_b(tr, tc):
                continue
            if B[r + lr][c + lc] is not None:  # pata bloqueada
                continue
            push(tr, tc)
    elif t == 'R':
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            tr, tc = r + dr, c + dc
            while in_b(tr, tc):
                if B[tr][tc] is None:
                    mv.append((tr, tc))
                else:
                    if B[tr][tc][0] != col:
                        mv.append((tr, tc))
                    break
                tr += dr; tc += dc
    elif t == 'C':
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            tr, tc = r + dr, c + dc; jumped = False
            while in_b(tr, tc):
                if not jumped:
                    if B[tr][tc] is None:
                        mv.append((tr, tc))
                    else:
                        jumped = True
                elif B[tr][tc] is not None:
                    if B[tr][tc][0] != col:
                        mv.append((tr, tc))
                    break
                tr += dr; tc += dc
    elif t == 'S':
        fwd = 1 if col == 'r' else -1
        push(r + fwd, c)
        if crossed(col, r):  # de lado tras cruzar el río
            push(r, c - 1); push(r, c + 1)
    return mv


def gen_pseudo(B, col):
    out = []
    for r in range(10):
        for c in range(9):
            p = B[r][c]
            if p is not None and p[0] == col:
                for tr, tc in piece_moves(B, r, c):
                    out.append((r, c, tr, tc))
    return out


def find_gen(B, col):
    tgt = col + 'G'
    for r in range(10):
        for c in range(9):
            if B[r][c] == tgt:
                return (r, c)
    return None


def apply_move(B, m):
    fr, fc, tr, tc = m
    nb = clone(B)
    nb[tr][tc] = nb[fr][fc]
    nb[fr][fc] = None
    return nb


def attacked(B, gr, gc, by):
    """¿La casilla (gr,gc) está atacada por el color `by`? (dirigido, rápido)."""
    # Carro / Cañón / General volador por ortogonales
    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        r, c = gr + dr, gc + dc; first = None
        while in_b(r, c):
            q = B[r][c]
            if q is not None:
                if first is None:
                    first = q
                    if q[0] == by and q[1] in ('R', 'G'):
                        return True
                else:
                    if q[0] == by and q[1] == 'C':
                        return True
                    break
            r += dr; c += dc
    # Caballo (con bloqueo de pata)
    for dr, dc in ((-2, -1), (-2, 1), (2, -1), (2, 1), (-1, -2), (1, -2), (-1, 2), (1, 2)):
        r, c = gr + dr, gc + dc
        if not in_b(r, c) or B[r][c] != by + 'H':
            continue
        leg_r = r - _sgn(dr) if abs(dr) == 2 else r
        leg_c = c - _sgn(dc) if abs(dc) == 2 else c
        if B[leg_r][leg_c] is None:
            return True
    # Soldado enemigo
    fwd = 1 if by == 'r' else -1
    if in_b(gr - fwd, gc) and B[gr - fwd][gc] == by + 'S':
        return True
    for dc in (-1, 1):
        c = gc + dc
        if in_b(gr, c) and B[gr][c] == by + 'S' and crossed(by, gr):
            return True
    return False


def in_check(B, col):
    g = find_gen(B, col)
    if g is None:
        return True
    return attacked(B, g[0], g[1], opp(col))


def legal_moves(B, col):
    out = []
    for m in gen_pseudo(B, col):
        if not in_check(apply_move(B, m), col):
            out.append(m)
    return out


def feature_vec(B):
    """Vector de material (Rojo - Negro) por tipo [A,E,H,R,C,S]."""
    f = [0, 0, 0, 0, 0, 0]
    for r in range(10):
        for c in range(9):
            p = B[r][c]
            if p is None:
                continue
            t = p[1]
            if t in TYPES:
                f[TYPES.index(t)] += 1 if p[0] == 'r' else -1
    return f


if __name__ == '__main__':
    B = init_board()
    print('Jugadas de apertura Rojo:', len(legal_moves(B, 'r')), '(esperado 44)')
    print('Jugadas de apertura Negro:', len(legal_moves(B, 'b')))

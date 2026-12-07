"""
main.py — Interfaz del juego en el NAVEGADOR usando PyScript (Pyodide).
Corre el motor (engine.py) y el agente de refuerzo (agent.py) en Python,
dibujando el tablero y el entrenamiento en vivo sobre el DOM.
"""
import asyncio
from pyscript import document, when

import engine as XQ
import agent as A

UI_DEPTH = 1          # 1 = responde bien en el navegador (2 es más fuerte pero lento en Pyodide)
PLY_CAP = 200
LEARN = True

agentR = A.create_model()   # agente Rojo (su propio modelo/pesos)
agentB = A.create_model()   # agente Negro (otro modelo distinto)
eps = 0.6
stats = {"games": 0, "red": 0, "black": 0, "draws": 0}
st = None
running = False

mode = "auto"          # "auto" = auto-juego/entrenamiento ; "human" = juegas tú contra el agente
human_color = "r"      # tú juegas Rojo
agent_color = "b"      # el agente (modelo) juega Negro
HUMAN_DEPTH = 2        # profundidad del rival en modo humano
g_sel = None           # casilla seleccionada por el humano (r,c)
g_targets = []         # destinos legales de la pieza seleccionada

# ---- geometría del tablero ----
M = 0.9
Wt = 8 + 2 * M
Ht = 9 + 2 * M
def X(c): return M + c
def Y(r): return M + (9 - r)
def leftP(c): return X(c) / Wt * 100
def topP(r): return Y(r) / Ht * 100

def q(sel): return document.querySelector(sel)
board = q("#board")
pieces = q("#pieces")

def build_svg():
    g = ""
    for r in range(10):
        g += f'<line x1="{X(0)}" y1="{Y(r)}" x2="{X(8)}" y2="{Y(r)}"/>'
    g += f'<line x1="{X(0)}" y1="{Y(9)}" x2="{X(0)}" y2="{Y(0)}"/>'
    g += f'<line x1="{X(8)}" y1="{Y(9)}" x2="{X(8)}" y2="{Y(0)}"/>'
    for c in range(1, 8):
        g += f'<line x1="{X(c)}" y1="{Y(9)}" x2="{X(c)}" y2="{Y(5)}"/>'
        g += f'<line x1="{X(c)}" y1="{Y(4)}" x2="{X(c)}" y2="{Y(0)}"/>'
    g += f'<line x1="{X(3)}" y1="{Y(0)}" x2="{X(5)}" y2="{Y(2)}"/>'
    g += f'<line x1="{X(5)}" y1="{Y(0)}" x2="{X(3)}" y2="{Y(2)}"/>'
    g += f'<line x1="{X(3)}" y1="{Y(9)}" x2="{X(5)}" y2="{Y(7)}"/>'
    g += f'<line x1="{X(5)}" y1="{Y(9)}" x2="{X(3)}" y2="{Y(7)}"/>'
    svg = (f'<svg viewBox="0 0 {Wt} {Ht}" preserveAspectRatio="none">'
           f'<g fill="none" stroke="var(--line)" stroke-width="0.045" stroke-linecap="square">{g}</g>'
           f'<text x="{X(2)}" y="{M+4.62}" fill="var(--line)" font-family="var(--font-cjk)" font-size="0.72" text-anchor="middle" opacity="0.8">楚 河</text>'
           f'<text x="{X(6)}" y="{M+4.62}" fill="var(--line)" font-family="var(--font-cjk)" font-size="0.72" text-anchor="middle" opacity="0.8">漢 界</text></svg>')
    board.insertAdjacentHTML("afterbegin", svg)

def render(B, last):
    html = ""
    if last:
        fr, fc, tr, tc = last
        for (r, c) in ((fr, fc), (tr, tc)):
            html += f'<div class="mk" style="left:{leftP(c)}%;top:{topP(r)}%"></div>'
    for r in range(10):
        for c in range(9):
            p = B[r][c]
            if p is None:
                continue
            sel = " sel" if g_sel == (r, c) else ""
            html += f'<div class="pc {p[0]}{sel}" style="left:{leftP(c)}%;top:{topP(r)}%">{XQ.CH[p[0]][p[1]]}</div>'
    for (r, c) in g_targets:
        cap = " cap" if B[r][c] is not None else ""
        html += f'<div class="tgt{cap}" style="left:{leftP(c)}%;top:{topP(r)}%"></div>'
    pieces.innerHTML = html

# ---- partida ----
def new_game():
    global st, g_sel, g_targets
    g_sel = None
    g_targets = []
    st = {"B": XQ.init_board(), "turn": "r", "ply": 0, "rec": [], "over": False, "last": None}
    board.classList.toggle("human", mode == "human")
    render(st["B"], None)
    update_turn(); update_hud()
    if mode != "human":
        set_banner("", 'Nueva partida. El agente <b style="color:var(--red)">Rojo</b> mueve primero.')

def end_game(z, how):
    global eps
    st["over"] = True
    stats["games"] += 1
    if z > 0: stats["red"] += 1
    elif z < 0: stats["black"] += 1
    else: stats["draws"] += 1
    if LEARN:
        A.learn(agentR, st["rec"], z)
        A.learn(agentB, [[-x for x in f] for f in st["rec"]], -z)
    draw_bars(); draw_tally(); update_hud()
    if z > 0:
        who, cls = '<b style="color:var(--red)">Rojo</b> gana', "red"
    elif z < 0:
        who, cls = '<b style="color:#e9e4da">Negro</b> gana', "black"
    else:
        who, cls = "Tablas", ""
    set_banner(cls, f'🏁 Partida {stats["games"]}: {who} ({how}) en {st["ply"]} jugadas.')
    eps = max(0.05, eps * 0.999)

def step_game():
    if st["over"]:
        return
    col = st["turn"]
    agent = agentR if col == "r" else agentB
    m = A.choose_move(st["B"], col, agent, eps, UI_DEPTH)
    if m is None:
        end_game(-1 if col == "r" else 1, "jaque mate" if XQ.in_check(st["B"], col) else "ahogado")
        return
    st["B"] = XQ.apply_move(st["B"], m)
    st["last"] = m
    st["ply"] += 1
    st["rec"].append(XQ.feature_vec(st["B"]))
    render(st["B"], m)
    en = XQ.opp(col)
    chk = XQ.in_check(st["B"], en)
    st["turn"] = en
    update_turn()
    if st["ply"] >= PLY_CAP:
        end_game(0, "límite de jugadas")
        return
    piece = XQ.CH[col][st["B"][m[2]][m[3]][1]]
    extra = f' — ¡Jaque al {"Rojo" if en == "r" else "Negro"}!' if chk else ""
    set_banner(("red" if en == "r" else "black") if chk else "",
               f'{"Rojo" if col == "r" else "Negro"} juega {piece}{extra}')
    update_hud()

# ---- UI ----
def bars_html(model, mx):
    h = ""
    for v in A.relative_values(model):
        pct = v["value"] / mx * 100
        h += (f'<div class="bar"><div class="lab">{v["label"]} <small>{v["cjk"]}</small></div>'
              f'<div class="track"><div class="fill" style="width:{pct:.1f}%"></div></div>'
              f'<div class="num">{v["value"]:.1f}</div></div>')
    return h

def draw_bars():
    rvR = A.relative_values(agentR)
    rvB = A.relative_values(agentB)
    mx = max([1.0] + [v["value"] for v in rvR] + [v["value"] for v in rvB])
    q("#barsR").innerHTML = bars_html(agentR, mx)
    q("#barsB").innerHTML = bars_html(agentB, mx)

def draw_tally():
    tot = max(1, stats["red"] + stats["draws"] + stats["black"])
    q("#segR").style.width = f'{stats["red"]/tot*100}%'
    q("#segD").style.width = f'{stats["draws"]/tot*100}%'
    q("#segB").style.width = f'{stats["black"]/tot*100}%'
    q("#legR").innerText = f'Rojo {stats["red"]}'
    q("#legD").innerText = f'Tablas {stats["draws"]}'
    q("#legB").innerText = f'Negro {stats["black"]}'

def update_turn():
    q("#sideR").classList.toggle("active", st["turn"] == "r")
    q("#sideB").classList.toggle("active", st["turn"] == "b")

def update_hud():
    q("#gamesV").innerText = str(stats["games"])
    q("#plyV").innerText = str(st["ply"] if st else 0)
    q("#epsV").innerText = f"{eps:.2f}"

def set_banner(mode, html):
    q("#banner").className = "card banner" + ((" " + mode) if mode else "")
    q("#bannerText").innerHTML = html

def delay_s():
    v = float(q("#speed").value)
    return (round(420 * ((1 - v / 100) ** 1.8)) + 8) / 1000.0

async def loop():
    while running:
        step_game()
        if st["over"]:
            await asyncio.sleep(1.1)
            if running:
                new_game()
            else:
                break
        else:
            await asyncio.sleep(delay_s())

def play():
    global running, mode
    if running:
        return
    mode = "auto"
    running = True
    q("#run").innerText = "⏸ Pausar"
    asyncio.ensure_future(loop())

def pause():
    global running
    running = False
    q("#run").innerText = "▶ Entrenar"

@when("click", "#run")
def on_run(evt):
    global mode
    if running:
        pause()
    else:
        if mode == "human":
            mode = "auto"
            new_game()
        play()

@when("click", "#stepBtn")
def on_step(evt):
    if mode == "human":
        return
    pause()
    new_game() if st["over"] else step_game()

@when("click", "#newGame")
def on_new(evt):
    if mode == "human":
        pause(); new_game(); banner_human()
    else:
        was = running
        pause(); new_game()
        if was:
            play()

@when("click", "#resetAgent")
def on_reset(evt):
    global agentR, agentB, stats, eps, mode
    pause()
    mode = "auto"
    agentR = A.create_model()
    agentB = A.create_model()
    stats = {"games": 0, "red": 0, "black": 0, "draws": 0}
    eps = 0.6
    new_game(); draw_bars(); draw_tally(); update_hud()
    set_banner("", "Dos agentes nuevos, desde cero. Pulsa ▶ Entrenar.")

# ---- modo humano: juegas tú contra el modelo (agente Negro) ----
def banner_human():
    set_banner("", 'Modo humano: tú juegas <b style="color:var(--red)">Rojo</b>. Toca una pieza roja y luego su destino; el agente responde con <b style="color:#e9e4da">Negro</b>.')

def start_human():
    global mode
    pause()
    mode = "human"
    new_game()
    banner_human()

def finish_human(winner, how):
    st["over"] = True
    if winner == human_color:
        who, cls = '<b style="color:var(--red)">¡Ganaste!</b>', "red"
    else:
        who, cls = '<b style="color:#e9e4da">Gana el agente (Negro)</b>', "black"
    set_banner(cls, f'🏁 {who} ({how}) en {st["ply"]} jugadas. Pulsa «Nueva partida» para otra.')

async def agent_reply():
    await asyncio.sleep(0.25)
    if st is None or st["over"] or mode != "human":
        return
    agent = agentB if agent_color == "b" else agentR
    m = A.choose_move(st["B"], agent_color, agent, 0.0, HUMAN_DEPTH)
    if m is None:
        finish_human(human_color, "jaque mate" if XQ.in_check(st["B"], agent_color) else "ahogado")
        return
    st["B"] = XQ.apply_move(st["B"], m)
    st["last"] = m
    st["ply"] += 1
    st["turn"] = human_color
    render(st["B"], m)
    update_hud()
    if not XQ.legal_moves(st["B"], human_color):
        finish_human(agent_color, "jaque mate" if XQ.in_check(st["B"], human_color) else "ahogado")
        return
    chk = XQ.in_check(st["B"], human_color)
    set_banner("red" if chk else "", "Tu turno (Rojo)." + (" ¡Estás en jaque!" if chk else ""))

def do_human_move(frm, to):
    global g_sel, g_targets
    m = (frm[0], frm[1], to[0], to[1])
    st["B"] = XQ.apply_move(st["B"], m)
    st["last"] = m
    st["ply"] += 1
    g_sel = None
    g_targets = []
    st["turn"] = agent_color
    render(st["B"], m)
    update_hud()
    if not XQ.legal_moves(st["B"], agent_color):
        finish_human(human_color, "jaque mate" if XQ.in_check(st["B"], agent_color) else "ahogado")
        return
    set_banner("", "El agente (Negro) piensa…")
    asyncio.ensure_future(agent_reply())

def handle_pick(r, c):
    global g_sel, g_targets
    B = st["B"]
    p = B[r][c]
    if g_sel is None:
        if p is not None and p[0] == human_color:
            g_sel = (r, c)
            g_targets = [(mv[2], mv[3]) for mv in XQ.legal_moves(B, human_color) if mv[0] == r and mv[1] == c]
            render(B, st["last"])
    else:
        if (r, c) in g_targets:
            do_human_move(g_sel, (r, c))
        elif p is not None and p[0] == human_color:
            g_sel = (r, c)
            g_targets = [(mv[2], mv[3]) for mv in XQ.legal_moves(B, human_color) if mv[0] == r and mv[1] == c]
            render(B, st["last"])
        else:
            g_sel = None
            g_targets = []
            render(B, st["last"])

@when("click", "#board")
def on_board(evt):
    if mode != "human" or st is None or st["over"] or st["turn"] != human_color:
        return
    rect = board.getBoundingClientRect()
    if rect.width == 0:
        return
    c = round((evt.clientX - rect.left) / rect.width * Wt - M)
    r = 9 - round((evt.clientY - rect.top) / rect.height * Ht - M)
    if 0 <= c <= 8 and 0 <= r <= 9:
        handle_pick(r, c)

@when("click", "#playHuman")
def on_play_human(evt):
    start_human()

@when("change", "#learn")
def on_learn(evt):
    global LEARN
    LEARN = q("#learn").checked

@when("input", "#speed")
def on_speed(evt):
    q("#turboTag").innerText = "turbo" if delay_s() < 0.016 else ""

# ---- arranque ----
build_svg()
new_game()
draw_bars()
draw_tally()
update_hud()
for _id in ("#run", "#stepBtn", "#newGame", "#resetAgent", "#playHuman"):
    q(_id).disabled = False
q("#run").innerText = "▶ Entrenar"
set_banner("", 'Dos agentes <b>sin entrenar</b>, en Python (PyScript). Pulsa ▶ Entrenar y míralos aprender. Para jugar tú, pulsa 🎮 Jugar yo.')

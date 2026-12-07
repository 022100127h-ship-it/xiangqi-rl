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
            html += f'<div class="pc {p[0]}" style="left:{leftP(c)}%;top:{topP(r)}%">{XQ.CH[p[0]][p[1]]}</div>'
    pieces.innerHTML = html

# ---- partida ----
def new_game():
    global st
    st = {"B": XQ.init_board(), "turn": "r", "ply": 0, "rec": [], "over": False, "last": None}
    render(st["B"], None)
    update_turn(); update_hud()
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
    global running
    if running:
        return
    running = True
    q("#run").innerText = "⏸ Pausar"
    asyncio.ensure_future(loop())

def pause():
    global running
    running = False
    q("#run").innerText = "▶ Entrenar"

@when("click", "#run")
def on_run(evt):
    pause() if running else play()

@when("click", "#stepBtn")
def on_step(evt):
    pause()
    new_game() if st["over"] else step_game()

@when("click", "#newGame")
def on_new(evt):
    was = running
    pause(); new_game()
    if was:
        play()

@when("click", "#resetAgent")
def on_reset(evt):
    global agentR, agentB, stats, eps
    pause()
    agentR = A.create_model()
    agentB = A.create_model()
    stats = {"games": 0, "red": 0, "black": 0, "draws": 0}
    eps = 0.6
    new_game(); draw_bars(); draw_tally(); update_hud()
    set_banner("", "Dos agentes nuevos, desde cero. Pulsa ▶ Entrenar.")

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
for _id in ("#run", "#stepBtn", "#newGame", "#resetAgent"):
    q(_id).disabled = False
set_banner("", 'Dos agentes <b>sin entrenar</b>, en Python (PyScript). Pulsa ▶ Entrenar y míralos aprender.')

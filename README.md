# Xiàngqí 象棋 — Agente de Aprendizaje por Refuerzo

Ajedrez chino (Xiàngqí) con **dos agentes independientes** (Rojo y Negro) que **aprenden por
refuerzo jugando entre sí**. Cada agente tiene su propio modelo (sus propios pesos) y aprende
por separado — no es un agente contra su copia. El motor implementa las **reglas reales** del
juego y la interfaz muestra el **entrenamiento en vivo**: las partidas, los resultados y cómo
cada agente va descubriendo el **valor de cada pieza** (se ven los dos paneles, Rojo y Negro).
Empiezan **desde cero** y aprenden desde la primera partida.

## Archivos

| Archivo        | Qué es |
|----------------|--------|
| `engine.js`    | **Motor de reglas** (puro, sin interfaz). Tablero, movimientos de cada pieza, jaque, jaque mate / ahogado, general volador, etc. Funciona en navegador y en Node. |
| `agent.js`     | **El agente / modelo RL.** Función de valor lineal sobre el material, política negamax + α-β con ε-greedy, y la regla de aprendizaje (Monte-Carlo por resultado de partida). Se instancian dos (Rojo y Negro). |
| `app.js`       | Interfaz: dibuja el tablero y corre la partida en vivo entre los dos agentes, que aprenden desde cero. |
| `index.html`   | Página que junta todo. Ábrela en un servidor estático. |
| `train.js`     | *(Opcional)* Entrenador offline (Node): juega miles de partidas entre los dos agentes y guarda `model.json`. La interfaz NO lo necesita (aprende en vivo); sirve para pre-entrenar fuera del navegador. |
| `model.json`   | *(Opcional)* Salida de `train.js`: los pesos aprendidos de ambos agentes + metadatos. |
| `standalone.html` | Todo en **un solo archivo** (motor + agente + interfaz embebidos); se abre con doble clic. |
| `engine.py` · `agent.py` · `train.py` | **Versión en Python** del mismo RL (motor, los dos agentes y el entrenador). Para estudiarlo/entrenarlo en Python. |
| `model_py.json` | Salida de `train.py` (modelos entrenados en Python). |

## Versión en Python

El mismo algoritmo, en Python puro (sin dependencias):

```bash
python engine.py            # auto-test del motor (debe decir 44 jugadas de apertura)
python train.py 1000 1      # entrena los 2 agentes y guarda model_py.json
```

Nota: Python puro es bastante más lento que la versión JS del navegador, así que entrenar
muchas partidas tarda varios minutos (sube el nº de partidas según tu paciencia).

### Jugar en el navegador con Python (PyScript)

`py.html` ejecuta el **mismo `engine.py` y `agent.py` dentro del navegador** mediante
**PyScript/Pyodide** (Python compilado a WebAssembly). No necesita servidor Python: se
sirve como sitio estático igual que la versión JS. Archivos: `py.html`, `main.py` (la
interfaz) y `pyconfig.json` (carga engine.py y agent.py en el navegador). Es más lento que
la versión JavaScript porque descarga y ejecuta el intérprete de Python.

- Versión Python (PyScript) — **página principal**: `index.html`
- Versión JavaScript (rápida): `js.html`

## El modelo (qué aprende por refuerzo)

El agente evalúa una posición con una **función de valor lineal** sobre el material:

```
V_rojo(estado) = Σ_i  w_i · (nº de piezas rojas tipo i − nº de piezas negras tipo i)
          i ∈ { Consejero, Elefante, Caballo, Carro, Cañón, Soldado }
```

Los **6 pesos `w` son el modelo**. No se programan a mano: el agente los aprende.

- **Política:** para mover, hace una búsqueda *negamax* con poda alfa-beta a 2 jugadas usando `V`,
  con una fracción `ε` de jugadas aleatorias (exploración). Detecta jaque mate y ahogado.
- **Aprendizaje (Monte-Carlo, estilo TD-Gammon):** al terminar cada partida con resultado
  `z ∈ {+1 gana Rojo, 0 tablas, −1 gana Negro}`, cada posición visitada empuja los pesos
  hacia ese resultado:

  ```
  p = tanh(scale · V)
  w ← w + α · (z − p) · (1 − p²) · scale · features
  ```

Tras el entrenamiento, los pesos convergen al orden real del Xiàngqí:
**Carro ≫ Caballo ≈ Cañón > Soldado > Consejero > Elefante** (el Carro es la pieza más fuerte).

## Cómo entrenar (genera/renueva `model.json`)

Requiere [Node.js](https://nodejs.org).

```bash
node train.js            # 2000 partidas, profundidad 1 (rápido)
node train.js 5000 1     # más partidas → valores más estables
node train.js 800 2      # profundidad 2 (juega mejor, más lento)
```

Imprime el progreso (ε, marcador Rojo/Negro/Tablas y los valores aprendidos) y
escribe `model.json` al terminar.

## Cómo desplegar / ver

Es un sitio estático. Lo más sencillo es **servirlo** (o usa `standalone.html`, que se abre con doble clic).

```bash
# cualquiera de estos, dentro de esta carpeta:
npx serve .
# o
python -m http.server 8000
```

Luego abre `http://localhost:8000`. Pulsa **▶ Entrenar** para ver el auto-juego.
Para hospedarlo, sube esta carpeta tal cual a cualquier hosting estático
(GitHub Pages, Netlify, Vercel, Cloudflare Pages, S3…).

### Un solo archivo

`standalone.html` ya trae `engine.js`, `agent.js` y `app.js` embebidos en un único
archivo. Como los agentes aprenden en vivo desde cero, **no necesita `model.json` ni
servidor**: se abre con doble clic o se sube tal cual a cualquier hosting.

## Reglas implementadas

General (帥/將) y Consejeros (仕/士) se mueven solo dentro del palacio; Elefantes (相/象)
saltan 2 en diagonal y no cruzan el río (y se bloquean por el "ojo"); el Caballo (傌/馬)
va en L pero se bloquea "por la pata"; el Carro (俥/車) se mueve como la torre; el Cañón
(炮/砲) se mueve como el carro pero **captura saltando una pieza-pantalla**; el Soldado
(兵/卒) avanza y, tras cruzar el río, también de lado. Está prohibido dejar a los dos
generales enfrentados en una columna abierta. Se gana por **jaque mate** o **ahogado**.

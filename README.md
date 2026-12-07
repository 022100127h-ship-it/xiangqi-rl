# Xiàngqí 象棋 — Agente de Aprendizaje por Refuerzo (Python)

Ajedrez chino (Xiàngqí) con **dos agentes independientes** (Rojo y Negro) que **aprenden por
refuerzo jugando entre sí**. Cada agente tiene su propio modelo (sus propios pesos) y aprende
por separado — no es un agente contra su copia. El motor implementa las **reglas reales** del
juego y la interfaz muestra el **entrenamiento en vivo**: las partidas, los resultados y cómo
cada agente va descubriendo el **valor de cada pieza** (se ven los dos paneles, Rojo y Negro).
Empiezan **desde cero** y aprenden desde la primera partida.

Todo el motor y el agente están en **Python**; la web los ejecuta en el navegador con
**PyScript/Pyodide**.

## Archivos

| Archivo | Qué es |
|---|---|
| `engine.py` | **Motor de reglas** (puro, sin interfaz). Tablero, movimientos de cada pieza, jaque, jaque mate / ahogado, general volador, etc. |
| `agent.py` | **El agente / modelo RL.** Función de valor lineal sobre el material, política negamax + α-β con ε-greedy, y la regla de aprendizaje **Monte-Carlo** (`learn`). Se instancian dos (Rojo y Negro). |
| `main.py` | Interfaz del juego: dibuja el tablero y corre el auto-juego en vivo sobre el navegador (PyScript). |
| `index.html` | **Página principal.** Carga PyScript y ejecuta `engine.py` + `agent.py` + `main.py` en el navegador. |
| `pyconfig.json` | Config de PyScript: carga `engine.py` y `agent.py` dentro del navegador. |
| `train.py` | *(Opcional)* Entrenador offline en Python: juega miles de partidas y guarda `model_py.json`. La web NO lo necesita (aprende en vivo). |
| `model_py.json` | *(Opcional)* Salida de `train.py`: pesos aprendidos + metadatos. |
| `standalone.html` | *(Opcional)* Versión **rápida** del juego en un solo archivo (misma lógica, pero en JavaScript embebido). Se abre con doble clic; útil si quieres velocidad. |

## El modelo (qué aprende por refuerzo)

El agente evalúa una posición con una **función de valor lineal** sobre el material:

```
V_rojo(estado) = Σ_i  w_i · (nº de piezas rojas tipo i − nº de piezas negras tipo i)
          i ∈ { Consejero, Elefante, Caballo, Carro, Cañón, Soldado }
```

Los **6 pesos `w` son el modelo**. No se programan a mano: el agente los aprende.

- **Política (`choose_move` en `agent.py`):** búsqueda *negamax* con poda alfa-beta usando `V`,
  con una fracción `ε` de jugadas aleatorias (exploración). Detecta jaque mate y ahogado.
- **Aprendizaje por refuerzo — Monte-Carlo (`learn` en `agent.py`, estilo TD-Gammon):** al
  terminar cada partida con resultado `z ∈ {+1 gana Rojo, 0 tablas, −1 gana Negro}`, cada
  posición visitada empuja los pesos hacia ese resultado:

  ```
  p = tanh(scale · V)
  w ← w + α · (z − p) · (1 − p²) · scale · features
  ```

  En la web, esto se dispara al cerrar cada partida en `main.py` (función `end_game`).

Tras el entrenamiento, los pesos convergen al orden real del Xiàngqí:
**Carro ≫ Caballo ≈ Cañón > Soldado > Consejero > Elefante** (el Carro es la pieza más fuerte).

## Ejecutar y desplegar

Es un sitio estático. **Sírvelo** (no lo abras con `file://`, porque PyScript carga `main.py`
y los `.py` por red):

```bash
# dentro de esta carpeta:
python -m http.server 8000
```

Luego abre `http://localhost:8000` y pulsa **▶ Entrenar**. La primera carga tarda unos
segundos (descarga el intérprete de Python) y luego queda en caché.

Para hospedarlo, sube esta carpeta tal cual a cualquier hosting estático
(GitHub Pages, Netlify, Vercel, Cloudflare Pages, S3…).

## Entrenar en Python (opcional)

Requiere [Python](https://python.org). Sin dependencias externas.

```bash
python engine.py            # auto-test del motor (debe decir 44 jugadas de apertura)
python train.py 1000 1      # entrena los 2 agentes y guarda model_py.json
```

## Reglas implementadas

General (帥/將) y Consejeros (仕/士) se mueven solo dentro del palacio; Elefantes (相/象)
saltan 2 en diagonal y no cruzan el río (y se bloquean por el "ojo"); el Caballo (傌/馬)
va en L pero se bloquea "por la pata"; el Carro (俥/車) se mueve como la torre; el Cañón
(炮/砲) se mueve como el carro pero **captura saltando una pieza-pantalla**; el Soldado
(兵/卒) avanza y, tras cruzar el río, también de lado. Está prohibido dejar a los dos
generales enfrentados en una columna abierta. Se gana por **jaque mate** o **ahogado**.

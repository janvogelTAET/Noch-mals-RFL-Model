"""Play one solo game and write it as a self-contained HTML replay.

Usage: python -m nochmal.viewer [--board boards/standard.txt] [--player greedy]
                                [--seed 1] [--out output/game.html] [--open]
"""
from __future__ import annotations

import argparse
import json
import random
import webbrowser
from pathlib import Path

from .engine import (COLS, COLUMN_POINTS_FIRST, COLUMN_POINTS_LATER, JOKER, ROWS, SOLO_ROUNDS,
                     START_JOKERS, Board, Move, Policy, State, roll)
from .policies import POLICIES


def dice_used(board: Board, move: Move, color_dice: list, number_dice: list) -> tuple[int, int]:
    """Indices of the color and number die a move uses (-1, -1 for passing)."""
    if not move.cells:
        return -1, -1
    r, c = next(iter(move.cells))
    color, n = board.color[r][c], len(move.cells)
    ci = color_dice.index(color) if color in color_dice else color_dice.index(JOKER)
    ni = number_dice.index(n) if n in number_dice else number_dice.index(JOKER)
    return ci, ni


def record_game(board: Board, policy: Policy, rng: random.Random,
                rounds: int = SOLO_ROUNDS) -> list[dict]:
    state = State(board)
    steps = [{"round": 0, "cells": [], "jokersLeft": state.jokers,
              "score": state.score(), "breakdown": state.score_breakdown()}]
    while not state.game_over(rounds):
        color_dice, number_dice = roll(rng)
        move = policy(state, state.legal_moves(color_dice, number_dice), rng)
        ci, ni = dice_used(board, move, color_dice, number_dice)
        state.apply(move)
        steps.append({
            "round": state.round,
            "colorDice": color_dice, "numberDice": number_dice,
            "usedColor": ci, "usedNumber": ni,
            "cells": sorted(move.cells), "jokersUsed": move.jokers_used,
            "jokersLeft": state.jokers,
            "score": state.score(), "breakdown": state.score_breakdown(),
            "doneColumns": state.completed_columns(), "doneColors": state.completed_colors(),
        })
    return steps


def render_html(board: Board, steps: list[dict], title: str) -> str:
    data = {
        "title": title,
        "rows": ROWS, "cols": COLS,
        "colors": ["".join(row) for row in board.color],
        "stars": [[r, c] for r in range(ROWS) for c in range(COLS) if board.star[r][c]],
        "pointsFirst": COLUMN_POINTS_FIRST, "pointsLater": COLUMN_POINTS_LATER,
        "startJokers": START_JOKERS,
        "steps": steps,
    }
    payload = json.dumps(data).replace("</", "<\\/")
    return TEMPLATE.replace("__TITLE__", title).replace("__DATA__", payload)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--board", default="boards/standard.txt")
    parser.add_argument("--player", default="greedy", choices=list(POLICIES))
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--rounds", type=int, default=SOLO_ROUNDS)
    parser.add_argument("--out", default="output/game.html")
    parser.add_argument("--open", action="store_true", help="open the replay in the browser")
    args = parser.parse_args()

    board = Board.load(args.board)
    steps = record_game(board, POLICIES[args.player], random.Random(args.seed), args.rounds)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    title = f"Noch mal! – {args.player} player, seed {args.seed}"
    out.write_text(render_html(board, steps, title), encoding="utf-8")
    print(f"{out}  final score {steps[-1]['score']}")
    if args.open:
        webbrowser.open(out.resolve().as_uri())


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
  :root {
    --g: #8cc63f; --y: #ffd200; --b: #4fc3f0; --p: #ec3b8f; --o: #f7941d;
    --bg: #eef0f3; --ink: #1c1d21; --muted: #6b6f78; --pad: #1c1d21;
  }
  * { box-sizing: border-box; }
  body { margin: 0; font: 15px/1.4 system-ui, -apple-system, "Segoe UI", sans-serif;
         background: var(--bg); color: var(--ink); }
  main { max-width: 1120px; margin: 0 auto; padding: 24px; }
  h1 { font-size: 20px; margin: 0 0 16px; }
  .layout { display: flex; gap: 24px; align-items: flex-start; flex-wrap: wrap; }

  .pad { background: var(--pad); border-radius: 14px; padding: 14px; }
  .grid { display: grid; grid-template-columns: repeat(15, 38px); gap: 4px; }
  .label, .pts { height: 26px; border-radius: 6px; background: #fff; display: flex;
                 align-items: center; justify-content: center; font-weight: 700; font-size: 14px; }
  .label.start { color: #e0201b; }
  .label.done { background: #ffe680; }
  .pts { height: 22px; font-size: 13px; margin-top: 2px; }
  .pts.later { color: var(--muted); }
  .pts.start { color: #e0201b; }
  .cell { width: 38px; height: 38px; border-radius: 7px; position: relative;
          display: flex; align-items: center; justify-content: center; }
  .cell .star { color: rgba(255,255,255,.85); font-size: 24px; line-height: 1; }
  .cell.marked::after { content: "✕"; position: absolute; inset: 0; display: flex;
          align-items: center; justify-content: center; font-size: 30px; font-weight: 900;
          color: #111; }
  .cell.new { outline: 3px solid #fff; outline-offset: -1px;
              box-shadow: 0 0 0 3px #111, 0 0 14px 4px rgba(255,255,255,.7); z-index: 1; }
  .gap { height: 8px; grid-column: 1 / -1; }

  .panel { flex: 1; min-width: 300px; background: #fff; border-radius: 14px; padding: 18px; }
  .panel h2 { font-size: 13px; text-transform: uppercase; letter-spacing: .05em;
              color: var(--muted); margin: 16px 0 8px; }
  .panel h2:first-child { margin-top: 0; }
  .round { font-size: 26px; font-weight: 700; }
  .dice { display: flex; gap: 8px; }
  .die { width: 40px; height: 40px; border-radius: 8px; border: 2px solid #d0d3d9;
         display: flex; align-items: center; justify-content: center;
         font-weight: 800; font-size: 20px; background: #fff; }
  .die.joker { background: #222; color: #fff; border-color: #222; }
  .die.used { box-shadow: 0 0 0 3px #fff, 0 0 0 6px #111; }
  .die.unused { opacity: .35; }
  .move { font-size: 16px; font-weight: 600; min-height: 22px; }
  .jokers { display: flex; gap: 5px; }
  .jk { width: 24px; height: 24px; border-radius: 50%; border: 2px solid #111;
        display: flex; align-items: center; justify-content: center; font-weight: 800; }
  .jk.spent { background: #111; color: #fff; }
  table { border-collapse: collapse; width: 100%; }
  td { padding: 3px 0; }
  td:last-child { text-align: right; font-variant-numeric: tabular-nums; }
  tr.total td { border-top: 2px solid #111; font-weight: 800; font-size: 18px; padding-top: 6px; }

  .controls { display: flex; gap: 8px; align-items: center; margin-top: 18px; flex-wrap: wrap; }
  button { font: inherit; font-weight: 600; border: 0; border-radius: 8px; padding: 8px 12px;
           background: #111; color: #fff; cursor: pointer; min-width: 44px; }
  button:disabled { opacity: .3; cursor: default; }
  input[type=range] { flex: 1; min-width: 160px; }
  .hint { color: var(--muted); font-size: 13px; margin-top: 8px; }
</style>
</head>
<body>
<main>
  <h1 id="title"></h1>
  <div class="layout">
    <div class="pad"><div class="grid" id="grid"></div></div>
    <div class="panel">
      <h2>Round</h2>
      <div class="round" id="round"></div>
      <h2>Roll</h2>
      <div class="dice" id="colorDice"></div>
      <div class="dice" id="numberDice" style="margin-top:8px"></div>
      <h2>Move</h2>
      <div class="move" id="move"></div>
      <h2>Jokers</h2>
      <div class="jokers" id="jokers"></div>
      <h2>Score</h2>
      <table id="score"></table>
      <div class="controls">
        <button id="first" title="First (Home)">⏮</button>
        <button id="prev" title="Previous (←)">◀</button>
        <button id="play" title="Play / pause (Space)">▶</button>
        <button id="next" title="Next (→)">▶|</button>
        <button id="last" title="Last (End)">⏭</button>
        <input type="range" id="slider" min="0" value="0">
      </div>
      <div class="hint">Keys: ← → step, Space play/pause, Home/End jump.</div>
    </div>
  </div>
</main>
<script>
const DATA = __DATA__;
const COLOR_NAMES = { g: "green", y: "yellow", b: "blue", p: "pink", o: "orange" };
const LETTERS = "ABCDEFGHIJKLMNO";
const START_COL = 7;
const stars = new Set(DATA.stars.map(([r, c]) => r * 100 + c));
const grid = document.getElementById("grid");
document.getElementById("title").textContent = DATA.title;

const labels = [], cells = [];
for (let c = 0; c < DATA.cols; c++) {
  const el = document.createElement("div");
  el.className = "label" + (c === START_COL ? " start" : "");
  el.textContent = LETTERS[c];
  grid.appendChild(el); labels.push(el);
}
for (let r = 0; r < DATA.rows; r++) {
  for (let c = 0; c < DATA.cols; c++) {
    const el = document.createElement("div");
    const col = DATA.colors[r][c];
    el.className = "cell";
    el.style.background = `var(--${col})`;
    el.title = `${LETTERS[c]}${r + 1} ${COLOR_NAMES[col]}${stars.has(r * 100 + c) ? " (star)" : ""}`;
    if (stars.has(r * 100 + c)) el.innerHTML = '<span class="star">★</span>';
    grid.appendChild(el); cells.push(el);
  }
}
grid.appendChild(Object.assign(document.createElement("div"), { className: "gap" }));
for (const [list, cls] of [[DATA.pointsFirst, "pts"], [DATA.pointsLater, "pts later"]]) {
  list.forEach((p, c) => {
    const el = document.createElement("div");
    el.className = cls + (c === START_COL ? " start" : "");
    el.textContent = p;
    grid.appendChild(el);
  });
}

const steps = DATA.steps;
const slider = document.getElementById("slider");
slider.max = steps.length - 1;
let current = 0, timer = null;

function die(face, kind, state) {
  const el = document.createElement("div");
  el.className = "die " + state;
  if (face === "?") { el.classList.add("joker"); el.textContent = "?"; }
  else if (kind === "color") { el.style.background = `var(--${face})`; el.style.borderColor = `var(--${face})`; }
  else el.textContent = face;
  return el;
}

function show(i) {
  current = Math.max(0, Math.min(steps.length - 1, i));
  const s = steps[current];
  const marked = new Set(), fresh = new Set(s.cells.map(([r, c]) => r * 100 + c));
  for (let k = 1; k <= current; k++) steps[k].cells.forEach(([r, c]) => marked.add(r * 100 + c));
  cells.forEach((el, idx) => {
    const key = Math.floor(idx / DATA.cols) * 100 + (idx % DATA.cols);
    el.classList.toggle("marked", marked.has(key));
    el.classList.toggle("new", fresh.has(key));
  });
  labels.forEach((el, c) => el.classList.toggle("done", (s.doneColumns || []).includes(c)));

  document.getElementById("round").textContent =
    current === 0 ? "Start" : `${s.round} / ${steps.length - 1}`;
  const cd = document.getElementById("colorDice"), nd = document.getElementById("numberDice");
  cd.replaceChildren(); nd.replaceChildren();
  if (s.colorDice) {
    const pass = s.usedColor < 0;
    s.colorDice.forEach((f, k) => cd.appendChild(die(f, "color", pass ? "" : k === s.usedColor ? "used" : "unused")));
    s.numberDice.forEach((f, k) => nd.appendChild(die(f, "number", pass ? "" : k === s.usedNumber ? "used" : "unused")));
  }
  let text = "";
  if (current > 0) {
    if (!s.cells.length) text = "Pass";
    else {
      const [r, c] = s.cells[0];
      const names = s.cells.map(([r, c]) => LETTERS[c] + (r + 1)).join(", ");
      text = `${s.cells.length}× ${COLOR_NAMES[DATA.colors[r][c]]}: ${names}`;
      if (s.jokersUsed) text += ` (${s.jokersUsed} joker${s.jokersUsed > 1 ? "s" : ""})`;
    }
  }
  document.getElementById("move").textContent = text;

  const jk = document.getElementById("jokers"); jk.replaceChildren();
  for (let k = 0; k < DATA.startJokers; k++) {
    const el = document.createElement("div");
    el.className = "jk" + (k < DATA.startJokers - s.jokersLeft ? " spent" : "");
    el.textContent = "!";
    jk.appendChild(el);
  }
  const b = s.breakdown;
  document.getElementById("score").innerHTML =
    `<tr><td>Columns</td><td>${b.columns}</td></tr>` +
    `<tr><td>Colors</td><td>${b.colors}</td></tr>` +
    `<tr><td>Unused jokers</td><td>+${b.jokers}</td></tr>` +
    `<tr><td>Open stars</td><td>${b.stars}</td></tr>` +
    `<tr class="total"><td>Total</td><td>${s.score}</td></tr>`;

  slider.value = current;
  document.getElementById("first").disabled = document.getElementById("prev").disabled = current === 0;
  document.getElementById("last").disabled = document.getElementById("next").disabled = current === steps.length - 1;
}

function togglePlay() {
  const btn = document.getElementById("play");
  if (timer) { clearInterval(timer); timer = null; btn.textContent = "▶"; return; }
  if (current === steps.length - 1) show(0);
  btn.textContent = "⏸";
  timer = setInterval(() => {
    if (current >= steps.length - 1) return togglePlay();
    show(current + 1);
  }, 700);
}

document.getElementById("first").onclick = () => show(0);
document.getElementById("prev").onclick = () => show(current - 1);
document.getElementById("next").onclick = () => show(current + 1);
document.getElementById("last").onclick = () => show(steps.length - 1);
document.getElementById("play").onclick = togglePlay;
slider.oninput = () => show(+slider.value);
document.addEventListener("keydown", e => {
  if (e.key === "ArrowRight") show(current + 1);
  else if (e.key === "ArrowLeft") show(current - 1);
  else if (e.key === "Home") show(0);
  else if (e.key === "End") show(steps.length - 1);
  else if (e.key === " ") { e.preventDefault(); togglePlay(); }
});
show(0);
</script>
</body>
</html>
"""


if __name__ == "__main__":
    main()

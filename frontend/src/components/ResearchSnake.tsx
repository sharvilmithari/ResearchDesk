"use client";

import { useEffect, useReducer, type KeyboardEvent } from "react";
import { ChevronDown, ChevronLeft, ChevronRight, ChevronUp } from "lucide-react";

const boardSize = 14;
const moveInterval = 185;

const directions = {
  up: { x: 0, y: -1, label: "Up", icon: ChevronUp, position: "col-start-2 row-start-1" },
  left: { x: -1, y: 0, label: "Left", icon: ChevronLeft, position: "col-start-1 row-start-2" },
  down: { x: 0, y: 1, label: "Down", icon: ChevronDown, position: "col-start-2 row-start-2" },
  right: { x: 1, y: 0, label: "Right", icon: ChevronRight, position: "col-start-3 row-start-2" },
} as const;

type Direction = keyof typeof directions;
type Cell = { x: number; y: number };

const keys = new Map<string, Direction>([
  ["arrowup", "up"], ["w", "up"],
  ["arrowleft", "left"], ["a", "left"],
  ["arrowdown", "down"], ["s", "down"],
  ["arrowright", "right"], ["d", "right"],
]);

type Game = {
  phase: "idle" | "ready" | "playing" | "paused" | "lost" | "won";
  snake: Cell[];
  food: Cell | null;
  direction: Direction;
  nextDirection: Direction | null;
};

type Action =
  | { type: "open" | "play" | "pause" | "close" }
  | { type: "turn"; direction: Direction }
  | { type: "step"; roll: number };

const initialGame: Game = {
  phase: "ready",
  snake: [{ x: 5, y: 7 }, { x: 4, y: 7 }, { x: 3, y: 7 }],
  food: { x: 9, y: 5 },
  direction: "right",
  nextDirection: null,
};

function matches(cell: Cell, other: Cell) {
  return cell.x === other.x && cell.y === other.y;
}

function placeFood(snake: Cell[], roll: number): Cell | null {
  const occupied = new Set(snake.map(({ x, y }) => y * boardSize + x));
  const spaces = Array.from({ length: boardSize * boardSize }, (_, index) => index)
    .filter(index => !occupied.has(index));
  if (spaces.length === 0) return null;
  const index = spaces[Math.floor(roll * spaces.length)];
  return { x: index % boardSize, y: Math.floor(index / boardSize) };
}

function gameReducer(game: Game, action: Action): Game {
  switch (action.type) {
    case "open":
      return initialGame;
    case "play":
      return { ...(game.phase === "paused" ? game : initialGame), phase: "playing" };
    case "pause":
      return game.phase === "playing" ? { ...game, phase: "paused" } : game;
    case "close":
      return { ...initialGame, phase: "idle" };
    case "turn": {
      if (game.phase !== "playing" || game.nextDirection || action.direction === game.direction) return game;
      const current = directions[game.direction];
      const next = directions[action.direction];
      if (current.x + next.x === 0 && current.y + next.y === 0) return game;
      return { ...game, nextDirection: action.direction };
    }
    case "step": {
      if (game.phase !== "playing") return game;
      const direction = game.nextDirection ?? game.direction;
      const { x, y } = directions[direction];
      const head = { x: game.snake[0].x + x, y: game.snake[0].y + y };
      const eating = game.food !== null && matches(head, game.food);
      const body = eating ? game.snake : game.snake.slice(0, -1);
      if (head.x < 0 || head.x >= boardSize || head.y < 0 || head.y >= boardSize ||
        body.some(cell => matches(cell, head))) {
        return { ...game, phase: "lost" };
      }
      const snake = [head, ...body];
      const food = eating ? placeFood(snake, action.roll) : game.food;
      return { phase: food ? "playing" : "won", snake, food, direction, nextDirection: null };
    }
  }
}

function gridPosition({ x, y }: Cell) {
  return { gridColumn: x + 1, gridRow: y + 1 };
}

export default function ResearchSnake() {
  const [game, dispatch] = useReducer(gameReducer, initialGame);
  const playing = game.phase === "playing";
  const open = game.phase !== "idle";

  useEffect(() => {
    if (!playing) return;
    const timer = window.setInterval(() => dispatch({ type: "step", roll: Math.random() }), moveInterval);
    const pauseWhenHidden = () => {
      if (document.hidden) dispatch({ type: "pause" });
    };
    document.addEventListener("visibilitychange", pauseWhenHidden);
    return () => {
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", pauseWhenHidden);
    };
  }, [playing]);

  function handleKey(event: KeyboardEvent<HTMLElement>) {
    if (!playing || event.altKey || event.ctrlKey || event.metaKey) return;
    const direction = keys.get(event.key.toLowerCase());
    if (direction) {
      event.preventDefault();
      dispatch({ type: "turn", direction });
    }
  }

  const playLabel = playing ? "Pause" : game.phase === "paused" ? "Resume" : game.phase === "ready" ? "Play Snake" : "Play again";
  const status = game.phase === "lost" ? "Game over. " : game.phase === "won" ? "Board cleared. " : game.phase === "paused" ? "Paused. " : "";

  return (
    <section className="space-y-4 rounded-xl border border-zinc-500/25 bg-zinc-500/5 p-3.5 sm:p-4" aria-labelledby="research-snake-title" onKeyDown={handleKey}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 id="research-snake-title" className="text-base font-semibold">Snake</h2>
          <p className="muted mt-0.5 text-sm">Play while you wait for your report.</p>
        </div>
        <button type="button" className="quiet min-h-10 font-medium" aria-expanded={open}
          aria-controls={open ? "research-snake-game" : undefined} onClick={() => dispatch({ type: open ? "close" : "open" })}>
          {open ? "Hide game" : "Show game"}
        </button>
      </div>
      {open && (
        <div id="research-snake-game" className="grid justify-items-center gap-4 border-t border-zinc-500/20 pt-4 sm:grid-cols-[auto_minmax(0,1fr)] sm:items-center sm:justify-items-start sm:gap-6">
          <div className="grid aspect-square w-56 max-w-full overflow-hidden rounded-xl border border-white/10 bg-zinc-950"
            style={{
              gridTemplate: "repeat(" + boardSize + ", minmax(0, 1fr)) / repeat(" + boardSize + ", minmax(0, 1fr))",
              backgroundImage: "linear-gradient(to right, #ffffff16 1px, transparent 1px), linear-gradient(to bottom, #ffffff16 1px, transparent 1px)",
              backgroundSize: 100 / boardSize + "% " + 100 / boardSize + "%",
            }}
            aria-hidden="true">
            {game.snake.map((cell, index) => (
              <span key={cell.y * boardSize + cell.x} style={gridPosition(cell)}
                className={"m-px rounded-[3px] " + (index === 0 ? "bg-emerald-300" : "bg-emerald-600")} />
            ))}
            {game.food && <span style={gridPosition(game.food)} className="m-[2px] rounded-full bg-amber-300" />}
          </div>
          <div className="flex flex-col items-center gap-3 text-center sm:items-start sm:text-left">
            <p className="text-sm font-semibold tabular-nums" role="status">
              {status}Score {game.snake.length - initialGame.snake.length}
            </p>
            <p className="muted text-xs leading-relaxed">Use the arrow keys, WASD, or the buttons. Collect the dots and avoid the edges and your tail.</p>
            <button type="button" className="primary min-h-11" onClick={event => {
              event.currentTarget.focus();
              dispatch({ type: playing ? "pause" : "play" });
            }}>{playLabel}</button>
            <div className="grid grid-cols-3 gap-1" role="group" aria-label="Snake direction controls">
              {(Object.keys(directions) as Direction[]).map(direction => {
                const { label, icon: Icon, position } = directions[direction];
                return (
                  <button key={direction} type="button" className={"quiet grid size-11 place-items-center p-0 " + position}
                    aria-label={"Move " + label.toLowerCase()} disabled={!playing}
                    onClick={() => dispatch({ type: "turn", direction })}>
                    <Icon size={18} aria-hidden="true" />
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </section>
  );
}

import type { CandidateHeat, CellValue, PlayerId, Point, WinState } from "../core/types";

export interface GobanRenderState {
  readonly size: number;
  readonly board: readonly CellValue[];
  readonly lastMove: Point | null;
  readonly hoverMove: Point | null;
  readonly activePlayer: PlayerId;
  readonly win: WinState;
  readonly pv: readonly Point[];
  readonly heatmap: readonly CandidateHeat[];
  readonly showPv: boolean;
  readonly showHeatmap: boolean;
  readonly interactive: boolean;
  readonly puzzleHints: readonly Point[];
}

const HOSHI_20: readonly Point[] = [
  { x: 3, y: 3 },
  { x: 16, y: 3 },
  { x: 3, y: 16 },
  { x: 16, y: 16 },
  { x: 10, y: 10 },
];

export class GobanCanvas {
  private readonly canvas: HTMLCanvasElement;
  private readonly ctx: CanvasRenderingContext2D;
  private readonly onPlay: (pt: Point) => void;
  private state: GobanRenderState;
  private cursor: Point = { x: 10, y: 10 };
  private cssSize = 600;
  private pad = 28;
  private step = 28;
  private readonly observer: ResizeObserver;

  constructor(
    canvas: HTMLCanvasElement,
    initial: GobanRenderState,
    onPlay: (pt: Point) => void,
  ) {
    this.canvas = canvas;
    const ctx = canvas.getContext("2d");
    if (!ctx) {
      throw new Error("2D canvas context unavailable");
    }
    this.ctx = ctx;
    this.state = initial;
    this.onPlay = onPlay;

    this.canvas.addEventListener("pointermove", this.handlePointerMove);
    this.canvas.addEventListener("pointerleave", this.handlePointerLeave);
    this.canvas.addEventListener("click", this.handleClick);
    this.canvas.addEventListener("keydown", this.handleKeyDown);

    this.observer = new ResizeObserver(() => this.resizeAndDraw());
    this.observer.observe(this.canvas);
    this.resizeAndDraw();
  }

  update(next: GobanRenderState): void {
    this.state = next;
    this.draw();
  }

  dispose(): void {
    this.observer.disconnect();
    this.canvas.removeEventListener("pointermove", this.handlePointerMove);
    this.canvas.removeEventListener("pointerleave", this.handlePointerLeave);
    this.canvas.removeEventListener("click", this.handleClick);
    this.canvas.removeEventListener("keydown", this.handleKeyDown);
  }

  private resizeAndDraw(): void {
    const rect = this.canvas.getBoundingClientRect();
    const width = Math.max(260, Math.floor(rect.width));
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    this.cssSize = width;
    this.canvas.width = Math.floor(width * dpr);
    this.canvas.height = Math.floor(width * dpr);
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    this.pad = Math.max(22, Math.round(width * 0.048));
    this.step = (width - this.pad * 2) / Math.max(1, this.state.size - 1);
    this.draw();
  }

  private coordFromEvent(event: MouseEvent): Point | null {
    const rect = this.canvas.getBoundingClientRect();
    const px = event.clientX - rect.left;
    const py = event.clientY - rect.top;
    const gx = Math.round((px - this.pad) / this.step);
    const gy = Math.round((py - this.pad) / this.step);
    if (gx < 0 || gy < 0 || gx >= this.state.size || gy >= this.state.size) {
      return null;
    }
    return { x: gx, y: gy };
  }

  private readonly handlePointerMove = (event: PointerEvent): void => {
    if (!this.state.interactive) return;
    const pt = this.coordFromEvent(event);
    const prev = this.state.hoverMove;
    if (prev?.x === pt?.x && prev?.y === pt?.y) return;
    this.state = { ...this.state, hoverMove: pt };
    if (pt) this.cursor = pt;
    this.draw();
  };

  private readonly handlePointerLeave = (): void => {
    if (this.state.hoverMove === null) return;
    this.state = { ...this.state, hoverMove: null };
    this.draw();
  };

  private readonly handleClick = (event: MouseEvent): void => {
    if (!this.state.interactive) return;
    const pt = this.coordFromEvent(event);
    if (!pt) return;
    this.cursor = pt;
    this.onPlay(pt);
  };

  private readonly handleKeyDown = (event: KeyboardEvent): void => {
    if (!this.state.interactive) return;
    const max = this.state.size - 1;
    let handled = true;
    switch (event.key) {
      case "ArrowUp":
        this.cursor = { x: this.cursor.x, y: Math.max(0, this.cursor.y - 1) };
        break;
      case "ArrowDown":
        this.cursor = { x: this.cursor.x, y: Math.min(max, this.cursor.y + 1) };
        break;
      case "ArrowLeft":
        this.cursor = { x: Math.max(0, this.cursor.x - 1), y: this.cursor.y };
        break;
      case "ArrowRight":
        this.cursor = { x: Math.min(max, this.cursor.x + 1), y: this.cursor.y };
        break;
      case "Enter":
      case " ":
        this.onPlay(this.cursor);
        break;
      default:
        handled = false;
    }
    if (handled) {
      event.preventDefault();
      this.state = { ...this.state, hoverMove: this.cursor };
      this.draw();
    }
  };

  private draw(): void {
    const { ctx, cssSize, pad, step } = this;
    const n = this.state.size;
    ctx.clearRect(0, 0, cssSize, cssSize);

    // Board surface
    const bgGrad = ctx.createLinearGradient(0, 0, cssSize, cssSize);
    bgGrad.addColorStop(0, "#111822");
    bgGrad.addColorStop(1, "#0b1017");
    ctx.fillStyle = bgGrad;
    ctx.fillRect(0, 0, cssSize, cssSize);

    // Subtle inner frame
    ctx.strokeStyle = "#223042";
    ctx.lineWidth = 1;
    ctx.strokeRect(pad - 0.5, pad - 0.5, step * (n - 1) + 1, step * (n - 1) + 1);

    // Grid lines
    ctx.beginPath();
    for (let i = 0; i < n; i += 1) {
      const pos = Math.round(pad + i * step) + 0.5;
      ctx.moveTo(pad, pos);
      ctx.lineTo(pad + step * (n - 1), pos);
      ctx.moveTo(pos, pad);
      ctx.lineTo(pos, pad + step * (n - 1));
    }
    ctx.strokeStyle = "#1f2c3d";
    ctx.lineWidth = 1;
    ctx.stroke();

    // Coordinate indices (0..19)
    ctx.fillStyle = "#6e8198";
    ctx.font = `500 ${Math.max(9, Math.round(step * 0.34))}px "JetBrains Mono", monospace`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    for (let i = 0; i < n; i += 1) {
      if (cssSize < 380 && i % 2 === 1) continue;
      const pos = pad + i * step;
      ctx.fillText(String(i), pos, pad * 0.44);
      ctx.fillText(String(i), pad * 0.44, pos);
    }

    // Star points (hoshi) on 20x20 board
    if (n === 20) {
      ctx.fillStyle = "#3a4f69";
      for (const h of HOSHI_20) {
        ctx.beginPath();
        ctx.arc(pad + h.x * step, pad + h.y * step, Math.max(2.5, step * 0.11), 0, Math.PI * 2);
        ctx.fill();
      }
    }

    // Candidate threat heatmap overlay
    if (this.state.showHeatmap && this.state.heatmap.length > 0) {
      const maxScore = Math.max(1, ...this.state.heatmap.map((c) => Math.abs(c.score)));
      for (const item of this.state.heatmap) {
        const idx = item.y * n + item.x;
        if (this.state.board[idx] !== 0) continue;
        const norm = Math.max(0.15, Math.min(1, Math.log10(Math.abs(item.score) + 10) / Math.log10(maxScore + 10)));
        const cx = pad + item.x * step;
        const cy = pad + item.y * step;
        ctx.fillStyle = `rgba(251, 113, 133, ${(0.12 + norm * 0.36).toFixed(2)})`;
        ctx.beginPath();
        ctx.arc(cx, cy, step * 0.36, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    // Puzzle hint markers
    for (const hint of this.state.puzzleHints) {
      const cx = pad + hint.x * step;
      const cy = pad + hint.y * step;
      ctx.strokeStyle = "#fb7185";
      ctx.lineWidth = 2;
      ctx.setLineDash([4, 3]);
      ctx.beginPath();
      ctx.arc(cx, cy, step * 0.42, 0, Math.PI * 2);
      ctx.stroke();
      ctx.setLineDash([]);
    }

    // Stones
    const radius = step * 0.43;
    for (let y = 0; y < n; y += 1) {
      for (let x = 0; x < n; x += 1) {
        const cell = this.state.board[y * n + x];
        if (cell === 0 || cell === undefined) continue;
        this.drawStone(pad + x * step, pad + y * step, radius, cell, 1);
      }
    }

    // Principal Variation ghost stones
    if (this.state.showPv && this.state.pv.length > 0 && this.state.win.winner === 0) {
      let side: PlayerId = this.state.activePlayer;
      this.state.pv.slice(0, 6).forEach((pt, idx) => {
        if (this.state.board[pt.y * n + pt.x] === 0) {
          const cx = pad + pt.x * step;
          const cy = pad + pt.y * step;
          this.drawStone(cx, cy, radius * 0.85, side, 0.34);
          ctx.fillStyle = "#fb7185";
          ctx.font = `700 ${Math.max(10, Math.round(step * 0.38))}px "JetBrains Mono", monospace`;
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText(String(idx + 1), cx, cy);
        }
        side = side === 1 ? 2 : 1;
      });
    }

    // Last move highlight ring
    if (this.state.lastMove) {
      const lm = this.state.lastMove;
      const cx = pad + lm.x * step;
      const cy = pad + lm.y * step;
      ctx.strokeStyle = "#fb7185";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(cx, cy, radius * 0.42, 0, Math.PI * 2);
      ctx.stroke();
    }

    // Winning 5-in-a-row line
    if (this.state.win.winner !== 0 && this.state.win.line.length >= 2) {
      const first = this.state.win.line[0]!;
      const last = this.state.win.line[this.state.win.line.length - 1]!;
      ctx.strokeStyle = "#fb7185";
      ctx.lineWidth = Math.max(3, step * 0.14);
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(pad + first.x * step, pad + first.y * step);
      ctx.lineTo(pad + last.x * step, pad + last.y * step);
      ctx.stroke();
    }

    // Hover preview
    const hov = this.state.hoverMove;
    if (hov && this.state.interactive && this.state.win.winner === 0) {
      if (this.state.board[hov.y * n + hov.x] === 0) {
        const cx = pad + hov.x * step;
        const cy = pad + hov.y * step;
        this.drawStone(cx, cy, radius, this.state.activePlayer, 0.45);
        ctx.strokeStyle = "#fb7185";
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.arc(cx, cy, radius, 0, Math.PI * 2);
        ctx.stroke();
      }
    }
  }

  private drawStone(cx: number, cy: number, radius: number, player: PlayerId, alpha: number): void {
    const { ctx } = this;
    ctx.save();
    ctx.globalAlpha = alpha;
    const grad = ctx.createRadialGradient(
      cx - radius * 0.32,
      cy - radius * 0.32,
      radius * 0.1,
      cx,
      cy,
      radius,
    );
    if (player === 1) {
      // Player 1: Obsidian / Rose-rimmed dark stone
      grad.addColorStop(0, "#3a4b61");
      grad.addColorStop(0.55, "#111923");
      grad.addColorStop(1, "#05080d");
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(cx, cy, radius, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "rgba(251, 113, 133, 0.6)";
      ctx.lineWidth = 1.2;
      ctx.stroke();
    } else {
      // Player 2: Warm alabaster / amber-tinted stone
      grad.addColorStop(0, "#fff8ec");
      grad.addColorStop(0.65, "#e6d2b5");
      grad.addColorStop(1, "#b89a72");
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(cx, cy, radius, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "rgba(232, 169, 92, 0.65)";
      ctx.lineWidth = 1.2;
      ctx.stroke();
    }
    ctx.restore();
  }
}

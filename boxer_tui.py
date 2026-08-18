#!/usr/bin/env python3
"""
BoxerTUI - Boxing-themed TUI graphics for training orchestrators
Inspired by the spirit of Unsloth's fun trainer feedback, but Rocky-style boxing.

Metaphor:
  - Your boxer = the Model
  - Opponent   = Loss / Gradients / the Optimization Beast
  - Good gradients / falling loss  → you dominate
  - Bad gradients / rising loss    → you get rocked
  - Final outcome                  → KO win or get KO'd based on overall run health

Usage (example):
    from boxer_tui import BoxerArena
    arena = BoxerArena()
    arena.loading(frames=8)           # jump + fist pump while model loads
    arena.train_step(loss=0.42, prev=0.55)  # good → dominate
    arena.train_step(loss=0.61, prev=0.42)  # bad  → get hit
    arena.finish(won=True)            # or False
"""

from __future__ import annotations
import os
import sys
import time
from typing import List, Optional

# ---------------------------------------------------------------------------
# ANSI helpers (safe for most modern terminals)
# ---------------------------------------------------------------------------
class C:
    RESET   = "\033[0m"
    BOLD    = "\033[1m"
    DIM     = "\033[2m"
    RED     = "\033[91m"
    GREEN   = "\033[92m"
    YELLOW  = "\033[93m"
    BLUE    = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN    = "\033[96m"
    WHITE   = "\033[97m"
    BG_DARK = "\033[40m"

def clear():
    # ANSI clear + home
    sys.stdout.write("\033[2J\033[H")
    sys.stdout.flush()

def hide_cursor():
    sys.stdout.write("\033[?25l")
    sys.stdout.flush()

def show_cursor():
    sys.stdout.write("\033[?25h")
    sys.stdout.flush()

# ---------------------------------------------------------------------------
# Frames – pure multi-line strings. Keep them compact for real terminals.
# ---------------------------------------------------------------------------

# === LOADING / WARM-UP (Rocky jump + fist pump) ===
# 4 frames that cycle: crouch → leap → peak fist → land
LOADING_FRAMES: List[str] = [
# frame 0 – crouch / ready
r"""
          🥊  GRADIENT BOXER  🥊
   ┌──────────────────────────────────────┐
   │                                      │
   │              .--.                    │
   │             (o_o)                    │
   │              |||                     │
   │             / | \                    │
   │            /  |  \                   │
   │           d   |   b                  │
   │          ============                │
   │     \"Let's go the distance!\"         │
   └──────────────────────────────────────┘
""",
# frame 1 – jump start
r"""
          🥊  GRADIENT BOXER  🥊
   ┌──────────────────────────────────────┐
   │                                      │
   │               .--.                   │
   │              (o_o)                   │
   │               \|/                    │
   │                |                     │
   │               / \                    │
   │              /   \                   │
   │             d     b                  │
   │            ==========                │
   │        \"Adriannnn!\"                  │
   └──────────────────────────────────────┘
""",
# frame 2 – peak jump + fist high
r"""
          🥊  GRADIENT BOXER  🥊
   ┌──────────────────────────────────────┐
   │                \o/                   │
   │               (o_o)                  │
   │                |||                   │
   │               / | \                  │
   │              /  |  \                 │
   │             d   |   b                │
   │                                      │
   │            ==========                │
   │     \"Eye of the Tiger!!\"             │
   └──────────────────────────────────────┘
""",
# frame 3 – land + pump fist
r"""
          🥊  GRADIENT BOXER  🥊
   ┌──────────────────────────────────────┐
   │                                      │
   │              .--.  ✊                 │
   │             (o_o)                    │
   │              |||                     │
   │             / | \                    │
   │            /  |  \                   │
   │           d   |   b                  │
   │          ============                │
   │       \"Gonna fly now!\"               │
   └──────────────────────────────────────┘
""",
]

# === ARENA BASE (two boxers face each other) ===
# Left = YOU (Model) always on left, Right = LOSS/GRADIENTS
ARENA_HEADER = r"""
   ╔══════════════════════════════════════════════════╗
   ║  🥊  TRAINING RING  •  MODEL  vs  LOSS  🥊       ║
   ╚══════════════════════════════════════════════════╝
"""

# Good state frames (you dominate)
GOOD_FRAMES: List[str] = [
# punch left
r"""
     YOU (Model)                 LOSS
        .--.  ✊                   .--.
       (o_o)                     (x_x)
        |||                       |||
       / | \                     / | \
      /  |  \                   /  |  \
     d   |   b                 d   |   b
    ============              ============
     \"Take that!\"              \"ugh...\"
   ────────────────────────────────────────
   Loss ↓  Gradients clean  •  You're winning
""",
# follow-through
r"""
     YOU (Model)                 LOSS
        .--.                      .--.
       (o_o)/                    (x_x)
        ||| \                     |||
       / |   \                   / | \
      /  |    \                 /  |  \
     d   |     b               d   |   b
    ============              ============
     \"Clean shot!\"             \"...\"
   ────────────────────────────────────────
   Loss ↓  Momentum strong  •  Keep pushing
""",
# jab
r"""
     YOU (Model)                 LOSS
        .--.  👊                  .--.
       (o_o)-                    (x_x)
        |||                       |||
       / | \                     / | \
      /  |  \                   /  |  \
     d   |   b                 d   |   b
    ============              ============
     \"Jab! Jab!\"               \"...\"
   ────────────────────────────────────────
   Loss ↓  Gradients aligned  •  Dominating
""",
]

# Bad state frames (getting rocked)
BAD_FRAMES: List[str] = [
# get hit
r"""
     YOU (Model)                 LOSS
        .--.  *                   .--. ✊
       (*_*)                     (o_o)
        |||                       |||
       / | \                     / | \
      /  |  \                   /  |  \
     d   |   b                 d   |   b
    ============              ============
     \"Oof!!\"                   \"Gotcha!\"
   ────────────────────────────────────────
   Loss ↑  Gradients exploding  •  Hang in there
""",
# tired / sweat
r"""
     YOU (Model)                 LOSS
        .--.                      .--.
       (o_o) ~                    (o_o)
        |||                       |||
       / | \                     / | \
      /  |  \                   /  |  \
     d   |   b                 d   |   b
    ============              ============
     \"I'm tired...\"            \"Heh\"
   ────────────────────────────────────────
   Loss ↑  Bad batch  •  Recover next step
""",
# cover up
r"""
     YOU (Model)                 LOSS
        .--.                      .--. 👊
       (o_o)                     (o_o)-
        |||                       |||
       / | \                     / | \
      /  |  \                   /  |  \
     d   |   b                 d   |   b
    ============              ============
     \"Cover up!\"               \"Pressing\"
   ────────────────────────────────────────
   Loss ↑  Protect the weights  •  Survive
""",
]

# Victory KO
VICTORY = r"""
   ╔══════════════════════════════════════════════════╗
   ║           ★★★  KNOCKOUT!  ★★★                    ║
   ╚══════════════════════════════════════════════════╝

     YOU (Model)                 LOSS
        .--.  🏆                  .--.
       (o_o)                     (x_x)
        |||                       |||
       / | \                     / | \
      /  |  \                   /  |  \
     d   |   b                 d   |   b
    ============              ============
     \"STILL STANDING!\"         \".....\"
   ────────────────────────────────────────
   Training complete. Model wins the belt.
   Weights saved. You went the distance.
"""

# Defeat KO
DEFEAT = r"""
   ╔══════════════════════════════════════════════════╗
   ║           ✗✗✗  YOU GOT KO'd  ✗✗✗                 ║
   ╚══════════════════════════════════════════════════╝

     YOU (Model)                 LOSS
        .--.                      .--. 🏆
       (x_x)                     (o_o)
        |||                       |||
       / | \                     / | \
      /  |  \                   /  |  \
     d   |   b                 d   |   b
    ============              ============
     \"...\"                     \"Too easy\"
   ────────────────────────────────────────
   Training finished poorly. Check lr, data,
   or gradient clipping. Rematch?
"""

# Neutral / idle arena
IDLE = r"""
     YOU (Model)                 LOSS
        .--.                      .--.
       (o_o)                     (o_o)
        |||                       |||
       / | \                     / | \
      /  |  \                   /  |  \
     d   |   b                 d   |   b
    ============              ============
     \"Ready\"                   \"Ready\"
   ────────────────────────────────────────
   Waiting for next step...
"""

# ---------------------------------------------------------------------------
# Main class
# ---------------------------------------------------------------------------
class BoxerArena:
    """Simple stateful TUI visualizer for a training loop."""

    def __init__(self, speed: float = 0.18, use_color: bool = True):
        self.speed = speed
        self.use_color = use_color and sys.stdout.isatty()
        self._prev_loss: Optional[float] = None
        self._step = 0
        self._good_streak = 0
        self._bad_streak = 0

    def _c(self, text: str, color: str) -> str:
        if not self.use_color:
            return text
        return f"{color}{text}{C.RESET}"

    def _render(self, frame: str, extra: str = ""):
        clear()
        print(self._c(ARENA_HEADER, C.CYAN + C.BOLD))
        print(frame)
        if extra:
            print(extra)
        sys.stdout.flush()

    def loading(self, duration: float = 3.0, message: str = "Loading model & kernels..."):
        """Play Rocky jump + fist-pump animation while stuff loads."""
        hide_cursor()
        try:
            end = time.time() + duration
            i = 0
            while time.time() < end:
                clear()
                frame = LOADING_FRAMES[i % len(LOADING_FRAMES)]
                print(self._c(frame, C.YELLOW + C.BOLD))
                print(self._c(f"   {message}", C.CYAN))
                print(self._c(f"   step {i+1}  •  warming up CUDA / data ...", C.DIM))
                sys.stdout.flush()
                time.sleep(self.speed * 1.1)
                i += 1
        finally:
            show_cursor()

    def train_step(self, loss: float, lr: Optional[float] = None, epoch: Optional[int] = None, step: Optional[int] = None):
        """
        Call this every training step (or every N steps).
        Automatically decides good/bad based on loss trend vs previous.
        """
        self._step += 1
        good = True
        if self._prev_loss is not None:
            # simple heuristic: lower loss = good
            good = loss <= self._prev_loss * 1.02  # allow tiny noise
            if good:
                self._good_streak += 1
                self._bad_streak = 0
            else:
                self._bad_streak += 1
                self._good_streak = 0
        self._prev_loss = loss

        if good:
            frames = GOOD_FRAMES
            color = C.GREEN
            status = "DOMINATING"
        else:
            frames = BAD_FRAMES
            color = C.RED
            status = "ON THE ROPES"

        frame = frames[self._step % len(frames)]
        extra = f"   Loss: {loss:.4f}"
        if lr is not None:
            extra += f"   lr: {lr:.2e}"
        if epoch is not None:
            extra += f"   epoch: {epoch}"
        if step is not None:
            extra += f"   step: {step}"
        extra += f"\n   Streak: {self._good_streak} good / {self._bad_streak} bad   [{status}]"

        hide_cursor()
        try:
            self._render(self._c(frame, color), extra)
            time.sleep(self.speed * 0.6)
        finally:
            show_cursor()

    def idle(self):
        self._render(IDLE)

    def finish(self, won: Optional[bool] = None, final_loss: Optional[float] = None, message: str = ""):
        """
        End of run.
        won=True  → knockout victory
        won=False → you got KO'd
        won=None  → auto-decide from good vs bad streak
        """
        if won is None:
            # simple rule: more good streaks overall or final low loss
            won = self._good_streak >= self._bad_streak
            if final_loss is not None and self._prev_loss is not None:
                # if final loss is much worse than start, lose
                pass  # leave simple for now

        hide_cursor()
        try:
            if won:
                print(self._c(VICTORY, C.GREEN + C.BOLD))
            else:
                print(self._c(DEFEAT, C.RED + C.BOLD))
            if final_loss is not None:
                print(f"   Final loss: {final_loss:.4f}")
            if message:
                print(f"   {message}")
            print()
            sys.stdout.flush()
            time.sleep(1.5)
        finally:
            show_cursor()

    def banner(self, title: str = "YOUR TRAINING ORCHESTRATOR"):
        clear()
        art = f"""
{C.BOLD}{C.CYAN}
   ██████╗  ██████╗ ██╗  ██╗███████╗██████╗ 
   ██╔══██╗██╔═══██╗╚██╗██╔╝██╔════╝██╔══██╗
   ██████╔╝██║   ██║ ╚███╔╝ █████╗  ██████╔╝
   ██╔══██╗██║   ██║ ██╔██╗ ██╔══╝  ██╔══██╗
   ██████╔╝╚██████╔╝██╔╝ ██╗███████╗██║  ██║
   ╚═════╝  ╚═════╝ ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝
{C.RESET}
          {C.YELLOW}{C.BOLD}{title}{C.RESET}
          {C.DIM}Model vs Loss  •  Go the distance{C.RESET}
          {C.MAGENTA}🥊  Custom CUDA kernels ready  🥊{C.RESET}
"""
        print(art)
        time.sleep(1.2)


# ---------------------------------------------------------------------------
# Demo / self-test
# ---------------------------------------------------------------------------
def demo(fast: bool = False):
    """Run a short simulated training bout so you can see all states."""
    speed = 0.08 if fast else 0.22
    arena = BoxerArena(speed=speed)
    arena.banner("GRADIENT BOXER  •  Demo")
    arena.loading(duration=1.6 if fast else 2.8,
                  message="Loading model + custom CUDA kernels...")

    # Simulate a training run with some good and bad steps
    losses = [1.2, 1.05, 0.92, 0.88, 0.95, 1.1, 0.85, 0.72, 0.68, 0.55, 0.61, 0.48, 0.41]
    for i, loss in enumerate(losses):
        arena.train_step(loss=loss, lr=2e-4, epoch=1, step=i+1)
        time.sleep(0.05 if fast else 0.15)

    # Decide winner from overall trend (or force it)
    arena.finish(won=True, final_loss=0.41,
                 message="Nice run. Model ready for inference.")

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="Gradient Boxer TUI demo")
    p.add_argument("--fast", action="store_true", help="snappy demo")
    args = p.parse_args()
    try:
        demo(fast=args.fast)
    except KeyboardInterrupt:
        show_cursor()
        print("\nInterrupted.")
    finally:
        show_cursor()

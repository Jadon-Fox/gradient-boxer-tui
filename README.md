# Gradient Boxer TUI

Boxing-themed terminal graphics for your training orchestrator.

**Concept** (inspired by Unsloth's fun trainer character, but Rocky/boxing instead of animal):

- **Loading / warm-up**: Rocky-style boxer jumps up and down, fist pumps ("Adriannnn!", "Eye of the Tiger!", "Gonna fly now!").
- **During training**: Mini two-man boxing arena.
  - Left = **YOU (Model)**
  - Right = **LOSS / Gradients**
  - Falling loss / clean gradients → you dominate (punching animations)
  - Rising loss / exploding gradients → you get rocked (hit, sweat, cover-up)
- **End of run**: Full knockout win or KO loss, decided by overall trend (or you force `won=True/False`).

Pure Python, ANSI colors, no external deps beyond stdlib. Drop-in for any custom trainer / orchestrator that has a training loop.

## Quick start

```bash
python3 boxer_tui.py          # run the built-in demo
```

## Integrate into your orchestrator

```python
from boxer_tui import BoxerArena

arena = BoxerArena(speed=0.15)   # lower = faster animation

# 1. Startup / model load / CUDA kernel compile
arena.banner("My Awesome Orchestrator")
arena.loading(duration=4.0, message="Loading model + custom CUDA kernels...")

# 2. Inside your training loop (call every N steps or every step)
for epoch in range(num_epochs):
    for step, batch in enumerate(dataloader):
        loss = train_one_step(batch)   # your code
        # optional: only update visual every 5–10 steps to keep it snappy
        if step % 5 == 0:
            arena.train_step(
                loss=loss.item(),
                lr=optimizer.param_groups[0]["lr"],
                epoch=epoch,
                step=step,
            )

# 3. End of run
final_loss = ...  # whatever you track
# auto-decide win/lose from streaks, or force it:
arena.finish(won=True, final_loss=final_loss, message="Model exported to ./out")
```

## States & metaphor

| Training signal              | Visual                              | Tagline                  |
|------------------------------|-------------------------------------|--------------------------|
| Loss falling / good grads    | You punch, opponent reels           | DOMINATING               |
| Loss rising / bad grads      | You get hit, sweat, cover up        | ON THE ROPES             |
| Overall good run             | You raise arms, opponent KO'd       | ★★★ KNOCKOUT!            |
| Overall bad run              | You KO'd on the canvas              | ✗✗✗ YOU GOT KO'd         |

The decision for good/bad is a simple previous-loss comparison (with a little noise tolerance). You can replace the heuristic inside `train_step` if you have better signals (e.g. grad norm, nan detection, LR schedule phase, etc.).

## Customization

- **Frames**: Edit the multi-line strings in `LOADING_FRAMES`, `GOOD_FRAMES`, `BAD_FRAMES`, `VICTORY`, `DEFEAT`.
- **Colors**: Change the `C.*` constants or the colors passed to `_c()`.
- **Speed**: `BoxerArena(speed=0.12)` for snappier feel.
- **No color** (CI / logs): `BoxerArena(use_color=False)`.
- **Hook your own metrics**: Pass extra text via the `extra` path or subclass `train_step`.

## File layout

```
artifacts/
├── boxer_tui.py          # the whole library + demo
└── BOXER_TUI_README.md   # this file
```

Copy `boxer_tui.py` next to your orchestrator and `from boxer_tui import BoxerArena`.

## Design notes

- Kept intentionally simple (stick-ish boxers with gloves `d`/`b`, emoji accents) so it fits in any terminal width ≥ 50 cols and doesn’t fight with rich/tqdm progress bars.
- Clear-screen is used so it works as a “live” visualizer. If you prefer non-destructive, replace `clear()` with just printing and let the terminal scroll, or integrate with `rich.Live`.
- No Unsloth animal, no copyrighted likeness – pure original Rocky-flavored metaphor for your training orchestrator.

Go the distance. 🥊

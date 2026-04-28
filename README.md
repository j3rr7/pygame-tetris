## 📖 Code Documentation Summary

### Architecture
The code is organized into three main classes:

| Class | Purpose |
|-------|---------|
| `Tetromino` | Represents individual pieces with shape, rotation, and position data |
| `TetrisGame` | Core game logic: collision detection, line clearing, scoring, state management |
| `Renderer` | All visual rendering: grid, pieces, UI, overlays |

### Key Features Implemented
- ✅ 7 standard tetromino shapes with proper rotations
- ✅ Wall kick system (pieces shift when rotation hits walls)
- ✅ Ghost piece preview (shows landing position)
- ✅ Next piece preview panel
- ✅ Scoring system (Nintendo-style with level multipliers)
- ✅ Progressive difficulty (speed increases every 10 lines)
- ✅ Soft drop & hard drop with bonus points
- ✅ Pause/Resume functionality
- ✅ 3D cell shading effect

---

## 🎮 How to Run

```bash
# Install Deps
uv sync

# Run the game
python tetris.py
```

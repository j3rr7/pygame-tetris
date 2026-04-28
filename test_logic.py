from logic import TetrisLogic
from models import GameState

def test_initial_state():
    logic = TetrisLogic()
    assert logic.score == 0
    assert logic.level == 1
    assert logic.state == GameState.MENU
    print("test_initial_state passed")

def test_collision_detection():
    logic = TetrisLogic()
    logic.state = GameState.PLAYING
    
    # Place a block at the bottom
    logic.grid[19][0] = "I"
    
    # Create a piece at the bottom left
    piece = {"type": "O", "rotation": 0, "row": 18, "col": 0}
    
    # Should collide if we move it down
    assert not logic.is_valid_position(piece, row_offset=1)
    
    # Should not collide if we move it right
    assert logic.is_valid_position(piece, col_offset=1)
    print("test_collision_detection passed")

def test_line_clearing_and_scoring():
    logic = TetrisLogic()
    logic.state = GameState.PLAYING
    
    # Fill a row except for one cell
    for col in range(1, 10):
        logic.grid[19][col] = "I"
    
    # Actually let's just manually fill and call clear_lines
    for col in range(10):
        logic.grid[19][col] = "I"
    
    lines = logic._clear_lines()
    assert lines == 1
    assert logic.grid[19][0] is None
    
    logic._update_score(lines)
    assert logic.score == 100 # Level 1, 1 line clear
    print("test_line_clearing_and_scoring passed")

def test_multiple_line_clearing():
    logic = TetrisLogic()
    logic.state = GameState.PLAYING
    
    # Fill two rows (18 and 19)
    for col in range(10):
        logic.grid[19][col] = "I"
        logic.grid[18][col] = "O"
    
    # Fill some parts of row 17 to ensure it's NOT cleared
    logic.grid[17][5] = "T"
    
    lines = logic._clear_lines()
    assert lines == 2
    # Original grid[17] (with T) should now be at grid[19]
    assert logic.grid[19][5] == "T"
    assert all(cell is None for cell in logic.grid[19] if cell != logic.grid[19][5])
    assert all(all(cell is None for cell in row) for row in logic.grid[:19])
    print("test_multiple_line_clearing passed")

if __name__ == "__main__":
    test_initial_state()
    test_collision_detection()
    test_line_clearing_and_scoring()
    test_multiple_line_clearing()
    print("All tests passed!")

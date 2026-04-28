import random
import json
from typing import List, Tuple, Optional, Dict
from models import GameState, PIECE_DEFINITIONS, SRS_KICK_DATA, SRS_KICK_DATA_I

class TetrisLogic:
    def __init__(self, config_path="config.json"):
        with open(config_path, "r") as f:
            self.config = json.load(f)
        
        self.grid_width = 10
        self.grid_height = 20
        self.reset()

    def reset(self):
        self.grid = [[None for _ in range(self.grid_width)] for _ in range(self.grid_height)]
        self.state = GameState.MENU
        self.score = 0
        self.level = 1
        self.lines_cleared = 0
        self.combo = -1  # -1 because first clear starts combo at 0
        
        self.bag = []
        self.next_piece_type = self._get_from_bag()
        self.current_piece = self._spawn_piece()
        self.hold_piece_type = None
        self.can_hold = True
        
        self.drop_time = 0
        self.lock_timer = 0
        self.is_on_ground = False
        
        # DAS / ARR state
        self.das_timer = 0
        self.arr_timer = 0
        self.move_dir = 0 # -1, 0, 1
        
        # T-Spin detection
        self.last_move_was_rotate = False
        self.is_t_spin = False
        self.is_t_spin_mini = False

    def _get_from_bag(self):
        if not self.bag:
            self.bag = list(PIECE_DEFINITIONS.keys())
            random.shuffle(self.bag)
        return self.bag.pop()

    def _spawn_piece(self, shape_type=None):
        if shape_type is None:
            shape_type = self.next_piece_type
            self.next_piece_type = self._get_from_bag()
        
        piece = {
            "type": shape_type,
            "rotation": 0,
            "row": 0,
            "col": self.grid_width // 2 - 2
        }
        return piece

    def get_piece_cells(self, piece, row_offset=0, col_offset=0, rotation=None):
        if rotation is None:
            rotation = piece["rotation"]
        shape_def = PIECE_DEFINITIONS[piece["type"]]
        cells = shape_def.rotations[rotation % len(shape_def.rotations)]
        return [(piece["row"] + r + row_offset, piece["col"] + c + col_offset) for r, c in cells]

    def is_valid_position(self, piece, row_offset=0, col_offset=0, rotation=None):
        for r, c in self.get_piece_cells(piece, row_offset, col_offset, rotation):
            if c < 0 or c >= self.grid_width or r >= self.grid_height:
                return False
            if r >= 0 and self.grid[r][c] is not None:
                return False
        return True

    def move(self, col_delta):
        if self.is_valid_position(self.current_piece, col_offset=col_delta):
            self.current_piece["col"] += col_delta
            self.last_move_was_rotate = False
            self.lock_timer = 0
            return True
        return False

    def rotate(self, direction=1):
        shape_def = PIECE_DEFINITIONS[self.current_piece["type"]]
        num_rots = len(shape_def.rotations)
        if num_rots <= 1: return False

        old_rot = self.current_piece["rotation"]
        new_rot = (old_rot + direction) % num_rots
        
        # SRS Wall Kicks
        kick_set = SRS_KICK_DATA_I if self.current_piece["type"] == "I" else SRS_KICK_DATA
        kicks = kick_set.get((old_rot, new_rot), [(0, 0)])

        for dc, dr in kicks:
            # Note: SRS Y is up, our row is down. So dr is inverted
            if self.is_valid_position(self.current_piece, row_offset=-dr, col_offset=dc, rotation=new_rot):
                self.current_piece["row"] -= dr
                self.current_piece["col"] += dc
                self.current_piece["rotation"] = new_rot
                self.last_move_was_rotate = True
                self.lock_timer = 0
                self._check_t_spin()
                return True
        return False

    def _check_t_spin(self):
        if self.current_piece["type"] != "T":
            self.is_t_spin = False
            return

        # T-Spin detection: 3 corners occupied
        shape_def = PIECE_DEFINITIONS["T"]
        corners = [(self.current_piece["row"] + r, self.current_piece["col"] + c) for r, c in shape_def.corners]
        occupied = 0
        for r, c in corners:
            if r < 0 or r >= self.grid_height or c < 0 or c >= self.grid_width or self.grid[r][c] is not None:
                occupied += 1
        
        self.is_t_spin = (occupied >= 3)
        # Simplified mini detection
        self.is_t_spin_mini = self.is_t_spin and occupied == 3

    def hard_drop(self):
        dist = 0
        while self.is_valid_position(self.current_piece, row_offset=1):
            self.current_piece["row"] += 1
            dist += 1
        self.score += dist * 2
        return self.lock_piece()

    def lock_piece(self):
        for r, c in self.get_piece_cells(self.current_piece):
            if r < 0:
                self.state = GameState.GAME_OVER
                return 0
            self.grid[r][c] = self.current_piece["type"]

        lines = self._clear_lines()
        self._update_score(lines)
        
        self.current_piece = self._spawn_piece()
        self.can_hold = True
        if not self.is_valid_position(self.current_piece):
            self.state = GameState.GAME_OVER
        
        return lines

    def _clear_lines(self):
        new_grid = [row for row in self.grid if not all(cell is not None for cell in row)]
        lines_cleared = self.grid_height - len(new_grid)
        for _ in range(lines_cleared):
            new_grid.insert(0, [None for _ in range(self.grid_width)])
        self.grid = new_grid
        return lines_cleared

    def _update_score(self, lines):
        if lines == 0:
            self.combo = -1
            return

        self.combo += 1
        base_points = {1: 100, 2: 300, 3: 500, 4: 800}
        
        multiplier = self.level
        if self.is_t_spin:
            t_spin_points = {0: 400, 1: 800, 2: 1200, 3: 1600}
            points = t_spin_points.get(lines, 0)
        else:
            points = base_points.get(lines, 0)
        
        self.score += (points + self.combo * 50) * multiplier
        self.lines_cleared += lines
        self.level = (self.lines_cleared // 10) + 1

    def hold(self):
        if not self.can_hold: return False
        
        current_type = self.current_piece["type"]
        if self.hold_piece_type is None:
            self.hold_piece_type = current_type
            self.current_piece = self._spawn_piece()
        else:
            self.current_piece = self._spawn_piece(self.hold_piece_type)
            self.hold_piece_type = current_type
        
        self.can_hold = False
        return True

    def update(self, dt, keys):
        if self.state != GameState.PLAYING: return 0
        
        self._handle_input(dt, keys)
        
        self.drop_time += dt
        speed = self.config["gameplay"]["gravity_speeds"][min(self.level-1, len(self.config["gameplay"]["gravity_speeds"])-1)]
        
        if keys[getattr(self, "K_DOWN", 0)]: # Soft drop
            speed /= 10
            self.score += 1

        self.is_on_ground = not self.is_valid_position(self.current_piece, row_offset=1)
        
        if self.is_on_ground:
            self.lock_timer += dt
            if self.lock_timer >= self.config["gameplay"]["lock_delay"]:
                return self.lock_piece()
        else:
            self.lock_timer = 0
            if self.drop_time >= speed:
                self.drop_time = 0
                self.current_piece["row"] += 1
                self.last_move_was_rotate = False
        
        return 0

    def _handle_input(self, dt, keys):
        # This will be called with pygame keys
        # We'll need to pass the actual key constants
        pass

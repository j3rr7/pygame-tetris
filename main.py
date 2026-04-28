import pygame
import sys
import json
from models import GameState, PIECE_DEFINITIONS
from logic import TetrisLogic

# =============================================================================
# CONSTANTS & SETUP
# =============================================================================

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (128, 128, 128)
DARK_GRAY = (40, 40, 40)

class Renderer:
    def __init__(self, screen, font, logic):
        self.screen = screen
        self.font = font
        self.small_font = pygame.font.Font(None, 24)
        self.logic = logic
        self.cell_cache = {}
        self._update_layout()
        self._create_cell_cache()

    def _update_layout(self):
        w, h = self.screen.get_size()
        self.cell_size = min(w // 20, h // 25)
        self.grid_w = self.cell_size * 10
        self.grid_h = self.cell_size * 20
        self.off_x = (w - self.grid_w) // 2 - 100
        self.off_y = (h - self.grid_h) // 2

    def _create_cell_cache(self):
        for shape_type, pdef in PIECE_DEFINITIONS.items():
            color = pdef.color
            surf = pygame.Surface((self.cell_size, self.cell_size))
            surf.fill(DARK_GRAY)
            pygame.draw.rect(surf, color, (1, 1, self.cell_size - 2, self.cell_size - 2))
            self.cell_cache[shape_type] = surf

    def render(self):
        self.screen.fill(BLACK)
        state = self.logic.state
        
        if state == GameState.MENU:
            self._draw_text("TETRIS", self.font, WHITE, (0, -50))
            self._draw_text("Press SPACE to Start", self.small_font, GRAY, (0, 50))
        elif state == GameState.PLAYING or state == GameState.PAUSED:
            self._draw_game()
            if state == GameState.PAUSED:
                self._draw_overlay("PAUSED")
        elif state == GameState.GAME_OVER:
            self._draw_game()
            self._draw_overlay("GAME OVER")

        pygame.display.flip()

    def _draw_text(self, text, font, color, offset=(0, 0)):
        surf = font.render(text, True, color)
        rect = surf.get_rect(center=(self.screen.get_width()//2 + offset[0], self.screen.get_height()//2 + offset[1]))
        self.screen.blit(surf, rect)

    def _draw_overlay(self, text):
        overlay = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        self.screen.blit(overlay, (0, 0))
        self._draw_text(text, self.font, WHITE)

    def _draw_game(self):
        # Grid Background
        pygame.draw.rect(self.screen, DARK_GRAY, (self.off_x, self.off_y, self.grid_w, self.grid_h))
        
        # Grid Lines
        for r in range(21):
            pygame.draw.line(self.screen, GRAY, (self.off_x, self.off_y + r * self.cell_size), (self.off_x + self.grid_w, self.off_y + r * self.cell_size))
        for c in range(11):
            pygame.draw.line(self.screen, GRAY, (self.off_x + c * self.cell_size, self.off_y), (self.off_x + c * self.cell_size, self.off_y + self.grid_h))

        # Placed Pieces
        for r in range(20):
            for c in range(10):
                if self.logic.grid[r][c]:
                    self._draw_cell(r, c, self.logic.grid[r][c])

        # Current Piece
        curr = self.logic.current_piece
        for r, c in self.logic.get_piece_cells(curr):
            if r >= 0: self._draw_cell(r, c, curr["type"])

        # Ghost Piece
        ghost_row = curr["row"]
        while self.logic.is_valid_position(curr, row_offset=1):
            curr["row"] += 1
        for r, c in self.logic.get_piece_cells(curr):
            if r >= 0:
                rect = (self.off_x + c * self.cell_size + 1, self.off_y + r * self.cell_size + 1, self.cell_size - 2, self.cell_size - 2)
                pygame.draw.rect(self.screen, GRAY, rect, 2)
        curr["row"] = ghost_row

        # Sidebar (Next, Hold, Score)
        side_x = self.off_x + self.grid_w + 50
        self._draw_sidebar_piece("NEXT", self.logic.next_piece_type, side_x, self.off_y)
        if self.logic.hold_piece_type:
            self._draw_sidebar_piece("HOLD", self.logic.hold_piece_type, side_x, self.off_y + 150)
        
        self._draw_info("SCORE", self.logic.score, side_x, self.off_y + 300)
        self._draw_info("LEVEL", self.logic.level, side_x, self.off_y + 380)
        self._draw_info("LINES", self.logic.lines_cleared, side_x, self.off_y + 460)

    def _draw_cell(self, r, c, type_):
        self.screen.blit(self.cell_cache[type_], (self.off_x + c * self.cell_size, self.off_y + r * self.cell_size))

    def _draw_sidebar_piece(self, label, type_, x, y):
        self.screen.blit(self.small_font.render(label, True, GRAY), (x, y))
        pdef = PIECE_DEFINITIONS[type_]
        cells = pdef.rotations[0]
        for r, c in cells:
            rect = (x + c * 20, y + 30 + r * 20, 18, 18)
            pygame.draw.rect(self.screen, pdef.color, rect)

    def _draw_info(self, label, val, x, y):
        self.screen.blit(self.small_font.render(label, True, GRAY), (x, y))
        self.screen.blit(self.font.render(str(val), True, WHITE), (x, y + 25))

def main():
    pygame.init()
    with open("config.json", "r") as f:
        config = json.load(f)
    
    screen = pygame.display.set_mode((config["screen"]["width"], config["screen"]["height"]), pygame.RESIZABLE)
    pygame.display.set_caption("Tetris Pro")
    font = pygame.font.Font(None, 36)
    
    logic = TetrisLogic()
    renderer = Renderer(screen, font, logic)
    clock = pygame.time.Clock()
    
    # Input Buffering
    input_buffer = []

    running = True
    while running:
        dt = clock.tick(config["screen"]["fps"])
        keys = pygame.key.get_pressed()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.VIDEORESIZE:
                screen = pygame.display.set_mode((event.w, event.h), pygame.RESIZABLE)
                renderer._update_layout()
                renderer._create_cell_cache()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if logic.state == GameState.PLAYING: logic.state = GameState.PAUSED
                    elif logic.state == GameState.PAUSED: logic.state = GameState.PLAYING
                elif event.key == pygame.K_SPACE:
                    if logic.state == GameState.MENU: logic.state = GameState.PLAYING
                    elif logic.state == GameState.GAME_OVER: logic.reset(); logic.state = GameState.PLAYING
                    elif logic.state == GameState.PLAYING: logic.hard_drop()
                elif event.key == pygame.K_UP:
                    if logic.state == GameState.PLAYING: logic.rotate(1)
                elif event.key == pygame.K_z:
                    if logic.state == GameState.PLAYING: logic.rotate(-1)
                elif event.key == pygame.K_c:
                    if logic.state == GameState.PLAYING: logic.hold()
                elif event.key == pygame.K_r:
                    logic.reset(); logic.state = GameState.PLAYING

        # DAS / ARR Logic
        if logic.state == GameState.PLAYING:
            move_dir = 0
            if keys[pygame.K_LEFT]: move_dir = -1
            elif keys[pygame.K_RIGHT]: move_dir = 1
            
            if move_dir != 0:
                if logic.move_dir != move_dir:
                    logic.move_dir = move_dir
                    logic.das_timer = 0
                    logic.arr_timer = 0
                    logic.move(move_dir)
                else:
                    logic.das_timer += dt
                    if logic.das_timer >= config["gameplay"]["das_delay"]:
                        logic.arr_timer += dt
                        if logic.arr_timer >= config["gameplay"]["arr_interval"]:
                            logic.arr_timer = 0
                            logic.move(move_dir)
            else:
                logic.move_dir = 0

        # Pass keys to logic update for soft drop
        logic.K_DOWN = pygame.K_DOWN
        logic.update(dt, keys)
        
        renderer.render()

    pygame.quit()

if __name__ == "__main__":
    main()

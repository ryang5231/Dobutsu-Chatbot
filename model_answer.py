"""
Full playable engine for "Let's Catch the Lion!" (Dōbutsu Shōgī).

Features:
- 3x4 board representation
- Pieces: Lion(L), Giraffe(G), Elephant(E), Chick(C), Hen(H)
- Move generation for all pieces
- Capturing and keeping captured pieces in hand (drops)
- Promotion: Chick -> Hen upon moving into opponent home row
- Win detection: capture opponent lion OR move your lion into opponent home (not in check)
- Legal-move checking (you cannot leave your own lion in check)
- Simple ASCII board printing and interactive CLI play function

Usage example:
    from dobutsu_shogi_engine import DobutsuGame
    g = DobutsuGame()
    g.play_cli()

Notes:
- This implementation follows common published rules for Dobutsu Shogi: drops are allowed; a chick dropped on the final rank does NOT promote and cannot move until captured. Standard shogi pawn-drop restrictions (nifu/uchifuzume) do not apply for this small variant.

"""
from copy import deepcopy
from collections import defaultdict, Counter

EMPTY = '.'

# Piece convention: uppercase = White (player 1), lowercase = Black (player 2)
# Board coordinates: rows 0..3 (0 is Black's home/top), cols 0..2 (left->right)

MOVESETS = {
    'L': [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,-1), (1,0), (1,1)],
    'G': [(-1,0), (1,0), (0,-1), (0,1)],
    'E': [(-1,-1), (-1,1), (1,-1), (1,1)],
    'C': [(-1,0)],  # forward depends on color
    'H': [(-1,-1), (-1,0), (-1,1), (0,-1), (0,1), (1,0)],  # Hen = Gold-like
}

START_BOARD = [
    ['g','l','e'],
    ['.','c','.'],
    ['.','C','.'],
    ['E','L','G']
]

class DobutsuGame:
    def __init__(self):
        self.board = [row[:] for row in START_BOARD]
        # Hands: counts of captured pieces for each player. Keyed by uppercase piece letter (use uppercase for keys)
        self.hands = {'W': Counter(), 'B': Counter()}  # W = White (uppercase pieces), B = Black (lowercase pieces)
        self.to_move = 'W'  # White starts from bottom in our representation (uppercase on rows 3->0)
        self.history = []  # list of FEN-like states for repetition detection (optional)
        self._save_history()

    # Helpers
    def in_bounds(self, r, c):
        return 0 <= r < 4 and 0 <= c < 3

    def piece_owner(self, p):
        if p == EMPTY:
            return None
        return 'W' if p.isupper() else 'B'

    def opponent(self, side):
        return 'B' if side == 'W' else 'W'

    def clone(self):
        g = DobutsuGame.__new__(DobutsuGame)
        g.board = [row[:] for row in self.board]
        g.hands = {'W': Counter(self.hands['W']), 'B': Counter(self.hands['B'])}
        g.to_move = self.to_move
        g.history = list(self.history)
        return g

    def print_board(self):
        print('  0 1 2')
        for r,row in enumerate(self.board):
            print(f"{r} "+' '.join(row))
        print(f"To move: {self.to_move} | Hands: W:{dict(self.hands['W'])} B:{dict(self.hands['B'])}\n")

    # Utilities
    def find_lion(self, side):
        target = 'L' if side == 'W' else 'l'
        for r in range(4):
            for c in range(3):
                if self.board[r][c] == target:
                    return (r,c)
        return None

    def _save_history(self):
        # store simple serialization for threefold detection
        rows = [''.join(r) for r in self.board]
        h = '|'.join(rows) + f"|W{dict(self.hands['W'])}|B{dict(self.hands['B'])}|{self.to_move}"
        self.history.append(h)

    # Move generation
    def legal_moves(self):
        """Return list of move objects. Two types:
           - ('move', (r,c), (nr,nc)) normal move
           - ('drop', piece_key, (r,c)) drop from hand (piece_key is uppercase letter)
        """
        moves = []
        side = self.to_move
        for r in range(4):
            for c in range(3):
                p = self.board[r][c]
                if p == EMPTY or self.piece_owner(p) != side:
                    continue
                ptype = p.upper()
                for dr,dc in MOVESETS[ptype]:
                    # adjust forward dir: our MOVESETS assume 'W' moves up (dr negative); if Black, flip
                    adr = dr if p.isupper() else -dr
                    adc = dc
                    nr, nc = r + adr, c + adc
                    if not self.in_bounds(nr,nc):
                        continue
                    target = self.board[nr][nc]
                    if target != EMPTY and self.piece_owner(target) == side:
                        continue
                    # Tentatively make move and ensure king not left in check
                    m = ('move', (r,c), (nr,nc))
                    if self._is_legal_after(m, side):
                        moves.append(m)
        # Drops
        hand = self.hands[side]
        for piece_key,count in list(hand.items()):
            if count <= 0:
                continue
            for r in range(4):
                for c in range(3):
                    if self.board[r][c] != EMPTY:
                        continue
                    drop_move = ('drop', piece_key, (r,c))
                    if self._is_legal_after(drop_move, side):
                        moves.append(drop_move)
        return moves

    def _is_legal_after(self, move, side):
        # simulate
        g2 = self.clone()
        try:
            g2._apply_move_no_turnchange(move)
        except ValueError:
            return False
        # If side's lion is captured in resulting position, move is illegal
        lion = g2.find_lion(side)
        if lion is None:
            return False
        # Also cannot leave own lion in check
        if g2.is_in_check(side):
            return False
        return True

    def _apply_move_no_turnchange(self, move):
        kind = move[0]
        if kind == 'move':
            (_, (r,c), (nr,nc)) = move
            p = self.board[r][c]
            if p == EMPTY:
                raise ValueError('no piece at source')
            target = self.board[nr][nc]
            # capture
            if target != EMPTY:
                self._capture_piece(target, self.to_move)
            self.board[r][c] = EMPTY
            # promotion check: chick moves into opponent home -> promote
            # For W (uppercase), opponent home is row 0; for B, opponent home is row 3
            promoted = False
            if p.upper() == 'C':
                if p.isupper() and nr == 0:
                    p = 'H'  # promote to Hen
                    promoted = True
                if p.islower() and nr == 3:
                    p = 'h'
                    promoted = True
            self.board[nr][nc] = p
        elif kind == 'drop':
            (_, piece_key, (r,c)) = move
            side = self.to_move
            if self.board[r][c] != EMPTY:
                raise ValueError('drop destination occupied')
            # when dropping, place unpromoted piece facing opponent: if side W -> uppercase
            placed = piece_key if side == 'W' else piece_key.lower()
            # special: if piece_key == 'H' it should be dropped as Chick (unpromoted) per rules
            if piece_key.upper() == 'H':
                placed = 'C' if side == 'W' else 'c'
            # reduce hand
            if self.hands[side][piece_key] <= 0:
                raise ValueError('no such piece in hand')
            self.hands[side][piece_key] -= 1
            self.board[r][c] = placed
        else:
            raise ValueError('unknown move kind')

    def _capture_piece(self, piece, capturer_side):
        # captured piece is converted to unpromoted and added to capturer's hand in uppercase form
        base = piece.upper()
        if base == 'H':
            base = 'C'  # hens revert to chick when captured
        # add to capturer's hand as uppercase key
        self.hands[capturer_side][base] += 1

    def push_move(self, move):
        # Apply a move (assumes move is legal). Changes side to move.
        if not self._is_legal_after(move, self.to_move):
            raise ValueError('illegal move attempted')
        self._apply_move_no_turnchange(move)
        # switch turn
        self.to_move = self.opponent(self.to_move)
        self._save_history()

    # Check detection for lion
    def is_in_check(self, side):
        lion_pos = self.find_lion(side)
        if not lion_pos:
            return False
        lr, lc = lion_pos
        opp = self.opponent(side)
        # iterate opponent pieces and see if any can capture lion in one move
        for r in range(4):
            for c in range(3):
                p = self.board[r][c]
                if p == EMPTY or self.piece_owner(p) != opp:
                    continue
                ptype = p.upper()
                for dr,dc in MOVESETS[ptype]:
                    adr = dr if p.isupper() else -dr
                    adc = dc
                    nr, nc = r + adr, c + adc
                    if nr == lr and nc == lc:
                        # target square reachable and capture possible
                        return True
        return False

    # Win/draw detection
    def game_result(self):
        # Returns: None if ongoing, 'W' or 'B' if that player won, 'D' for draw
        # 1) Captured lion
        lw = self.find_lion('W')
        lb = self.find_lion('B')
        if lw is None:
            return 'B'
        if lb is None:
            return 'W'
        # 2) Lion reaches opponent home row (but must not be in check after the move)
        # For W, home row for opponent is row 0; if W lion at row 0 and not in check -> W wins
        if lw and lw[0] == 0 and not self.is_in_check('W'):
            return 'W'
        if lb and lb[0] == 3 and not self.is_in_check('B'):
            return 'B'
        # 3) threefold repetition -> draw
        if self.history.count(self.history[-1]) >= 3:
            return 'D'
        return None

    # Utilities for parsing/printing moves in simple algebraic form: e.g., 'm 3 1 2 1' move from (3,1) to (2,1); 'd C 1 1' drop chick at 1,1
    def parse_move_str(self, s):
        parts = s.strip().split()
        if not parts:
            return None
        if parts[0].lower() in ('m','move'):
            if len(parts) != 5:
                raise ValueError('move format: m r c nr nc')
            r,c,nr,nc = map(int, parts[1:5])
            return ('move', (r,c), (nr,nc))
        if parts[0].lower() in ('d','drop'):
            if len(parts) != 4:
                raise ValueError('drop format: d P r c')
            piece_key = parts[1].upper()
            r,c = map(int, parts[2:4])
            return ('drop', piece_key, (r,c))
        raise ValueError('unknown move prefix')

    # Simple random AI (for quick play) and a minimax-ish search (small depth)
    def random_ai(self):
        import random
        moves = self.legal_moves()
        if not moves:
            return None
        return random.choice(moves)

    def minimax_ai(self, depth=3):
        # Simple minimax with material+pos evaluation. Because state space is small, this is OK for small depth.
        def evaluate(state: DobutsuGame, side):
            # Material values: L=1000, G=5, E=5, C=1, H=3
            val_map = {'L':1000,'G':5,'E':5,'C':1,'H':3}
            total = 0
            for r in range(4):
                for c in range(3):
                    p = state.board[r][c]
                    if p == EMPTY:
                        continue
                    sign = 1 if state.piece_owner(p) == side else -1
                    total += sign * val_map.get(p.upper(),0)
            # hand pieces as smaller value
            for pk,count in state.hands[side].items():
                total += count * val_map.get(pk,0) * 0.9
            for pk,count in state.hands[state.opponent(side)].items():
                total -= count * val_map.get(pk,0) * 0.9
            return total

        def negamax(state: DobutsuGame, depth, alpha, beta, color):
            res = state.game_result()
            if res == self.to_move:
                return 9999, None
            if res == self.opponent(self.to_move):
                return -9999, None
            if res == 'D':
                return 0, None
            if depth == 0:
                return color * evaluate(state, self.to_move), None
            best_score = -10_000
            best_move = None
            for m in state.legal_moves():
                st = state.clone()
                st.push_move(m)
                score, _ = negamax(st, depth-1, -beta, -alpha, -color)
                score = -score
                if score > best_score:
                    best_score = score
                    best_move = m
                alpha = max(alpha, score)
                if alpha >= beta:
                    break
            return best_score, best_move

        score, mv = negamax(self.clone(), depth, -10000, 10000, 1)
        return mv

    # Interactive CLI
    def play_cli(self):
        print('Dobutsu Shogi - CLI')
        print('Moves: "m r c nr nc" to move, "d P r c" to drop (P in C/G/E/H where H represents Chick in hand).')
        print('Rows 0..3 top->bottom, Cols 0..2 left->right')
        while True:
            self.print_board()
            res = self.game_result()
            if res is not None:
                if res == 'D':
                    print('Game drawn')
                else:
                    print(f'Winner: {res}')
                break
            if self.to_move == 'W':
                s = input('Your move (as W): ')
                try:
                    mv = self.parse_move_str(s)
                    if mv is None:
                        continue
                    self.push_move(mv)
                except Exception as e:
                    print('Invalid move:', e)
                    continue
            else:
                print('AI thinking...')
                mv = self.minimax_ai(depth=3)
                if mv is None:
                    print('No moves for AI; game ends')
                    break
                print('AI plays:', mv)
                self.push_move(mv)

if __name__ == '__main__':
    g = DobutsuGame()
    g.play_cli()

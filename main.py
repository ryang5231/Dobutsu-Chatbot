import numpy as np

# Piece encoding
# Uppercase = Player 1, lowercase = Player 2
# L = Lion, E = Elephant, G = Giraffe, C = Chick, H = Hen (promoted chick)
EMPTY = "."
ROW_1 = 0
ROW_4 = 3

PLAYER_1_TURN = "P1"
PLAYER_2_TURN = "P2"

PLAYER_1_CAPTURED = []
PLAYER_2_CAPTURED = []

CAPTURED_LISTS = {PLAYER_1_TURN: PLAYER_1_CAPTURED, PLAYER_2_TURN: PLAYER_2_CAPTURED}

START_BOARD = [
    ["g", "l", "e"],  # Player 2’s back row
    [EMPTY, "c", EMPTY],  # Player 2’s chick row
    [EMPTY, "C", EMPTY],  # Player 1’s chick row
    ["E", "L", "G"]   # Player 1’s back row
]

NORTH = (-1,0)
NORTH_EAST = (-1,1)
EAST = (0,1)
SOUTH_EAST = (1,1)
SOUTH = (1,0)
SOUTH_WEST = (1,-1)
WEST = (0,-1)
NORTH_WEST = (-1,-1)

MOVESETS = {
    "L": [NORTH_WEST, NORTH, NORTH_EAST, WEST, EAST, SOUTH_WEST, SOUTH, SOUTH_EAST],
    "E": [NORTH_WEST, NORTH_EAST, SOUTH_WEST, SOUTH_EAST],
    "G": [NORTH, SOUTH, WEST, EAST],
    "C": [NORTH],  # forward depends on player, so will need to flip for opponent
    "H": [NORTH_WEST, NORTH, NORTH_EAST, WEST, EAST, SOUTH],  # Gold General
}

def check_game_over(board):
    is_game_over = False
    winning_player = -1
    if "L" in board[ROW_1]:
        winning_player = 1
        is_game_over = True
    if "l" in board[ROW_4]:
        winning_player = 2
        is_game_over = True
    return is_game_over, winning_player


def get_moves(board, row, col, player):
    piece = board[row][col]
    if piece == EMPTY:
        return []
    
    moves = []
    ptype = piece.upper()
    directions = MOVESETS.get(ptype, [])

    # Adjust forward direction depending on player
    for dr, dc in directions:
        dr = dr if piece.isupper() else -dr
        nr, nc = row + dr, col + dc
        if 0 <= nr < board.shape[0] and 0 <= nc < board.shape[1]:
            target = board[nr][nc]
            if target == EMPTY or target.islower() != piece.islower():
                moves.append(((row,col), (nr,nc)))
    
    return moves

def check_valid_input(board, move, turn):
    (row,col), (new_row,new_col) = move

''' Update board based on piece movement/deployment.

'''
def make_move(board, move, turn):
    (row,col), (new_row,new_col) = move

    isValidMove, error = check_valid_input(board, move, turn)

    if not isValidMove:
        print("Illegal input: " + error)
    new_board = board.copy()

    # Deploying a new piece
    if row.isalpha() and col == None:
        piece_to_deploy = row
        captured_pieces = CAPTURED_LISTS[turn]
        if board[new_row][new_col] == EMPTY and piece_to_deploy in captured_pieces:
            deploy_piece(new_board, piece_to_deploy, (new_row,new_col), turn)
        elif board[new_row][new_col] != EMPTY:
            print("Invalid deployment: Square already occupied by a piece, choose an empty square.")
        else:
            print("Invalid deployment: You can't deploy a piece you haven't captured!")

    # Capture a piece
    elif board[new_row][new_col] != EMPTY:
        new_board = capture_piece(board, (row,col), (new_row,new_col), turn)
    
    # Move a piece
    else:
        piece = board[row][col]
        new_board = board.copy()
        new_board[row][col] = EMPTY
        new_board[new_row][new_col] = piece
    return new_board

''' Deploy a captured piece onto any empty square.
'''
def deploy_piece(board, piece_to_deploy, position, turn):
    new_board = board.copy()
    if turn == PLAYER_1_TURN or turn == PLAYER_2_TURN:
        if (turn == PLAYER_1_TURN and piece_to_deploy.islower()) or (turn == PLAYER_2_TURN and piece_to_deploy.isupper()):
            print(f"Invalid deployment: {turn} cannot deploy {piece_to_deploy} due to typecasing")
            return board
        else:
            (new_row, new_col) = position
            new_board[new_row][new_col] = piece_to_deploy
            CAPTURED_LISTS[turn].remove(piece_to_deploy)
    else:
        print(f"Illegal state: illegal turn - {turn}")
        return board
    return new_board


''' Add a captured piece into your possession.
'''
def capture_piece(board, original_pos, new_pos, turn):
    (row,col) = original_pos
    (new_row,new_col) = new_pos
    captor_piece = board[row][col]
    caught_piece = board[new_row][new_col]
    new_board = board.copy()
    if (turn == "P1" and caught_piece.isupper()) or (turn == "P2" and caught_piece.islower()):
        print("Invalid capture: You can't capture your own pieces!")
        return board
    else:
        if turn == PLAYER_1_TURN:
            brainwashed_piece = caught_piece.upper()
        elif turn == PLAYER_2_TURN:
            brainwashed_piece = caught_piece.lower()
        else:
            print(f"Illegal state: illegal turn - {turn}")
            return board
        CAPTURED_LISTS[turn].append(brainwashed_piece)
        new_board[row][col] = EMPTY
        new_board[new_row][new_col] = captor_piece
    return new_board


board = np.array(START_BOARD)
print(board)

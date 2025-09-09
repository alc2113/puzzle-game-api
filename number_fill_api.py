#!/usr/bin/env python3
"""
Number Fill Game Logic API
Flask API providing game logic for Number Fill puzzle app
Handles puzzle serving, validation, hints, and progress tracking
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime, timedelta
import json
import os
from typing import List, Dict, Optional, Tuple
import copy

# Import your existing puzzle generator
from puzzle_generator_system import NumberFillGenerator, PuzzleBatch

app = Flask(__name__)
CORS(app)  # Enable CORS for FlutterFlow

class GameLogic:
    def __init__(self):
        self.generator = NumberFillGenerator()
        self.batch = PuzzleBatch()
        self.puzzles_cache = {}
        self.load_puzzles()
    
    def load_puzzles(self):
        """Load puzzles from JSON file or generate if not exists"""
        try:
            with open('app_launch_content.json', 'r') as f:
                self.puzzles_cache = json.load(f)
            print(f"Loaded {len(self.puzzles_cache.get('daily_specials', []))} daily puzzles")
        except FileNotFoundError:
            print("Generating fresh puzzle content...")
            self.puzzles_cache = self.batch.generate_app_launch_content()
            with open('app_launch_content.json', 'w') as f:
                json.dump(self.puzzles_cache, f, indent=2)
    
    def get_daily_puzzle(self, date: str = None) -> Dict:
        """Get puzzle for specific date or today"""
        if not date:
            date = datetime.now().strftime('%Y-%m-%d')
        
        # Find puzzle for the requested date
        for puzzle in self.puzzles_cache.get('daily_specials', []):
            if puzzle['date'] == date:
                return puzzle
        
        # If not found, generate one
        target_date = datetime.strptime(date, '%Y-%m-%d')
        base_date = datetime(2024, 1, 1)
        day_number = (target_date - base_date).days + 1
        
        return self.batch.generate_daily_special(target_date, day_number)
    
    def get_puzzle_by_id(self, puzzle_id: str) -> Optional[Dict]:
        """Get specific puzzle by ID"""
        # Check daily specials
        for puzzle in self.puzzles_cache.get('daily_specials', []):
            if puzzle['id'] == puzzle_id:
                return puzzle
        
        # Check regular puzzles
        for difficulty in ['easy', 'medium', 'hard']:
            for puzzle in self.puzzles_cache.get('regular_puzzles', {}).get(difficulty, []):
                if puzzle['id'] == puzzle_id:
                    return puzzle
        
        return None
    
    def validate_move(self, puzzle: List[List[int]], row: int, col: int, number: int) -> Dict:
        """Validate if a move is legal"""
        # Check if position is already filled (pre-filled or user-filled)
        if puzzle[row][col] != 0:
            return {
                'valid': False,
                'reason': 'Position already filled',
                'conflicts': []
            }
        
        conflicts = []
        
        # Check row conflicts
        for c in range(4):
            if c != col and puzzle[row][c] == number:
                conflicts.append({'type': 'row', 'position': [row, c]})
        
        # Check column conflicts
        for r in range(4):
            if r != row and puzzle[r][col] == number:
                conflicts.append({'type': 'column', 'position': [r, col]})
        
        return {
            'valid': len(conflicts) == 0,
            'reason': 'Number conflicts with existing placements' if conflicts else 'Valid move',
            'conflicts': conflicts
        }
    
    def check_solution(self, user_grid: List[List[int]], solution: List[List[int]]) -> Dict:
        """Check if user's solution is correct"""
        # Check if grid is complete
        incomplete_cells = []
        for i in range(4):
            for j in range(4):
                if user_grid[i][j] == 0:
                    incomplete_cells.append([i, j])
        
        if incomplete_cells:
            return {
                'complete': False,
                'correct': False,
                'incomplete_cells': incomplete_cells,
                'progress': self.calculate_progress(user_grid)
            }
        
        # Check if solution matches
        correct = user_grid == solution
        
        # Additional validation - check Latin square rules
        valid_latin_square = self.generator.is_valid_solution(user_grid)
        
        return {
            'complete': True,
            'correct': correct and valid_latin_square,
            'progress': 100,
            'solve_time': None  # To be filled by frontend
        }
    
    def calculate_progress(self, user_grid: List[List[int]]) -> int:
        """Calculate completion percentage"""
        filled_cells = sum(1 for row in user_grid for cell in row if cell != 0)
        return int((filled_cells / 16) * 100)
    
    def get_hint(self, puzzle: List[List[int]], user_grid: List[List[int]], solution: List[List[int]]) -> Dict:
        """Generate contextual hint based on current state"""
        # Merge puzzle and user input
        current_state = []
        for i in range(4):
            row = []
            for j in range(4):
                if puzzle[i][j] != 0:
                    row.append(puzzle[i][j])  # Pre-filled
                else:
                    row.append(user_grid[i][j])  # User input
            current_state.append(row)
        
        # Find cells with only one possibility
        for i in range(4):
            for j in range(4):
                if current_state[i][j] == 0:
                    possibilities = self.get_cell_possibilities(current_state, i, j)
                    if len(possibilities) == 1:
                        return {
                            'type': 'naked_single',
                            'hint': f"Cell ({i+1},{j+1}) can only be {possibilities[0]}. Check what numbers are already used in row {i+1} and column {j+1}.",
                            'position': [i, j],
                            'answer': possibilities[0]
                        }
        
        # Find rows/columns with limited options
        for i in range(4):
            row_values = [x for x in current_state[i] if x != 0]
            missing = [n for n in [1,2,3,4] if n not in row_values]
            if len(missing) == 2:
                return {
                    'type': 'row_analysis',
                    'hint': f"Row {i+1} is missing {missing[0]} and {missing[1]}. Look at the column constraints to see where each can go.",
                    'row': i,
                    'missing_numbers': missing
                }
        
        for j in range(4):
            col_values = [current_state[i][j] for i in range(4) if current_state[i][j] != 0]
            missing = [n for n in [1,2,3,4] if n not in col_values]
            if len(missing) == 2:
                return {
                    'type': 'column_analysis',
                    'hint': f"Column {j+1} needs {missing[0]} and {missing[1]}. Check which rows allow each number.",
                    'column': j,
                    'missing_numbers': missing
                }
        
        # Generic hint
        return {
            'type': 'general',
            'hint': "Look for cells where only one number can fit based on row and column constraints.",
            'position': None
        }
    
    def get_cell_possibilities(self, grid: List[List[int]], row: int, col: int) -> List[int]:
        """Get all possible numbers for a cell"""
        if grid[row][col] != 0:
            return []
        
        used_in_row = set(grid[row])
        used_in_col = set(grid[i][col] for i in range(4))
        used_numbers = used_in_row.union(used_in_col)
        used_numbers.discard(0)  # Remove empty cells
        
        return [n for n in [1,2,3,4] if n not in used_numbers]

# Initialize game logic
game_logic = GameLogic()

# API Routes

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'timestamp': datetime.now().isoformat()})

@app.route('/puzzle/daily', methods=['GET'])
def get_daily_puzzle():
    """Get today's daily puzzle"""
    date = request.args.get('date')  # Optional date parameter
    try:
        puzzle = game_logic.get_daily_puzzle(date)
        return jsonify({
            'success': True,
            'puzzle': puzzle
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/puzzle/<puzzle_id>', methods=['GET'])
def get_puzzle(puzzle_id):
    """Get specific puzzle by ID"""
    puzzle = game_logic.get_puzzle_by_id(puzzle_id)
    if puzzle:
        return jsonify({
            'success': True,
            'puzzle': puzzle
        })
    else:
        return jsonify({
            'success': False,
            'error': 'Puzzle not found'
        }), 404

@app.route('/puzzles/list', methods=['GET'])
def list_puzzles():
    """Get list of available puzzles"""
    difficulty = request.args.get('difficulty', 'all')
    count = int(request.args.get('count', 10))
    
    puzzles = []
    
    if difficulty == 'all' or difficulty == 'daily':
        daily_puzzles = game_logic.puzzles_cache.get('daily_specials', [])[:count]
        puzzles.extend([{
            'id': p['id'],
            'date': p['date'],
            'difficulty': p['difficulty'],
            'type': 'daily'
        } for p in daily_puzzles])
    
    if difficulty in ['easy', 'medium', 'hard']:
        regular_puzzles = game_logic.puzzles_cache.get('regular_puzzles', {}).get(difficulty, [])[:count]
        puzzles.extend([{
            'id': p['id'],
            'difficulty': p['difficulty'],
            'type': 'regular'
        } for p in regular_puzzles])
    
    return jsonify({
        'success': True,
        'puzzles': puzzles[:count]
    })

@app.route('/validate/move', methods=['POST'])
def validate_move():
    """Validate a single move"""
    data = request.json
    try:
        puzzle = data['puzzle']
        row = data['row']
        col = data['col']
        number = data['number']
        
        result = game_logic.validate_move(puzzle, row, col, number)
        return jsonify({
            'success': True,
            'validation': result
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/validate/solution', methods=['POST'])
def validate_solution():
    """Check if solution is correct"""
    data = request.json
    try:
        user_grid = data['user_grid']
        solution = data['solution']
        
        result = game_logic.check_solution(user_grid, solution)
        return jsonify({
            'success': True,
            'validation': result
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/hint', methods=['POST'])
def get_hint():
    """Get hint for current puzzle state"""
    data = request.json
    try:
        puzzle = data['puzzle']
        user_grid = data['user_grid']
        solution = data['solution']
        
        hint = game_logic.get_hint(puzzle, user_grid, solution)
        return jsonify({
            'success': True,
            'hint': hint
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/stats', methods=['GET'])
def get_stats():
    """Get puzzle statistics"""
    daily_count = len(game_logic.puzzles_cache.get('daily_specials', []))
    regular_puzzles = game_logic.puzzles_cache.get('regular_puzzles', {})
    
    return jsonify({
        'success': True,
        'stats': {
            'daily_puzzles': daily_count,
            'easy_puzzles': len(regular_puzzles.get('easy', [])),
            'medium_puzzles': len(regular_puzzles.get('medium', [])),
            'hard_puzzles': len(regular_puzzles.get('hard', [])),
            'total_puzzles': daily_count + sum(len(puzzles) for puzzles in regular_puzzles.values())
        }
    })

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('DEBUG', 'False').lower() == 'true'
    
    print("Starting Number Fill Game API...")
    print(f"Available endpoints:")
    print(f"  GET  /health - Health check")
    print(f"  GET  /puzzle/daily - Get daily puzzle")
    print(f"  GET  /puzzle/<id> - Get specific puzzle")
    print(f"  GET  /puzzles/list - List available puzzles")
    print(f"  POST /validate/move - Validate single move")
    print(f"  POST /validate/solution - Check complete solution")
    print(f"  POST /hint - Get contextual hint")
    print(f"  GET  /stats - Get puzzle statistics")
    
    app.run(host='0.0.0.0', port=port, debug=debug)
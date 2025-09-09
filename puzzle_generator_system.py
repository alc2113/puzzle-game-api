#!/usr/bin/env python3
"""
Daily Numbers Puzzle Generator
Advanced automation system for generating unlimited Number Fill puzzles
Supports difficulty calibration, hint generation, and app-ready JSON export
"""

import random
import json
import itertools
from datetime import datetime, timedelta
from typing import List, Tuple, Dict, Optional
import copy

class NumberFillGenerator:
    def __init__(self):
        self.grid_size = 4
        self.numbers = list(range(1, self.grid_size + 1))
        
    def generate_solution(self) -> List[List[int]]:
        """Generate a random valid 4x4 Latin Square solution"""
        # Start with a base Latin square pattern
        base = []
        for i in range(self.grid_size):
            row = []
            for j in range(self.grid_size):
                # Create Latin square using modular arithmetic
                value = ((i + j) % self.grid_size) + 1
                row.append(value)
            base.append(row)
        
        # Randomize by shuffling rows and columns
        # Shuffle rows
        random.shuffle(base)
        
        # Shuffle columns by transposing, shuffling, and transposing back
        base = list(map(list, zip(*base)))  # Transpose
        random.shuffle(base)
        base = list(map(list, zip(*base)))  # Transpose back
        
        # Additional randomization: swap numbers
        numbers = list(range(1, 5))
        random.shuffle(numbers)
        number_map = {i+1: numbers[i] for i in range(4)}
        
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                base[i][j] = number_map[base[i][j]]
        
        return base
    
    def is_valid_solution(self, grid: List[List[int]]) -> bool:
        """Verify that a grid is a valid Latin square"""
        # Check rows
        for row in grid:
            if sorted(row) != sorted(self.numbers):
                return False
        
        # Check columns
        for j in range(self.grid_size):
            column = [grid[i][j] for i in range(self.grid_size)]
            if sorted(column) != sorted(self.numbers):
                return False
        
        return True
    
    def solve_puzzle(self, puzzle: List[List[int]]) -> List[List[List[int]]]:
        """Find all possible solutions to a puzzle. Returns list of solutions."""
        solutions = []
        
        def is_valid_placement(grid, row, col, num):
            # Check row constraint
            for c in range(self.grid_size):
                if c != col and grid[row][c] == num:
                    return False
            
            # Check column constraint  
            for r in range(self.grid_size):
                if r != row and grid[r][col] == num:
                    return False
            
            return True
        
        def solve_recursive(grid):
            # Find next empty cell
            for i in range(self.grid_size):
                for j in range(self.grid_size):
                    if grid[i][j] == 0:
                        # Try each number
                        for num in self.numbers:
                            if is_valid_placement(grid, i, j, num):
                                grid[i][j] = num
                                solve_recursive(grid)
                                grid[i][j] = 0  # Backtrack
                        return
            
            # No empty cells - found a solution
            solutions.append([row[:] for row in grid])
        
        puzzle_copy = [row[:] for row in puzzle]
        solve_recursive(puzzle_copy)
        return solutions
    
    def has_unique_solution(self, puzzle: List[List[int]]) -> bool:
        """Check if puzzle has exactly one solution"""
        solutions = self.solve_puzzle(puzzle)
        return len(solutions) == 1
    
    def create_puzzle(self, solution: List[List[int]], target_difficulty: str) -> List[List[int]]:
        """Create puzzle by strategically removing numbers"""
        
        # Define removal strategies for different difficulties
        difficulty_configs = {
            'very_easy': {'min_given': 10, 'max_given': 12},
            'easy': {'min_given': 8, 'max_given': 9},
            'medium': {'min_given': 6, 'max_given': 7},
            'hard': {'min_given': 4, 'max_given': 5},
            'expert': {'min_given': 3, 'max_given': 4}
        }
        
        config = difficulty_configs[target_difficulty]
        target_given = random.randint(config['min_given'], config['max_given'])
        
        # Start with full solution
        puzzle = [row[:] for row in solution]
        
        # Get all positions and shuffle them
        all_positions = [(i, j) for i in range(self.grid_size) for j in range(self.grid_size)]
        random.shuffle(all_positions)
        
        given_count = 16  # Start with all positions filled
        
        # Remove numbers while maintaining unique solution
        for row, col in all_positions:
            if given_count <= target_given:
                break
                
            # Temporarily remove the number
            original_value = puzzle[row][col]
            puzzle[row][col] = 0
            
            # Check if puzzle still has unique solution
            if self.has_unique_solution(puzzle):
                given_count -= 1
            else:
                # Put the number back if removing it creates multiple solutions
                puzzle[row][col] = original_value
        
        return puzzle
    
    def analyze_difficulty(self, puzzle: List[List[int]]) -> Dict:
        """Analyze puzzle and estimate actual difficulty"""
        
        def count_solving_techniques(puzzle):
            """Count different types of solving steps required"""
            working_grid = [row[:] for row in puzzle]
            techniques = {
                'naked_singles': 0,
                'hidden_singles': 0, 
                'constraint_propagation': 0
            }
            
            changed = True
            while changed:
                changed = False
                
                # Look for naked singles (cells with only one possibility)
                for i in range(self.grid_size):
                    for j in range(self.grid_size):
                        if working_grid[i][j] == 0:
                            possibilities = []
                            for num in self.numbers:
                                # Check if number can go in this position
                                valid = True
                                # Check row
                                if num in working_grid[i]:
                                    valid = False
                                # Check column
                                if valid:
                                    for r in range(self.grid_size):
                                        if working_grid[r][j] == num:
                                            valid = False
                                            break
                                
                                if valid:
                                    possibilities.append(num)
                            
                            if len(possibilities) == 1:
                                working_grid[i][j] = possibilities[0]
                                techniques['naked_singles'] += 1
                                changed = True
            
            return techniques
        
        techniques = count_solving_techniques(puzzle)
        given_numbers = sum(1 for row in puzzle for cell in row if cell != 0)
        
        # Calculate difficulty score
        difficulty_score = (
            techniques['naked_singles'] * 1 +
            techniques['hidden_singles'] * 2 +
            techniques['constraint_propagation'] * 3 +
            (16 - given_numbers) * 2
        )
        
        # Estimate solve time (in seconds)
        estimated_time = max(60, min(900, difficulty_score * 15 + given_numbers * 5))
        
        return {
            'given_numbers': given_numbers,
            'difficulty_score': difficulty_score,
            'estimated_time': estimated_time,
            'techniques': techniques
        }
    
    def generate_hints(self, puzzle: List[List[int]], solution: List[List[int]]) -> List[str]:
        """Generate progressive hints for the puzzle"""
        hints = []
        
        # Find good starting points for hints
        for i in range(self.grid_size):
            # Look for rows with many given numbers
            given_in_row = sum(1 for cell in puzzle[i] if cell != 0)
            if given_in_row >= 2:
                missing = [n for n in self.numbers if n not in puzzle[i]]
                if len(missing) == 2:
                    hints.append(f"Row {i+1} is missing {missing[0]} and {missing[1]}. Where can they go?")
                    break
        
        # Look for columns with constraints
        for j in range(self.grid_size):
            given_in_col = sum(1 for i in range(self.grid_size) if puzzle[i][j] != 0)
            if given_in_col >= 2:
                column_values = [puzzle[i][j] for i in range(self.grid_size) if puzzle[i][j] != 0]
                missing = [n for n in self.numbers if n not in column_values]
                if len(missing) == 2:
                    hints.append(f"Column {j+1} needs {missing[0]} and {missing[1]}. Check the row constraints.")
                    break
        
        # Find a position with limited possibilities
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                if puzzle[i][j] == 0:
                    row_values = [x for x in puzzle[i] if x != 0]
                    col_values = [puzzle[r][j] for r in range(self.grid_size) if puzzle[r][j] != 0]
                    used_values = set(row_values + col_values)
                    possibilities = [n for n in self.numbers if n not in used_values]
                    
                    if len(possibilities) == 1:
                        hints.append(f"Position ({i+1},{j+1}) can only be {possibilities[0]}. Do you see why?")
                        break
            if len(hints) >= 3:
                break
        
        # Ensure we have at least 3 hints
        while len(hints) < 3:
            hints.append("Look for positions where only one number can fit based on row and column constraints.")
        
        return hints[:3]


class PuzzleBatch:
    """Handles batch generation and management of puzzles"""
    
    def __init__(self):
        self.generator = NumberFillGenerator()
    
    def generate_daily_special(self, date: datetime, day_number: int) -> Dict:
        """Generate special 'Puzzle of the Day' with progressive difficulty"""
        
        # Progressive difficulty based on day number
        if day_number <= 7:
            difficulty = 'easy'
        elif day_number <= 21:
            difficulty = 'medium' 
        elif day_number <= 50:
            cycle = (day_number - 22) % 7
            difficulties = ['easy', 'easy', 'medium', 'medium', 'hard', 'medium', 'easy']
            difficulty = difficulties[cycle]
        else:
            # After 50 days, use weekly pattern
            day_of_week = date.weekday()  # 0=Monday, 6=Sunday
            weekly_pattern = ['easy', 'medium', 'medium', 'hard', 'hard', 'medium', 'easy']
            difficulty = weekly_pattern[day_of_week]
        
        solution = self.generator.generate_solution()
        puzzle = self.generator.create_puzzle(solution, difficulty)
        analysis = self.generator.analyze_difficulty(puzzle)
        hints = self.generator.generate_hints(puzzle, solution)
        
        return {
            'id': f'DAILY_{date.strftime("%Y%m%d")}',
            'date': date.strftime('%Y-%m-%d'),
            'type': 'daily_special',
            'difficulty': difficulty,
            'day_number': day_number,
            'puzzle': puzzle,
            'solution': solution,
            'hints': hints,
            'analysis': analysis,
            'is_daily_special': True
        }
    
    def generate_regular_puzzles(self, count: int, difficulty: str) -> List[Dict]:
        """Generate batch of regular play puzzles"""
        puzzles = []
        
        for i in range(count):
            solution = self.generator.generate_solution()
            puzzle = self.generator.create_puzzle(solution, difficulty)
            analysis = self.generator.analyze_difficulty(puzzle)
            hints = self.generator.generate_hints(puzzle, solution)
            
            puzzle_data = {
                'id': f'REG_{difficulty.upper()}_{i+1:04d}_{random.randint(1000,9999)}',
                'type': 'regular',
                'difficulty': difficulty,
                'puzzle': puzzle,
                'solution': solution,
                'hints': hints,
                'analysis': analysis,
                'is_daily_special': False,
                'generated_at': datetime.now().isoformat()
            }
            
            puzzles.append(puzzle_data)
        
        return puzzles
    
    def generate_app_launch_content(self) -> Dict:
        """Generate complete content package for app launch"""
        
        print("Generating app launch content...")
        
        content = {
            'daily_specials': [],
            'regular_puzzles': {
                'easy': [],
                'medium': [], 
                'hard': []
            },
            'metadata': {
                'generated_at': datetime.now().isoformat(),
                'version': '1.0',
                'total_puzzles': 0
            }
        }
        
        # Generate 90 days of daily specials
        print("Creating 90 daily special puzzles...")
        start_date = datetime(2024, 1, 1)
        for day in range(90):
            current_date = start_date + timedelta(days=day)
            daily_puzzle = self.generate_daily_special(current_date, day + 1)
            content['daily_specials'].append(daily_puzzle)
            
            if (day + 1) % 10 == 0:
                print(f"  Generated {day + 1}/90 daily puzzles...")
        
        # Generate regular play puzzles for binge sessions
        regular_counts = {
            'easy': 200,    # Lots of easy for beginners
            'medium': 150,  # Good middle ground
            'hard': 100     # Fewer hard puzzles
        }
        
        for difficulty, count in regular_counts.items():
            print(f"Creating {count} {difficulty} regular puzzles...")
            regular_puzzles = self.generate_regular_puzzles(count, difficulty)
            content['regular_puzzles'][difficulty] = regular_puzzles
            
            print(f"  Generated {count} {difficulty} puzzles")
        
        # Calculate totals
        total_puzzles = (
            len(content['daily_specials']) + 
            sum(len(puzzles) for puzzles in content['regular_puzzles'].values())
        )
        content['metadata']['total_puzzles'] = total_puzzles
        
        print(f"\nGeneration complete!")
        print(f"Daily specials: {len(content['daily_specials'])}")
        print(f"Regular puzzles: {total_puzzles - len(content['daily_specials'])}")
        print(f"Total puzzles: {total_puzzles}")
        
        return content


def main():
    """Main function to demonstrate the puzzle generation system"""
    
    print("=== Daily Numbers Puzzle Generator ===\n")
    
    # Initialize the batch generator
    batch = PuzzleBatch()
    
    # Demo: Generate a single puzzle
    print("Demo: Generating a single medium puzzle...")
    generator = NumberFillGenerator()
    solution = generator.generate_solution()
    puzzle = generator.create_puzzle(solution, 'medium')
    analysis = generator.analyze_difficulty(puzzle)
    hints = generator.generate_hints(puzzle, solution)
    
    print("\nPuzzle:")
    for row in puzzle:
        print([x if x != 0 else '_' for x in row])
    
    print("\nSolution:")
    for row in solution:
        print(row)
    
    print(f"\nAnalysis:")
    print(f"  Given numbers: {analysis['given_numbers']}")
    print(f"  Estimated solve time: {analysis['estimated_time']} seconds")
    print(f"  Difficulty score: {analysis['difficulty_score']}")
    
    print(f"\nHints:")
    for i, hint in enumerate(hints, 1):
        print(f"  {i}. {hint}")
    
    # Ask user what they want to generate
    print("\n" + "="*50)
    print("What would you like to generate?")
    print("1. Single puzzle (quick test)")
    print("2. Daily special for specific date")
    print("3. Batch of regular puzzles")
    print("4. Complete app launch content (540+ puzzles)")
    print("5. Custom batch")
    
    choice = input("\nEnter your choice (1-5): ").strip()
    
    if choice == '1':
        difficulty = input("Enter difficulty (very_easy/easy/medium/hard/expert): ").strip()
        if difficulty in ['very_easy', 'easy', 'medium', 'hard', 'expert']:
            solution = generator.generate_solution()
            puzzle = generator.create_puzzle(solution, difficulty)
            analysis = generator.analyze_difficulty(puzzle)
            
            print(f"\n{difficulty.title()} Puzzle:")
            for row in puzzle:
                print([x if x != 0 else '_' for x in row])
            print(f"Estimated solve time: {analysis['estimated_time']} seconds")
    
    elif choice == '2':
        date_str = input("Enter date (YYYY-MM-DD): ").strip()
        day_num = int(input("Enter day number (1-365): ").strip())
        try:
            date = datetime.strptime(date_str, '%Y-%m-%d')
            daily_puzzle = batch.generate_daily_special(date, day_num)
            print(f"\nDaily Special for {date_str} (Day {day_num}):")
            print(f"Difficulty: {daily_puzzle['difficulty']}")
            for row in daily_puzzle['puzzle']:
                print([x if x != 0 else '_' for x in row])
        except ValueError:
            print("Invalid date format!")
    
    elif choice == '3':
        count = int(input("How many puzzles? ").strip())
        difficulty = input("Difficulty (easy/medium/hard): ").strip()
        if difficulty in ['easy', 'medium', 'hard']:
            puzzles = batch.generate_regular_puzzles(count, difficulty)
            filename = f"{difficulty}_puzzles_{count}.json"
            with open(filename, 'w') as f:
                json.dump(puzzles, f, indent=2)
            print(f"\nGenerated {count} {difficulty} puzzles and saved to {filename}")
    
    elif choice == '4':
        confirm = input("This will generate 540+ puzzles and may take 5-10 minutes. Continue? (y/n): ")
        if confirm.lower() == 'y':
            content = batch.generate_app_launch_content()
            filename = "app_launch_content.json"
            with open(filename, 'w') as f:
                json.dump(content, f, indent=2)
            print(f"\nComplete app content saved to {filename}")
            print(f"File size: ~{len(json.dumps(content)) / 1024 / 1024:.1f} MB")
    
    elif choice == '5':
        print("Custom batch generation:")
        easy_count = int(input("Easy puzzles: ") or "0")
        medium_count = int(input("Medium puzzles: ") or "0")
        hard_count = int(input("Hard puzzles: ") or "0")
        
        custom_content = {'easy': [], 'medium': [], 'hard': []}
        
        if easy_count > 0:
            custom_content['easy'] = batch.generate_regular_puzzles(easy_count, 'easy')
        if medium_count > 0:
            custom_content['medium'] = batch.generate_regular_puzzles(medium_count, 'medium')
        if hard_count > 0:
            custom_content['hard'] = batch.generate_regular_puzzles(hard_count, 'hard')
        
        filename = "custom_batch.json"
        with open(filename, 'w') as f:
            json.dump(custom_content, f, indent=2)
        
        total = easy_count + medium_count + hard_count
        print(f"\nGenerated {total} puzzles and saved to {filename}")
    
    else:
        print("Invalid choice!")


if __name__ == "__main__":
    main()
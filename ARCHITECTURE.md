# ARCHITECTURE.md — Habit Tracker CLI

A layered Python CLI application for tracking daily habits, logging completions, viewing weekly streaks, and exporting data to CSV. Built with strict architectural layering.

## Module Structure

### types/ — Pure Type Definitions
- `habit.py`: Dataclass `Habit(id, name, description, created_at)`
- `log_entry.py`: Dataclass `HabitLog(id, habit_id, date, completed)`
- `streak.py`: Dataclass `Streak(habit_id, habit_name, current_streak, longest_streak, weekly_total)`

### config/ — Constants and Settings
- `settings.py`: Database path, default CSV export location, app constants
- Reads environment or uses sensible defaults (`./.habits.db`)

### repo/ — Data Access Layer (SQLite)
- `db.py`: Database initialization, schema creation
- `habit_repo.py`: CRUD operations for habits
  - `add_habit(name, description) -> Habit`
  - `get_habit(habit_id) -> Habit | None`
  - `list_habits() -> list[Habit]`
  - `delete_habit(habit_id) -> bool`
- `log_repo.py`: CRUD operations for habit logs
  - `log_completion(habit_id, date) -> HabitLog`
  - `get_logs_for_habit(habit_id, start_date, end_date) -> list[HabitLog]`
  - `delete_log(log_id) -> bool`

### service/ — Business Logic
- `habit_service.py`:
  - `create_habit(name, description) -> Habit`
  - `get_all_habits() -> list[Habit]`
  - `remove_habit(habit_id) -> bool`
- `log_service.py`:
  - `log_habit_completion(habit_id, date=None) -> HabitLog`
  - `get_habit_logs(habit_id, start_date, end_date) -> list[HabitLog]`
- `streak_service.py`:
  - `calculate_streak(habit_id) -> Streak`
  - `calculate_weekly_summary(habit_id, date=None) -> Streak`
  - `get_all_streaks() -> list[Streak]`
- `export_service.py`:
  - `export_to_csv(output_path) -> str` (returns file path)
  - `export_habit_logs_csv(habit_id, output_path) -> str`

### providers/ — Cross-Cutting Concerns
- `validators.py`: Input validation (habit name, date parsing)
- `timestamp.py`: Timezone-aware datetime helpers
- `errors.py`: Custom exception classes (HabitNotFound, InvalidDate, etc.)

### runtime/ — CLI Orchestration
- `main.py`: Entry point, argument parser, command dispatcher
  - Commands: `add`, `log`, `streak`, `summary`, `list`, `export`, `delete`
  - Delegates to service layer, passes results to UI

### ui/ — CLI Output Formatting
- `formatter.py`:
  - `format_habit_list(habits) -> str`
  - `format_streak(streak) -> str`
  - `format_weekly_summary(streaks) -> str`
- `printer.py`: Output to stdout with colors/tables (using `tabulate` library)

### utils/ — Pure Helpers
- `dates.py`: Pure date math (e.g., `get_week_start(date)`, `days_between(date1, date2)`)
- `parsing.py`: Pure string parsing (e.g., `parse_date(string) -> date`)

## Interfaces

### Habit Lifecycle
1. User runs `habit add "Morning Run" "20 min jog"`
2. `runtime.main` parses command → calls `habit_service.create_habit()`
3. `habit_service` validates input (via `providers.validators`), calls `repo.habit_repo.add_habit()`
4. `repo` inserts into SQLite, returns `Habit` object
5. `runtime` passes `Habit` to `ui.formatter.format_habit_list()` → prints to stdout

### Log Completion
1. User runs `habit log <habit_id>` (or no args for today)
2. `runtime.main` → `log_service.log_habit_completion(habit_id, date=today)`
3. `log_service` validates habit exists, calls `repo.log_repo.log_completion()`
4. `repo` inserts log entry, returns `HabitLog`
5. `runtime` → `ui.printer` → success message

### Streak Calculation
1. User runs `habit streak <habit_id>`
2. `runtime.main` → `streak_service.calculate_streak(habit_id)`
3. `streak_service` queries `repo.log_repo.get_logs_for_habit()` → computes streak logic
4. Returns `Streak` object
5. `runtime` → `ui.formatter.format_streak()` → prints table

### Weekly Summary
1. User runs `habit summary` (all habits)
2. `runtime.main` → `streak_service.get_all_streaks()`
3. `streak_service` loops through all habits, computes streaks
4. Returns `list[Streak]`
5. `runtime` → `ui.formatter.format_weekly_summary()` → prints table with all habits

### CSV Export
1. User runs `habit export [output_path]`
2. `runtime.main` → `export_service.export_to_csv(output_path)`
3. `export_service` queries all habits and logs, formats as CSV
4. Writes file, returns path
5. `runtime` → `ui.printer` → success message with file path

## Shared Data Structures

```python
# types/habit.py
@dataclass
class Habit:
    id: int
    name: str
    description: str | None
    created_at: str  # ISO 8601 datetime

# types/log_entry.py
@dataclass
class HabitLog:
    id: int
    habit_id: int
    date: str  # ISO 8601 date (YYYY-MM-DD)
    completed: bool

# types/streak.py
@dataclass
class Streak:
    habit_id: int
    habit_name: str
    current_streak: int  # days
    longest_streak: int  # days
    weekly_total: int    # completions this week
```

## External Dependencies

- **sqlite3**: Built-in, no install needed. Database persistence.
- **dataclasses**: Built-in, Python 3.7+. Type-safe data structures.
- **argparse**: Built-in. CLI argument parsing.
- **csv**: Built-in. CSV export.
- **tabulate**: Third-party (pip install). Pretty-print tables in terminal.
- **datetime**: Built-in. Date/time handling.

## Entry Points

- **CLI**: `python -m src.runtime.main add|log|streak|summary|list|export|delete [args]`
- **Tests**: `pytest tests/` (not under src/, not lint-checked)

## Architectural Constraints

1. **Layer boundaries strictly enforced** by `lint.py`
2. **Parse-don't-validate**: CLI input is parsed into types immediately; internal code trusts types
3. **No file exceeds 300 lines** — split larger modules into smaller files
4. **Immutable data**: types/ classes are frozen dataclasses
5. **No circular imports**: DAG is strictly enforced (types → config → repo → service → runtime → ui)

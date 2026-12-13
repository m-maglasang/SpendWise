# SpendWise: A Personal Budgeting System

## CS 26 Exam 3 – Technical Documentation (OOP + SQLite + PyQt6)

> 

## 1. Project Information

| Field | Details |
|---|---|
| Project title | SpendWise: A Personal Budgeting System |
| Student | Maiezha Carelle M. Maglasang |
| Course / Section | CS 26 – Software Development Fundamentals / [Section] |
| Examination | Exam 3 – Technical Documentation (Weeks 6–7) |
| Development tools | Python 3.x, VS Code, SQLite (`sqlite3` module), PyQt6 [version: run `pip show PyQt6`] |
| Program file | `SpendWise.py` (database file `spendwise.db` is created automatically) |
| Submission date | [Date] |

## 2. System Overview and Objectives

### 2.1 Problem Description

Many students receive a limited allowance and do not keep track of small daily expenses. They rely on memory or scattered notes, so they run out of money without knowing which spending caused it. Adding expenses by hand is slow, easy to get wrong, and does not show when a budget has been exceeded. SpendWise is a desktop application that lets a user record expenses, group them by category, compare them with a budget, and keep the records in a database so they are available the next time the program is opened.

### 2.2 Intended Users

- **Students and young adults** who manage an allowance or a small income and want to see where their money goes.

### 2.3 Objectives

1. Record expenses (description, amount, category, date) through a graphical form and store them in an SQLite database.
2. Display, search, filter, edit, and delete saved expenses (full CRUD).
3. Compute total spending, spending per category, and the remaining balance against a budget set by the user, and warn the user when the budget is exceeded.
4. Show all money values with the peso sign (₱) and reject invalid input with clear messages.
5. Keep records between runs using the database file, and allow expenses to be exported to a CSV or text file.

### 2.4 Key Features: Completed and Planned

| Status | Feature |
|---|---|
| **Completed** | Add, view, edit, and delete expenses |
| **Completed** | Search by description and filter by category |
| **Completed** | Set/change the budget; summary of total spent, remaining balance, and spending per category |
| **Completed** | Over-budget warning (remaining balance below zero) |
| **Completed** | Peso sign (₱) with thousands separators and two decimals on every money value |
| **Completed** | Data saved in `spendwise.db` (SQLite); export to `.csv` or `.txt` |
| **Completed** | Validation with messages shown in the window (no crashes on bad input) |
| *Planned (not implemented)* | User accounts and login |
| *Planned (not implemented)* | Separate budget per category; weekly/monthly reports; charts |
| *Planned (not implemented)* | Importing expenses from a file |

### 2.5 Input–Process–Output

| Input | Process | Output |
|---|---|---|
| Description, amount, category, date (form) | Validate each field in the `Expense` class; insert into SQLite | New row in the expense table; "Expense recorded." |
| Selected row + changed values | Validate; `UPDATE` the row | Updated row; "Expense updated." |
| Selected row + confirmation | `DELETE` the row | Row removed; "Expense deleted." |
| Search text / category choice | `SELECT` with `LIKE` and category condition | Filtered table |
| Budget amount | Validate; save in `budget` table | "Budget saved."; new summary figures |
| Click on "Summary" | `SUM` of amounts; `GROUP BY` category; budget − total | Budget, total spent, remaining balance, category totals, warning |
| File name chosen in the Save dialog | Pick an exporter by file extension; write the file | `.csv` or `.txt` file; "Exported to ..." |

## 3. Functional Requirements and Workflow

### 3.1 Functional Requirements

| ID | Requirement | Implementation |
|---|---|---|
| FR-01 | Add an expense | `ExpenseDialog.on_save()` → `Database.add_expense()` |
| FR-02 | View all expenses | `SpendWiseWindow.refresh_table()` → `Database.get_expenses()` |
| FR-03 | Edit an expense | `on_edit_clicked()` → `Database.update_expense()` |
| FR-04 | Delete an expense (with confirmation) | `on_delete_clicked()` → `Database.delete_expense()` |
| FR-05 | Search and filter expenses | `search_edit`, `filter_combo` → `get_expenses(search, category)` |
| FR-06 | Set the budget | `on_set_budget_clicked()` → `Database.set_budget()` |
| FR-07 | Show summary and warning | `refresh_summary()` using `total_spent()`, `totals_by_category()` |
| FR-08 | Show money with ₱ | `peso()` helper |
| FR-09 | Validate input | `parse_amount()` and the `Expense` property setters |
| FR-10 | Export to a file | `on_export_clicked()` → `CsvExporter` / `TextExporter` |
| FR-11 | Keep data between runs | SQLite file `spendwise.db` |

### 3.2 Workflow: Adding an Expense (one complete transaction)

1. The user clicks **Add New Expense** on the Expenses page. The button's `clicked` signal runs `on_add_clicked()`.
2. `on_add_clicked()` creates an `ExpenseDialog` and shows it.
3. The user types a description and amount, picks a category and date, and clicks **Save Expense**.
4. `ExpenseDialog.on_save()` tries to create an `Expense` object from the form values. The `Expense` setters validate every field.
5. If a value is invalid, a `ValueError` is raised, the message is shown in red inside the dialog, and the dialog stays open. Nothing is saved.
6. If all values are valid, the dialog closes and `on_add_clicked()` calls `Database.add_expense()`.
7. `add_expense()` runs a parameterized `INSERT` statement and commits it (or rolls back if SQLite reports an error).
8. The window calls `refresh_table()` to read the rows again from SQLite and redraw the table, with amounts shown as `₱85.50`.
9. The status bar shows "Expense recorded."

### 3.3 Validation and Error Messages

| Situation | Where checked | Message shown to the user |
|---|---|---|
| Description is blank | `Expense.description` setter | "Description is required" (red text in the dialog) |
| Amount is blank | `parse_amount()` | "Amount is required" |
| Amount is not a number (`abc`) | `parse_amount()` | "Amount must be a number" |
| Amount is zero, negative, `nan`, or `inf` | `parse_amount()` | "Amount must be greater than zero" |
| Date is not `YYYY-MM-DD` | `Expense.expense_date` setter | "Date must be in YYYY-MM-DD format" |
| Budget is blank, non-numeric, or not above zero | `parse_amount(value, "Budget")` | "Budget is required" / "Budget must be a number" / "Budget must be greater than zero" |
| Edit or delete with no row selected | `on_edit_clicked()`, `on_delete_clicked()` | Message box: "Please select an expense first." |
| Database cannot be read or written | `except sqlite3.Error` in the handlers | Message box: "Could not save the expense: ..." |
| Export file cannot be written | `except OSError` in `on_export_clicked()` | Message box: "Could not write the file: ..." |

## 4. OOP Design

### 4.1 Classes, Attributes, and Methods

```text
Exporter (base class)
├── CsvExporter
└── TextExporter

Expense          (one expense; validates its own data)
Database         (all SQLite work; works with Expense objects)

QDialog     ──► ExpenseDialog     (form; creates an Expense)
QMainWindow ──► SpendWiseWindow   (main window; uses Database, ExpenseDialog, exporters)
```

| Class | Key attributes | Important methods | Responsibility |
|---|---|---|---|
| `Expense` | `__expense_id`, `__description`, `__amount`, `__category`, `__expense_date` | `__init__()`, property getters/setters, `__str__()` | Holds one expense and refuses invalid values |
| `Database` | `conn` (SQLite connection) | `add_expense()`, `get_expenses()`, `get_expense()`, `update_expense()`, `delete_expense()`, `get_budget()`, `set_budget()`, `total_spent()`, `totals_by_category()`, `remaining_balance()`, `close()` | Creates the tables and performs every SQL operation |
| `Exporter` | `extension` | `export()` | Base class that defines what an exporter must do |
| `CsvExporter` | `extension = ".csv"` | `export()` | Writes expenses as a CSV file |
| `TextExporter` | `extension = ".txt"` | `export()` | Writes a readable text report with ₱ amounts and totals |
| `ExpenseDialog` | `description_edit`, `amount_edit`, `category_combo`, `date_edit`, `error_label`, `expense` | `on_save()` | Pop-up form for adding and editing |
| `SpendWiseWindow` | `db`, `table`, `category_table`, buttons, labels | `refresh_table()`, `refresh_summary()`, `on_add_clicked()`, `on_edit_clicked()`, `on_delete_clicked()`, `on_set_budget_clicked()`, `on_export_clicked()` | Main window: shows data and reacts to the user |

**Why these classes exist:** `Expense` keeps the rules about what a valid expense is in one place. `Database` keeps all SQL in one place, so the window never contains SQL. The window classes only handle what the user sees and clicks. This separation makes each part easier to test (the automated tests in Section 8.3 test `Expense`, `Database`, and the exporters without opening a window).

### 4.2 Objects and Constructors

A class is the blueprint; an object is one actual expense created from it. The constructor `__init__()` runs when the object is created:

```python
class Expense:
    def __init__(self, description, amount, category, expense_date, expense_id=None):
        self.__expense_id = expense_id
        self.description = description      # these lines call the setters below,
        self.amount = amount                # so each value is validated
        self.category = category
        self.expense_date = expense_date
```

```python
lunch = Expense("Lunch", "85.50", "Food", "2026-11-10")   # one object
fare = Expense("Jeepney", "14.50", "Transportation", "2026-11-10")   # another object
```

Because the constructor assigns through the setters, it is impossible to create an `Expense` with, for example, a blank description.

### 4.3 Encapsulation

The data inside `Expense` is private (names start with `__`, so Python changes the real attribute name to `_Expense__amount`). Other code reads values through properties and can only change them through setters that validate the new value:

```python
@property
def amount(self):
    return self.__amount

@amount.setter
def amount(self, value):
    self.__amount = parse_amount(value)
```

`expense_id` has a getter but no setter, so it is read-only. If a setter rejects a value, the old value is kept. Name mangling is not a security feature; the protection comes from always going through the validated setters.

### 4.4 Inheritance

`CsvExporter` and `TextExporter` inherit from `Exporter`. In addition, the GUI classes inherit from PyQt classes: `ExpenseDialog(QDialog)` gets all the behavior of a dialog window, and `SpendWiseWindow(QMainWindow)` gets a window with a status bar. They call `super().__init__()` to set up the parent class first.

```python
class Exporter:
    extension = ""
    def export(self, path, expenses, budget):
        raise NotImplementedError("Subclasses must write their own export()")

class CsvExporter(Exporter):
    extension = ".csv"
    def export(self, path, expenses, budget): ...

class TextExporter(Exporter):
    extension = ".txt"
    def export(self, path, expenses, budget): ...
```

### 4.5 Polymorphism

Both exporters have an `export()` method with the same name and parameters, but each writes a different format. The program can call `export()` without knowing which kind of exporter it has:

```python
def choose_exporter(path):
    suffix = Path(path).suffix.lower()
    for exporter in (CsvExporter(), TextExporter()):
        if exporter.extension == suffix:
            return exporter, path
    return CsvExporter(), path + ".csv"

# in SpendWiseWindow.on_export_clicked():
exporter, path = choose_exporter(path)
exporter.export(path, self.db.get_expenses(), self.db.get_budget())   # same call, different result
```

If the user picks `report.csv`, a CSV file is written; if the user picks `report.txt`, a text report is written. The base class `Exporter.export()` raises `NotImplementedError`, so every subclass is required to provide its own version (abstraction).

### 4.6 How the Classes Collaborate: Adding an Expense

1. `SpendWiseWindow.on_add_clicked()` creates an `ExpenseDialog`.
2. `ExpenseDialog.on_save()` creates an `Expense` object (this validates the data).
3. The window passes that `Expense` to `Database.add_expense()`.
4. `Database` writes it to SQLite using the object's properties (`expense.description`, `expense.amount`, ...).
5. The window asks `Database.get_expenses()` for the rows again. `Database` turns each SQL row back into an `Expense` object, and the window displays them.

## 5. SQLite Database Design

### 5.1 Tables and Relationships

**Database file:** `spendwise.db` (created next to `SpendWise.py` the first time the program runs)
**Tables:** `categories`, `expenses`, `budget`

```text
categories (1) ─────────── (many) expenses
 category_id (PK)                  expense_id (PK)
 name (UNIQUE)                     category_id (FK → categories.category_id)

budget  (a single row, budget_id = 1)
```

**Table `categories`**

| Column | Type | Constraint | Purpose |
|---|---|---|---|
| category_id | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique id of the category |
| name | TEXT | NOT NULL, UNIQUE | Category name (Food, Transportation, ...) |

**Table `expenses`**

| Column | Type | Constraint | Purpose |
|---|---|---|---|
| expense_id | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique id of the expense |
| description | TEXT | NOT NULL | What the money was spent on |
| amount | REAL | NOT NULL, CHECK (amount > 0) | Amount in pesos |
| category_id | INTEGER | NOT NULL, FOREIGN KEY → categories | Which category the expense belongs to |
| expense_date | TEXT | NOT NULL | Date written as `YYYY-MM-DD` |

**Table `budget`**

| Column | Type | Constraint | Purpose |
|---|---|---|---|
| budget_id | INTEGER | PRIMARY KEY, CHECK (budget_id = 1) | Makes sure only one budget row exists |
| amount | REAL | NOT NULL, CHECK (amount > 0) | The user's budget in pesos |

```sql
CREATE TABLE IF NOT EXISTS categories (
    category_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS expenses (
    expense_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    description  TEXT NOT NULL,
    amount       REAL NOT NULL CHECK (amount > 0),
    category_id  INTEGER NOT NULL,
    expense_date TEXT NOT NULL,
    FOREIGN KEY (category_id) REFERENCES categories (category_id)
);
CREATE TABLE IF NOT EXISTS budget (
    budget_id INTEGER PRIMARY KEY CHECK (budget_id = 1),
    amount    REAL NOT NULL CHECK (amount > 0)
);
```

(These statements are inside `Database._create_tables()` and run through `executescript()`.) `CREATE TABLE IF NOT EXISTS` lets the program start normally whether or not the file already exists. The five categories are inserted with `INSERT OR IGNORE`, so they are not duplicated on later runs.

> **Design note:** Amounts use `REAL` for simplicity. Floating-point numbers can be slightly inexact (see Section 8.4), so the program rounds totals to two decimals. A production accounting system would store centavos as integers.

### 5.2 Connection Management and Transactions

```python
def __init__(self, path=DB_FILE):
    self.conn = sqlite3.connect(str(path))          # opens (or creates) the file
    self.conn.execute("PRAGMA foreign_keys = ON")   # make SQLite enforce foreign keys
    self._create_tables()
```

One connection is opened when the program starts and closed in `SpendWiseWindow.closeEvent()` when the window is closed. SQLite does not enforce foreign keys unless `PRAGMA foreign_keys = ON` is run on each connection, so it is run immediately.

All changes go through one helper that **commits** when the statement works and **rolls back** when it fails:

```python
def _write(self, sql, params=()):
    try:
        cursor = self.conn.execute(sql, params)
        self.conn.commit()
        return cursor
    except sqlite3.Error:
        self.conn.rollback()
        raise
```

After a rollback, the exception is raised again so the window can show a message to the user.

### 5.3 CRUD Operations

All SQL uses `?` placeholders (parameterized statements), so user text is never joined into the SQL string. This prevents SQL injection.

| Operation | Method | Statement |
|---|---|---|
| **Create** | `add_expense()` | `INSERT INTO expenses (description, amount, category_id, expense_date) VALUES (?, ?, (SELECT category_id FROM categories WHERE name = ?), ?)` |
| **Read** | `get_expenses()` | `SELECT ... FROM expenses e JOIN categories c ON ... WHERE e.description LIKE ? AND (? = 'All' OR c.name = ?) ORDER BY e.expense_date DESC, e.expense_id DESC` |
| **Read** | `get_expense()` | `SELECT ... WHERE e.expense_id = ?` |
| **Update** | `update_expense()` | `UPDATE expenses SET description = ?, amount = ?, expense_date = ?, category_id = (SELECT ...) WHERE expense_id = ?` |
| **Delete** | `delete_expense()` | `DELETE FROM expenses WHERE expense_id = ?` |
| Budget | `set_budget()` / `get_budget()` | `INSERT OR REPLACE INTO budget (budget_id, amount) VALUES (1, ?)` / `SELECT amount FROM budget WHERE budget_id = 1` |
| Totals | `total_spent()` | `SELECT COALESCE(SUM(amount), 0) FROM expenses` |
| Totals | `totals_by_category()` | `SELECT c.name, SUM(e.amount) ... GROUP BY c.name ORDER BY c.name` |

```python
def add_expense(self, expense):
    cursor = self._write(
        "INSERT INTO expenses (description, amount, category_id, expense_date) "
        "VALUES (?, ?, (SELECT category_id FROM categories WHERE name = ?), ?)",
        (expense.description, expense.amount, expense.category, expense.expense_date))
    return cursor.lastrowid

def delete_expense(self, expense_id):
    cursor = self._write("DELETE FROM expenses WHERE expense_id = ?", (expense_id,))
    if cursor.rowcount == 0:
        raise ValueError("Expense not found")
```

`cursor.rowcount` tells how many rows were changed; if it is 0, the expense id did not exist and a `ValueError` is raised.

### 5.4 Database Error Handling

- `sqlite3.IntegrityError` is raised if a rule is broken (for example `amount <= 0` or an unknown `category_id`). `_write()` rolls back and re-raises it.
- The window catches `sqlite3.Error` around database calls and shows a message box instead of crashing.
- If the database file cannot be opened at startup, `main()` shows a message box and exits.

## 6. PyQt6 GUI Design and Integration

### 6.1 Screens and Forms

| Screen | Purpose |
|---|---|
| **Expenses page** | Shows the expense table; buttons for Add, Edit, Delete, Export; search box and category filter |
| **Add New Expense / Edit Expense dialog** | Form for entering or changing one expense; shows validation errors in red |
| **Summary page** | Shows budget, total spent, remaining balance, warning, spending per category, and the "Set Budget" form |
| **Confirmation / message boxes** | Confirm a delete; report problems or missing selection |
| **Save File dialog** | Lets the user choose where to export the file and its format |

### 6.2 Controls and Layout

| PyQt6 control | Where it is used | Purpose |
|---|---|---|
| `QMainWindow` | `SpendWiseWindow` | Main window with a status bar for success messages |
| `QStackedWidget` | Main window | Holds the two pages and shows one at a time |
| `QPushButton` | Navigation, Add/Edit/Delete/Export, Save Expense, Cancel, Set Budget | Triggers actions |
| `QLineEdit` | Description, amount, search box, budget box | Text input |
| `QComboBox` | Category (form) and category filter | Choose from fixed options |
| `QDateEdit` | Date in the form | Date input with a calendar pop-up (default: today) |
| `QTableWidget` | Expense list and category totals | Shows rows and columns (read-only, one row selectable) |
| `QLabel` | Summary values, warning text, error text | Displays information |
| `QDialog` | `ExpenseDialog` | Pop-up form |
| `QMessageBox` | Delete confirmation, warnings, errors | Messages to the user |
| `QFileDialog` | Export | Choose the export file |
| `QVBoxLayout`, `QHBoxLayout`, `QFormLayout` | All screens | Arrange the controls |

### 6.3 Signals, Slots, and Event Handling

A *signal* is an event emitted by a widget (for example a button's `clicked`). A *slot* is the Python method that runs in response. They are linked with `connect()`:

```python
self.add_button = QPushButton("Add New Expense")
self.add_button.clicked.connect(self.on_add_clicked)         # click -> on_add_clicked()
self.search_edit.textChanged.connect(self.refresh_table)     # typing -> refresh_table()
self.filter_combo.currentIndexChanged.connect(self.refresh_table)
```

```python
def on_add_clicked(self):
    dialog = ExpenseDialog(self)
    if dialog.exec():                     # exec() returns 1 if Saved, 0 if Cancelled
        try:
            self.db.add_expense(dialog.expense)
        except sqlite3.Error as error:
            self.show_error(f"Could not save the expense: {error}")
            return
        self.refresh_table()
        self.show_message("Expense recorded.")
```

**Flow of one action:**

```text
User clicks "Save Expense"
   → clicked signal → ExpenseDialog.on_save()          (PyQt event handler)
   → Expense(...) validates the values                  (application logic)
   → Database.add_expense() runs INSERT + commit        (SQLite operation)
   → refresh_table() redraws the table, status bar says "Expense recorded."   (GUI feedback)
```

**Input validation in the form:**

```python
def on_save(self):
    try:
        self.expense = Expense(
            self.description_edit.text(),
            self.amount_edit.text(),
            self.category_combo.currentText(),
            self.date_edit.date().toString(QT_DATE_FORMAT),
            self._editing_id)
    except ValueError as error:
        self.error_label.setText(str(error))     # show the message in red
        return                                   # keep the dialog open
    self.accept()                                # close the dialog successfully
```


## 7. Implemented Functions

| Function / method | Class / layer | Purpose |
|---|---|---|
| `peso(amount)` | Helper | Formats a number as money, e.g. `₱1,234.50` or `-₱30.00` |
| `parse_amount(value, label)` | Helper | Converts text to a valid positive amount (2 decimals) or raises `ValueError` |
| `Expense.__init__()` and setters | `Expense` | Create and validate an expense |
| `Database._create_tables()` | `Database` | Create the tables and insert the categories |
| `Database._write()` | `Database` | Run a change with commit/rollback |
| `add_expense()`, `get_expenses()`, `get_expense()`, `update_expense()`, `delete_expense()` | `Database` | CRUD for expenses |
| `set_budget()`, `get_budget()` | `Database` | Save and read the budget |
| `total_spent()`, `totals_by_category()`, `remaining_balance()` | `Database` | Summary figures (rounded to 2 decimals) |
| `CsvExporter.export()`, `TextExporter.export()` | Exporters | Write the export file |
| `choose_exporter(path)` | Helper | Pick an exporter based on the file extension |
| `refresh_table()`, `refresh_summary()` | `SpendWiseWindow` | Redraw the tables and summary from the database |
| `on_add_clicked()`, `on_edit_clicked()`, `on_delete_clicked()`, `on_set_budget_clicked()`, `on_export_clicked()` | `SpendWiseWindow` | Event handlers (slots) |
| `ExpenseDialog.on_save()` | `ExpenseDialog` | Validate the form and close it if valid |
| `main()` | Start-up | Create the application, database, and window |

## 8. Testing, Debugging, and Results

### 8.1 How Testing Was Done

1. **Manual GUI tests** (Section 8.2): the steps are done by hand in the running program. The full list of test cases (22 cases) is in `SpendWise_Test_Cases.md`; the most important are summarized below.
2. **Automated tests** (Section 8.3): the file `test_spendwise.py` uses Python's `unittest` to test the `Expense` class, the `Database` class (using a temporary database file), the exporters, and the helpers.

### 8.2 GUI Test Cases 

| Test ID | Feature | Input / precondition | Expected result | Actual result | Status |
|---|---|---|---|---|---|
| EXP_001 | Add expense | Description `Lunch`, amount `85.50`, category Food, today's date | Status bar shows "Expense recorded."; row appears with `₱85.50` |  |  |
| EXP_002 | Summary | Budget 500; Lunch 85.50 (Food), Jeepney 14.50 (Transportation) | Total spent `₱100.00`; remaining `₱400.00`; Food `₱85.50`, Transportation `₱14.50`; no warning |  |  | 
| EXP_003 | Boundary: spending equals budget | Budget 100; one expense of 100 | Remaining `₱0.00`; no warning |  |  | 
| EXP_004 | Edit expense | Change Lunch amount to `95.00` | "Expense updated."; row shows `₱95.00` |  |  | 
| EXP_005 | Delete expense | Select a row, click Delete Selected, then Yes | "Expense deleted."; row removed |  |  | 
| EXP_010 | Over-budget warning | Budget 50; one expense of 80 | Remaining `-₱30.00`; "WARNING: You have exceeded your budget!" |  |  | 
| EXP_012 | Persistence | Close and reopen the program | Same expenses and budget appear |  |  | 
| EXP_NEG_001 | Invalid: negative amount | Amount `-5` | Red message "Amount must be greater than zero"; nothing is saved |  |  | 
| EXP_NEG_002 | Invalid: blank description | Description left blank | Red message "Description is required"; nothing is saved |  |  | 
| EXP_NEG_003 | Invalid: non-numeric amount | Amount `abc` | Red message "Amount must be a number" |  |  | 

### 8.3 Automated Tests (Expense, Database, Exporters)

Command: `python -m unittest -v test_spendwise`

Result observed: **`Ran 36 tests ... OK`** (36 passed, 0 failed, 0 errors).

| Test (method name) | What it checks | Result |
|---|---|---|
| `test_valid_expense` | A valid `Expense` is created and the description is trimmed | ok |
| `test_blank_description` | Blank description raises "Description is required" | ok |
| `test_description_checked_before_amount` | With a blank description and a bad amount, the description message appears first | ok |
| `test_setter_validates_later_changes` | `e.amount = -1` is rejected and the old value stays | ok |
| `test_id_is_read_only` | `expense_id` cannot be changed | ok |
| `test_parse_amount_invalid` | Blank, `abc`, `0`, `-5`, `nan`, `inf`, `0.004` are rejected with the right message | ok |
| `test_create_and_read` / `test_update` / `test_delete` | CRUD on the database | ok |
| `test_update_missing_expense` / `test_delete_missing_expense` | A non-existent id raises `ValueError` | ok |
| `test_search_and_filter` | Search text and category filter work, alone and together | ok |
| `test_sql_injection_text_is_just_text` | Searching `'; DROP TABLE expenses; --` does not damage the table | ok |
| `test_check_constraint_blocks_bad_amount` | SQLite rejects an amount of −5 | ok |
| `test_foreign_key_blocks_unknown_category` | SQLite rejects an unknown `category_id` | ok |
| `test_failed_write_is_rolled_back` | After a failed insert, there is no open transaction and good data is intact | ok |
| `test_data_persists_after_reopening_file` | Expenses and budget are still there after closing and reopening the file | ok |
| `test_summary_example_from_test_case_EXP_002` | Total 100.00, per-category totals, remaining 400.00 | ok |
| `test_spending_equals_budget_is_zero_remaining` | Boundary: remaining is 0.0 | ok |
| `test_over_budget_gives_negative_remaining` | Remaining is −30.0 | ok |
| `test_csv_export` / `test_text_export_has_peso_and_totals` | Files are written with the correct content and ₱ amounts | ok |
| `test_polymorphism_same_call_different_result` | The same `export()` call creates a different file type for each exporter | ok |
| `test_export_to_bad_folder_raises_oserror` | Writing to a missing folder raises `OSError` | ok |
| `test_peso_formatting` | `85.5 → ₱85.50`, `1234.5 → ₱1,234.50`, `-30 → -₱30.00`, `0 → ₱0.00` | ok |

### 8.4 Debugging and Verification Investigation

**Question investigated:** Money values are stored as `REAL` (floating point). Could this cause the program to show a false "budget exceeded" warning?

**What was checked:** The same calculation was run in plain Python and in SQLite, with a budget of ₱0.30 and expenses of ₱0.10 and ₱0.20:

| Check | Result |
|---|---|
| `0.3 - (0.1 + 0.2)` in Python | `-5.551115123125783e-17` |
| SQLite `SUM(amount)` of 0.1 and 0.2 | `0.30000000000000004` |
| "Exceeded" if `remaining < 0` without rounding | **`True`** (a false warning) |
| After `round(..., 2)` | remaining `0.0`, exceeded = `False` |

**Evidence and conclusion:** The risk was real: without rounding, spending exactly equal to the budget could display "WARNING: You have exceeded your budget!" because of a tiny floating-point error. The program therefore rounds in `total_spent()`, `totals_by_category()`, `remaining_balance()`, and `refresh_summary()`:

```python
def total_spent(self):
    total = self.conn.execute("SELECT COALESCE(SUM(amount), 0) FROM expenses").fetchone()[0]
    return round(total, 2)
```

**Second check:** An amount such as `0.004` rounds to `0.00`. If it reached SQLite, the `CHECK (amount > 0)` rule would fail (`CHECK constraint failed: amount > 0`). `parse_amount()` therefore rounds to two decimals **before** checking `> 0`, and rejects it with "Amount must be greater than zero".

**Retest after the fix:** The unit test `test_decimal_amounts_do_not_cause_false_overspending` (budget 0.30, expenses 0.10 and 0.20, remaining must be 0.0) and the `0.004` case in `test_parse_amount_invalid` were run again together with all other tests: `Ran 36 tests ... OK`.

> *If you find a real bug while running the GUI, describe it here instead (or in addition): what you did, what happened, what you changed, and how you retested.*

## 9. Conclusion and Limitations

**Achieved objectives:** SpendWise lets the user record, view, search, filter, edit, and delete expenses through a PyQt6 interface backed by an SQLite database, shows totals and the remaining balance in pesos (₱), warns when the budget is exceeded, validates input with clear messages, keeps data between runs, and exports to CSV or text files. OOP is used through the `Expense` class (encapsulation), the `Exporter` classes (inheritance and polymorphism), and the PyQt window classes (inheritance).

**Limitations**

- There is only one budget (not per category or per month) and no user accounts.
- Amounts are stored as `REAL`, so the program rounds to two decimals; integer centavos would be more exact.
- The summary covers all saved expenses, not a selected period.
- There is no import feature and no undo for a deleted expense.
- The whole program is in one file for simplicity; a larger version could be split into modules.

**Possible future enhancements (not yet implemented):** per-category budgets, monthly reports, charts, and importing from a CSV file.

## 10. References

- Python Software Foundation. *Python 3 documentation* (`sqlite3`, `csv`, `unittest`). https://docs.python.org/3/
- Riverbank Computing. *PyQt6 documentation*. https://www.riverbankcomputing.com/static/Docs/PyQt6/
- Qt Company. *Qt for Python / Qt documentation* (widgets, signals and slots). https://doc.qt.io/
- SQLite. *SQLite documentation* (foreign keys, `CHECK` constraints). https://www.sqlite.org/docs.html
- AI assistance: Claude (Anthropic) helped draft the program code, the automated tests, and the structure of this document. 

---

## Appendix: Complete Source Code (`SpendWise.py`)

```python
"""
SpendWise - Personal Expense Tracker
------------------------------------
Combines three topics:
  * OOP     - classes: Expense, Database, Exporter (+ CsvExporter, TextExporter)
  * SQLite  - the file spendwise.db stores the budget, categories and expenses
  * PyQt6   - the windows, buttons, tables and message boxes

Run it with:   python SpendWise.py
"""
import csv
import math
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import Qt, QDate
from PyQt6.QtWidgets import (
    QAbstractItemView, QApplication, QComboBox, QDateEdit, QDialog,
    QFileDialog, QFormLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QMainWindow, QMessageBox, QPushButton, QStackedWidget, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

# ---------------------------------------------------------------------------
# 1. Constants and small helper functions
# ---------------------------------------------------------------------------
DB_FILE = Path(__file__).with_name("spendwise.db")   # database sits next to this file
DATE_FORMAT = "%Y-%m-%d"                             # Python date format
QT_DATE_FORMAT = "yyyy-MM-dd"                        # same format, written the Qt way
PESO = "\u20b1"                                      # the peso sign
# Tuple: the categories are fixed, so they should not change while the program runs
CATEGORIES = ("Food", "Transportation", "School Supplies", "Entertainment", "Others")


def peso(amount):
    """Format a number as money: 1234.5 -> ₱1,234.50 (negative: -₱30.00)."""
    sign = "-" if amount < 0 else ""
    return f"{sign}{PESO}{abs(amount):,.2f}"


def parse_amount(value, label="Amount"):
    """Turn text (or a number) into a valid positive amount with 2 decimals.
    Raises ValueError with a clear message if the value is not acceptable."""
    if isinstance(value, str):
        cleaned = value.replace(PESO, "").replace(",", "").strip()
        if not cleaned:
            raise ValueError(f"{label} is required")
    else:
        cleaned = value
    try:
        number = float(cleaned)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a number")
    if not math.isfinite(number):            # rejects nan and inf
        raise ValueError(f"{label} must be greater than zero")
    number = round(number, 2)
    if number <= 0:
        raise ValueError(f"{label} must be greater than zero")
    return number


# ---------------------------------------------------------------------------
# 2. OOP classes (the "model" - no PyQt here)
# ---------------------------------------------------------------------------
class Expense:
    """One expense record. The data is private (__name) and every change goes
    through a property setter, so an invalid expense can never be created."""

    def __init__(self, description, amount, category, expense_date, expense_id=None):
        self.__expense_id = expense_id
        self.description = description      # these lines call the setters below,
        self.amount = amount                # so each value is validated
        self.category = category
        self.expense_date = expense_date

    @property
    def expense_id(self):
        return self.__expense_id

    @property
    def description(self):
        return self.__description

    @description.setter
    def description(self, value):
        value = str(value).strip()
        if not value:
            raise ValueError("Description is required")
        self.__description = value

    @property
    def amount(self):
        return self.__amount

    @amount.setter
    def amount(self, value):
        self.__amount = parse_amount(value)

    @property
    def category(self):
        return self.__category

    @category.setter
    def category(self, value):
        if value not in CATEGORIES:
            raise ValueError(f"Unknown category: {value}")
        self.__category = value

    @property
    def expense_date(self):
        return self.__expense_date

    @expense_date.setter
    def expense_date(self, value):
        try:
            parsed = datetime.strptime(str(value).strip(), DATE_FORMAT)
        except ValueError:
            raise ValueError("Date must be in YYYY-MM-DD format")
        self.__expense_date = parsed.strftime(DATE_FORMAT)

    def __str__(self):
        return (f"{self.expense_date} | {self.category} | "
                f"{self.description} | {peso(self.amount)}")


class Database:
    """All SQLite work (create tables, CRUD, totals) lives in this class."""

    def __init__(self, path=DB_FILE):
        self.conn = sqlite3.connect(str(path))          # opens (or creates) the file
        self.conn.execute("PRAGMA foreign_keys = ON")   # make SQLite enforce foreign keys
        self._create_tables()

    def _create_tables(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS categories (
                category_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL UNIQUE
            );
            CREATE TABLE IF NOT EXISTS expenses (
                expense_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                description  TEXT NOT NULL,
                amount       REAL NOT NULL CHECK (amount > 0),
                category_id  INTEGER NOT NULL,
                expense_date TEXT NOT NULL,
                FOREIGN KEY (category_id) REFERENCES categories (category_id)
            );
            CREATE TABLE IF NOT EXISTS budget (
                budget_id INTEGER PRIMARY KEY CHECK (budget_id = 1),
                amount    REAL NOT NULL CHECK (amount > 0)
            );
        """)
        self.conn.executemany("INSERT OR IGNORE INTO categories (name) VALUES (?)",
                              [(name,) for name in CATEGORIES])
        self.conn.commit()

    def _write(self, sql, params=()):
        """Run an INSERT/UPDATE/DELETE: commit if it works, rollback if it fails."""
        try:
            cursor = self.conn.execute(sql, params)
            self.conn.commit()
            return cursor
        except sqlite3.Error:
            self.conn.rollback()
            raise

    # ----- CREATE -----
    def add_expense(self, expense):
        cursor = self._write(
            "INSERT INTO expenses (description, amount, category_id, expense_date) "
            "VALUES (?, ?, (SELECT category_id FROM categories WHERE name = ?), ?)",
            (expense.description, expense.amount, expense.category, expense.expense_date))
        return cursor.lastrowid

    # ----- READ -----
    _SELECT = ("SELECT e.expense_id, e.description, e.amount, c.name, e.expense_date "
               "FROM expenses e JOIN categories c ON c.category_id = e.category_id ")

    @staticmethod
    def _to_expense(row):
        expense_id, description, amount, category, expense_date = row
        return Expense(description, amount, category, expense_date, expense_id)

    def get_expenses(self, search="", category="All"):
        rows = self.conn.execute(
            self._SELECT +
            "WHERE e.description LIKE ? AND (? = 'All' OR c.name = ?) "
            "ORDER BY e.expense_date DESC, e.expense_id DESC",
            (f"%{search.strip()}%", category, category)).fetchall()
        return [self._to_expense(row) for row in rows]

    def get_expense(self, expense_id):
        row = self.conn.execute(self._SELECT + "WHERE e.expense_id = ?",
                                (expense_id,)).fetchone()
        return self._to_expense(row) if row else None

    # ----- UPDATE -----
    def update_expense(self, expense):
        cursor = self._write(
            "UPDATE expenses SET description = ?, amount = ?, expense_date = ?, "
            "category_id = (SELECT category_id FROM categories WHERE name = ?) "
            "WHERE expense_id = ?",
            (expense.description, expense.amount, expense.expense_date,
             expense.category, expense.expense_id))
        if cursor.rowcount == 0:
            raise ValueError("Expense not found")

    # ----- DELETE -----
    def delete_expense(self, expense_id):
        cursor = self._write("DELETE FROM expenses WHERE expense_id = ?", (expense_id,))
        if cursor.rowcount == 0:
            raise ValueError("Expense not found")

    # ----- Budget and totals -----
    def get_budget(self):
        row = self.conn.execute("SELECT amount FROM budget WHERE budget_id = 1").fetchone()
        return row[0] if row else 0.0

    def set_budget(self, amount):
        amount = parse_amount(amount, "Budget")
        self._write("INSERT OR REPLACE INTO budget (budget_id, amount) VALUES (1, ?)",
                    (amount,))

    def total_spent(self):
        total = self.conn.execute("SELECT COALESCE(SUM(amount), 0) FROM expenses").fetchone()[0]
        return round(total, 2)

    def totals_by_category(self):
        rows = self.conn.execute(
            "SELECT c.name, SUM(e.amount) FROM expenses e "
            "JOIN categories c ON c.category_id = e.category_id "
            "GROUP BY c.name ORDER BY c.name").fetchall()
        return [(name, round(total, 2)) for name, total in rows]

    def remaining_balance(self):
        return round(self.get_budget() - self.total_spent(), 2)

    def close(self):
        self.conn.close()


class Exporter:
    """Base class: saves expenses to a file. Each subclass chooses the format."""
    extension = ""

    def export(self, path, expenses, budget):
        raise NotImplementedError("Subclasses must write their own export()")


class CsvExporter(Exporter):
    extension = ".csv"

    def export(self, path, expenses, budget):
        # utf-8-sig lets Excel read the file correctly
        with open(path, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            writer.writerow(["Date", "Category", "Description", "Amount (PHP)"])
            for expense in expenses:
                writer.writerow([expense.expense_date, expense.category,
                                 expense.description, f"{expense.amount:.2f}"])


class TextExporter(Exporter):
    extension = ".txt"

    def export(self, path, expenses, budget):
        total = round(sum(expense.amount for expense in expenses), 2)
        with open(path, "w", encoding="utf-8") as file:
            file.write("SpendWise Expense Report\n")
            file.write("========================\n")
            for expense in expenses:
                file.write(str(expense) + "\n")
            file.write("------------------------\n")
            file.write(f"Budget:       {peso(budget)}\n")
            file.write(f"Total spent:  {peso(total)}\n")
            file.write(f"Remaining:    {peso(round(budget - total, 2))}\n")


def choose_exporter(path):
    """Pick the exporter that matches the file extension (default: CSV)."""
    suffix = Path(path).suffix.lower()
    for exporter in (CsvExporter(), TextExporter()):
        if exporter.extension == suffix:
            return exporter, path
    return CsvExporter(), path + ".csv"


# ---------------------------------------------------------------------------
# 3. PyQt6 GUI (the "view" and "controller")
# ---------------------------------------------------------------------------
def make_table(headers):
    """Create a read-only table whose rows can be selected."""
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.verticalHeader().setVisible(False)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    return table


def make_item(text, align_right=False, data=None):
    """Create one table cell; 'data' secretly stores the expense id."""
    item = QTableWidgetItem(text)
    if align_right:
        item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    if data is not None:
        item.setData(Qt.ItemDataRole.UserRole, data)
    return item


class ExpenseDialog(QDialog):
    """Pop-up form used for both 'Add New Expense' and 'Edit Expense'."""

    def __init__(self, parent=None, expense=None):
        super().__init__(parent)
        self.expense = None                                   # filled when Save succeeds
        self._editing_id = expense.expense_id if expense else None
        self.setWindowTitle("Edit Expense" if expense else "Add New Expense")
        self.setMinimumWidth(380)

        self.description_edit = QLineEdit()
        self.description_edit.setPlaceholderText("e.g. Lunch")
        self.amount_edit = QLineEdit()
        self.amount_edit.setPlaceholderText("e.g. 85.50")
        self.category_combo = QComboBox()
        self.category_combo.addItems(CATEGORIES)
        self.date_edit = QDateEdit()
        self.date_edit.setDisplayFormat(QT_DATE_FORMAT)
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDate(QDate.currentDate())           # default: today
        self.error_label = QLabel("")
        self.error_label.setStyleSheet("color: #b00020; font-weight: bold;")
        self.error_label.setWordWrap(True)

        if expense:                                           # editing: show current values
            self.description_edit.setText(expense.description)
            self.amount_edit.setText(f"{expense.amount:.2f}")
            self.category_combo.setCurrentText(expense.category)
            self.date_edit.setDate(QDate.fromString(expense.expense_date, QT_DATE_FORMAT))

        self.save_button = QPushButton("Save Expense")
        self.save_button.setDefault(True)
        self.cancel_button = QPushButton("Cancel")
        self.save_button.clicked.connect(self.on_save)        # signal -> slot
        self.cancel_button.clicked.connect(self.reject)

        form = QFormLayout()
        form.addRow("Description:", self.description_edit)
        form.addRow(f"Amount ({PESO}):", self.amount_edit)
        form.addRow("Category:", self.category_combo)
        form.addRow("Date:", self.date_edit)
        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(self.cancel_button)
        buttons.addWidget(self.save_button)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.error_label)
        layout.addLayout(buttons)

    def on_save(self):
        """Build an Expense from the form. Its setters validate every field;
        if one fails, show the message and keep the dialog open."""
        try:
            self.expense = Expense(
                self.description_edit.text(),
                self.amount_edit.text(),
                self.category_combo.currentText(),
                self.date_edit.date().toString(QT_DATE_FORMAT),
                self._editing_id)
        except ValueError as error:
            self.error_label.setText(str(error))
            return
        self.accept()


class SpendWiseWindow(QMainWindow):
    """Main window with two pages: Expenses and Summary."""

    def __init__(self, db):
        super().__init__()
        self.db = db
        self.setWindowTitle("SpendWise - Personal Expense Tracker")
        self.resize(900, 600)
        self.setStyleSheet("QPushButton:checked { background-color: #2e7d32; color: white; }")

        # ----- navigation bar -----
        self.expenses_button = QPushButton("Expenses")
        self.summary_button = QPushButton("Summary")
        nav = QHBoxLayout()
        for index, button in enumerate((self.expenses_button, self.summary_button)):
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, i=index: self.show_page(i))
            nav.addWidget(button)
        nav.addStretch()

        # ----- pages -----
        self.pages = QStackedWidget()
        self.pages.addWidget(self.build_expenses_page())
        self.pages.addWidget(self.build_summary_page())

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.addLayout(nav)
        layout.addWidget(self.pages)
        self.setCentralWidget(central)

        self.show_page(0)

    # ----- building the Expenses page -----
    def build_expenses_page(self):
        page = QWidget()
        self.add_button = QPushButton("Add New Expense")
        self.add_button.clicked.connect(self.on_add_clicked)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search description...")
        self.search_edit.textChanged.connect(self.refresh_table)
        self.filter_combo = QComboBox()
        self.filter_combo.addItem("All")
        self.filter_combo.addItems(CATEGORIES)
        self.filter_combo.currentIndexChanged.connect(self.refresh_table)
        self.export_button = QPushButton("Export to File")
        self.export_button.clicked.connect(self.on_export_clicked)

        top = QHBoxLayout()
        top.addWidget(self.add_button)
        top.addWidget(self.search_edit)
        top.addWidget(QLabel("Category:"))
        top.addWidget(self.filter_combo)
        top.addWidget(self.export_button)

        self.table = make_table(["Date", "Category", "Description", f"Amount ({PESO})"])

        self.edit_button = QPushButton("Edit Selected")
        self.edit_button.clicked.connect(self.on_edit_clicked)
        self.delete_button = QPushButton("Delete Selected")
        self.delete_button.clicked.connect(self.on_delete_clicked)
        bottom = QHBoxLayout()
        bottom.addStretch()
        bottom.addWidget(self.edit_button)
        bottom.addWidget(self.delete_button)

        layout = QVBoxLayout(page)
        layout.addLayout(top)
        layout.addWidget(self.table)
        layout.addLayout(bottom)
        return page

    # ----- building the Summary page -----
    def build_summary_page(self):
        page = QWidget()
        self.budget_value = QLabel()
        self.spent_value = QLabel()
        self.remaining_value = QLabel()
        for label in (self.budget_value, self.spent_value, self.remaining_value):
            label.setStyleSheet("font-size: 18px; font-weight: bold;")
        self.warning_label = QLabel("")
        self.category_table = make_table(["Category", f"Total spent ({PESO})"])

        self.budget_edit = QLineEdit()
        self.budget_edit.setPlaceholderText(f"Enter budget ({PESO})")
        self.set_budget_button = QPushButton("Set Budget")
        self.set_budget_button.clicked.connect(self.on_set_budget_clicked)
        self.budget_error_label = QLabel("")
        self.budget_error_label.setStyleSheet("color: #b00020; font-weight: bold;")

        form = QFormLayout()
        form.addRow("Budget:", self.budget_value)
        form.addRow("Total spent:", self.spent_value)
        form.addRow("Remaining balance:", self.remaining_value)
        budget_row = QHBoxLayout()
        budget_row.addWidget(self.budget_edit)
        budget_row.addWidget(self.set_budget_button)

        layout = QVBoxLayout(page)
        layout.addLayout(form)
        layout.addWidget(self.warning_label)
        layout.addWidget(QLabel("Spending per category:"))
        layout.addWidget(self.category_table)
        layout.addLayout(budget_row)
        layout.addWidget(self.budget_error_label)
        return page

    # ----- helpers -----
    def show_page(self, index):
        self.pages.setCurrentIndex(index)
        self.expenses_button.setChecked(index == 0)
        self.summary_button.setChecked(index == 1)
        if index == 0:
            self.refresh_table()
        else:
            self.refresh_summary()

    def show_message(self, text):
        self.statusBar().showMessage(text, 6000)

    def show_error(self, text):
        QMessageBox.critical(self, "SpendWise", text)

    def selected_expense_id(self):
        """Return the id of the selected table row, or None if nothing is selected."""
        items = self.table.selectedItems()
        if not items:
            return None
        return self.table.item(items[0].row(), 0).data(Qt.ItemDataRole.UserRole)

    # ----- refreshing what the user sees -----
    def refresh_table(self, *_):
        try:
            expenses = self.db.get_expenses(self.search_edit.text(),
                                            self.filter_combo.currentText())
        except sqlite3.Error as error:
            self.show_error(f"Could not read the database: {error}")
            return
        self.table.setRowCount(len(expenses))
        for row, expense in enumerate(expenses):
            self.table.setItem(row, 0, make_item(expense.expense_date, data=expense.expense_id))
            self.table.setItem(row, 1, make_item(expense.category))
            self.table.setItem(row, 2, make_item(expense.description))
            self.table.setItem(row, 3, make_item(peso(expense.amount), align_right=True))

    def refresh_summary(self):
        try:
            budget = self.db.get_budget()
            spent = self.db.total_spent()
            remaining = round(budget - spent, 2)
            totals = self.db.totals_by_category()
        except sqlite3.Error as error:
            self.show_error(f"Could not read the database: {error}")
            return
        self.budget_value.setText(peso(budget))
        self.spent_value.setText(peso(spent))
        self.remaining_value.setText(peso(remaining))
        if budget <= 0:
            self.warning_label.setText("No budget set yet. Enter your budget below.")
            self.warning_label.setStyleSheet("color: #555555;")
        elif remaining < 0:
            self.warning_label.setText("WARNING: You have exceeded your budget!")
            self.warning_label.setStyleSheet("color: #b00020; font-weight: bold; font-size: 16px;")
        else:
            self.warning_label.setText("")
        self.category_table.setRowCount(len(totals))
        for row, (name, total) in enumerate(totals):
            self.category_table.setItem(row, 0, make_item(name))
            self.category_table.setItem(row, 1, make_item(peso(total), align_right=True))

    # ----- event handlers (slots) -----
    def on_add_clicked(self):
        dialog = ExpenseDialog(self)
        if dialog.exec():                     # exec() returns 1 if Saved, 0 if Cancelled
            try:
                self.db.add_expense(dialog.expense)
            except sqlite3.Error as error:
                self.show_error(f"Could not save the expense: {error}")
                return
            self.refresh_table()
            self.show_message("Expense recorded.")

    def on_edit_clicked(self):
        expense_id = self.selected_expense_id()
        if expense_id is None:
            QMessageBox.information(self, "SpendWise", "Please select an expense first.")
            return
        dialog = ExpenseDialog(self, self.db.get_expense(expense_id))
        if dialog.exec():                     # exec() returns 1 if Saved, 0 if Cancelled
            try:
                self.db.update_expense(dialog.expense)
            except (sqlite3.Error, ValueError) as error:
                self.show_error(f"Could not update the expense: {error}")
                return
            self.refresh_table()
            self.show_message("Expense updated.")

    def on_delete_clicked(self):
        expense_id = self.selected_expense_id()
        if expense_id is None:
            QMessageBox.information(self, "SpendWise", "Please select an expense first.")
            return
        answer = QMessageBox.question(
            self, "Delete Expense", "Delete the selected expense?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.db.delete_expense(expense_id)
        except (sqlite3.Error, ValueError) as error:
            self.show_error(f"Could not delete the expense: {error}")
            return
        self.refresh_table()
        self.show_message("Expense deleted.")

    def on_set_budget_clicked(self):
        try:
            self.db.set_budget(self.budget_edit.text())
        except ValueError as error:                 # bad input
            self.budget_error_label.setText(str(error))
            return
        except sqlite3.Error as error:              # database problem
            self.show_error(f"Could not save the budget: {error}")
            return
        self.budget_error_label.setText("")
        self.budget_edit.clear()
        self.refresh_summary()
        self.show_message("Budget saved.")

    def on_export_clicked(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Expenses", "spendwise_export.csv",
            "CSV file (*.csv);;Text file (*.txt)")
        if not path:                                 # user pressed Cancel
            return
        exporter, path = choose_exporter(path)
        try:
            exporter.export(path, self.db.get_expenses(), self.db.get_budget())
        except OSError as error:
            QMessageBox.warning(self, "SpendWise", f"Could not write the file: {error}")
            return
        self.show_message(f"Exported to {path}")

    def closeEvent(self, event):
        self.db.close()                              # tidy up the database connection
        super().closeEvent(event)


# ---------------------------------------------------------------------------
# 4. Start the program
# ---------------------------------------------------------------------------
def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    try:
        db = Database()
    except sqlite3.Error as error:
        QMessageBox.critical(None, "SpendWise", f"Could not open the database: {error}")
        sys.exit(1)
    window = SpendWiseWindow(db)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
```

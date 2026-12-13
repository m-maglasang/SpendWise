# CS 26 Exam 2 – Technical Documentation

## SpendWise: Personal Expense Tracker

**Student:** Maiezha Carelle Maglasang
**Course:** CS 26 – Software Development Fundamentals
**Program type:** Console-based Python application, single file (`expense_tracker.py`), Python 3.8 or higher

---

## A. Program Title and Overview

SpendWise is a console-based Python program that lets a user record daily expenses, organize them by category (Food, Transportation, School Supplies, Entertainment, Others), and compare total spending against a budget the user sets. Records are saved to a JSON file so they remain available the next time the program runs. The main purpose of the program is to help users see where their money goes and avoid overspending. By turning a list of expenses into totals, a remaining balance, and a warning message, it supports better everyday money decisions.

## B. Problem Description

Many students do not keep track of small daily expenses. They rely on memory or scattered notes, so they often run out of money before the end of the week or month without knowing which spending caused it. Adding expenses by hand is slow and error-prone, and it is hard to notice when one category is taking too much of the budget.

SpendWise gives the user one place to record expenses. It automatically computes totals, summarizes spending per category, and warns when the budget is exceeded. This removes manual computation and makes overspending visible early.

### Input: 
Budget amount, Description, amount, category, date of each expense, Menu choice (1–5), Saved data file (`expenses.json`)
### Processing: 
Validate that the budget is a number greater than zero, Validate each field, then store the expense as a dictionary in a list, Compute total spending and total per category, Subtract total spending from the budget, Save to and load from a JSON file

### Output:
Confirmation messages and error messages, List of all recorded expenses, Total spent and per-category summary, Remaining balance and over-budget warning, Saved `expenses.json` file


## C. Program Objectives

1. Allow the user to enter and store multiple expenses, each with a description, amount, category, and date.
2. Calculate the total amount spent by adding the amounts of all recorded expenses.
3. Compute and display the total spending per category.
4. Calculate the remaining balance (budget minus total spending) and display a warning when spending exceeds the budget.
5. Save expenses to a file and reload them on the next run, while rejecting invalid input such as negative, non-numeric, or malformed values.

## D. Program Requirements and Features

**Implemented features**

The sample design supports a feature of the following:
-Set and change a budget.
- Add an expense with validation of description, amount, category, and date.
- View all expenses in a numbered list.
- View a summary: total spent, total per category, remaining balance, and an over-budget warning.
- Save records to `expenses.json` and load them at startup.
- Handle invalid numbers, invalid menu choices, a missing data file, and a corrupted data file.

**Assumptions**

- Amounts are in a single currency and are entered as plain numbers (for example `85.50`).
- Dates are entered in `YYYY-MM-DD` format.
- The budget is one overall amount, not one per category.

**Limitations**

- Expenses cannot yet be edited or deleted.
- Data is saved only when the user chooses "Save and exit" (option 5). Closing the program any other way loses unsaved entries.
- If `expenses.json` is corrupted, the program starts with empty records and the corrupted file will be overwritten on the next save.
- The summary covers all recorded expenses, not a specific week or month.
- The whole program is in one file, so it has no separate modules.

**Planned enhancements (not yet implemented)**

- Edit and delete expenses.
- Filter the summary by date range (weekly or monthly).
- Split the program into separate modules (calculations, file handling, menu).

## E. Program Structure and Modules

```text
expense_tracker/
├── expense_tracker.py   # The whole program
└── expenses.json        # Created when the user saves; stores budget and expenses
```

| File | Purpose |
|---|---|
| `expense_tracker.py` | Contains all the code: calculations, file handling, and the console menu. |
| `expenses.json` | Data file created by the program when the user chooses "Save and exit". |

Inside `expense_tracker.py`, the functions are grouped into three labeled sections so the single file stays organized:

1. **Calculations** – `add_expense`, `total_spent`, `totals_by_category`, `remaining_balance`. These do not use `input()` or `print()`.
2. **File handling** – `save_data`, `load_data`.
3. **User interface** – `read_number`, `set_budget`, `choose_category`, `add_expense_menu`, `view_expenses`, `show_summary`, `main`.

**Use of imported modules:** Because the program is one file, it does not import any of its own modules. It does import three modules from Python's standard library and uses them in specific places:

```python
import json                      # used in save_data() and load_data()
import math                      # used in add_expense() with math.isfinite()
from datetime import datetime    # used to check dates and to get today's date
```

The last lines of the file use a guard so the functions can be imported into another script for testing without starting the menu:

```python
if __name__ == "__main__":
    main()
```

## F. Data Structures

### List
A list holds all expense records, because expenses are added over time and the number is not fixed.

```python
expenses = []
expenses.append({"description": "Lunch", "amount": 85.5,
                 "category": "Food", "date": "2026-11-10"})
```

### Dictionary
Each expense is a dictionary, and the program also uses a dictionary to hold per-category totals. Named keys such as `item["amount"]` are clearer than numeric positions.

```python
totals = {}
for item in expenses:
    totals[item["category"]] = totals.get(item["category"], 0) + item["amount"]
# Example result: {'Food': 185.5, 'Transportation': 14.5}
```

### Tuple
A tuple holds the allowed categories. It is appropriate because the category names are fixed and should not be changed while the program runs.

```python
CATEGORIES = ("Food", "Transportation", "School Supplies", "Entertainment", "Others")
if category not in CATEGORIES:
    raise ValueError(f"Unknown category: {category}")
```

A tuple also appears as a return value: `load_data()` returns `(budget, expenses)`, a pair of values returned together.

## G. Functions

| Function | Parameters | Returns | Purpose |
|---|---|---|---|
| `add_expense` | `expenses, description, amount, category, date` | `None` | Validates the fields and appends a new expense dictionary |
| `total_spent` | `expenses` | number | Adds up all expense amounts |
| `totals_by_category` | `expenses` | `dict` | Returns total spending for each category |
| `remaining_balance` | `budget, expenses` | number | Returns budget minus total spent |
| `save_data` | `budget, expenses, filename` | `None` | Writes data to a JSON file |
| `load_data` | `filename` | `tuple` | Returns `(budget, expenses)` from the file |
| `read_number` | `prompt` | `float` | Keeps asking until the user enters a valid number |
| `set_budget` | none | `float` | Asks for a budget greater than zero |
| `choose_category` | none | `str` | Shows the category list and returns the chosen one |
| `add_expense_menu` | `expenses` | `None` | Asks for the expense details and calls `add_expense` |
| `view_expenses` | `expenses` | `None` | Prints all expenses as a numbered list |
| `show_summary` | `budget, expenses` | `None` | Prints totals, remaining balance, and the warning |
| `main` | none | `None` | Loads data and runs the menu loop |

**Excerpt 1: remaining balance and the over-budget warning**

```python
def total_spent(expenses):
    return sum(item["amount"] for item in expenses)

def remaining_balance(budget, expenses):
    return budget - total_spent(expenses)

# inside show_summary():
remaining = remaining_balance(budget, expenses)
print(f"Remaining: {remaining:.2f}")
if remaining < 0:
    print("WARNING: You have exceeded your budget!")
```

`total_spent()` loops through the list and adds each dictionary's `"amount"` value. `remaining_balance()` reuses it, so the total is calculated in only one place. The warning uses `remaining < 0`, so spending exactly equal to the budget (remaining of zero) does not trigger a warning.

**Excerpt 2: validating and adding an expense**

```python
def add_expense(expenses, description, amount, category, date):
    description = description.strip()
    if not description:
        raise ValueError("Description is required")
    if not math.isfinite(amount) or amount <= 0:
        raise ValueError("Amount must be a finite number greater than zero")
    if category not in CATEGORIES:
        raise ValueError(f"Unknown category: {category}")
    try:
        datetime.strptime(date, DATE_FORMAT)
    except ValueError:
        raise ValueError("Date must be in YYYY-MM-DD format")
    expenses.append({"description": description, "amount": amount,
                     "category": category, "date": date})
```

The function checks every field before changing the list, so an invalid expense is never stored. It raises `ValueError` with a specific message, and the calling code in `add_expense_menu()` decides how to show the message to the user.

## H. File Handling

| Item | Detail |
|---|---|
| File name | `expenses.json` |
| Format | JSON text (Python's standard `json` module) |
| Write mode | `"w"` in `save_data()`; creates or replaces the file |
| Read mode | `"r"` in `load_data()` |
| Encoding | UTF-8 |

```python
def save_data(budget, expenses, filename=DATA_FILE):
    with open(filename, "w", encoding="utf-8") as file:
        json.dump({"budget": budget, "expenses": expenses}, file, indent=2)

def load_data(filename=DATA_FILE):
    try:
        with open(filename, "r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        return 0.0, []
    except json.JSONDecodeError:
        raise ValueError("Data file is corrupted (not valid JSON)")
    if (not isinstance(data, dict) or "budget" not in data
            or not isinstance(data.get("expenses"), list)):
        raise ValueError("Data file has an unexpected structure")
    return data["budget"], data["expenses"]
```

**Role of `with open(...)`:** The `with` statement closes the file automatically, even if an error happens while reading or writing.

**Absent file:** `load_data()` catches `FileNotFoundError` and returns `(0.0, [])`, so a first-time user starts with no records and is asked for a budget.

**Malformed file:** Invalid JSON, or JSON with the wrong structure, raises a `ValueError`. `main()` catches it, tells the user, and starts with empty records instead of crashing.

**Persistence:** Records persist between runs when the user saves with menu option 5.

## I. Error Handling

**Expected input-validation errors** (caused by the user or the data file):

| Error | Where handled | Response |
|---|---|---|
| Non-numeric amount or budget (`float("abc")`) | `read_number()` | Prints "Invalid number" and asks again |
| Invalid expense field (zero or negative amount, blank description, unknown category, wrong date format) | `add_expense_menu()` catches the `ValueError` from `add_expense()` | Prints "Could not add expense: ..." and returns to the menu |
| Missing data file | `load_data()` | Returns empty data |
| Corrupted data file | `main()` catches the `ValueError` from `load_data()` | Prints a message and starts with empty records |
| Invalid menu choice | `main()` `else` branch | Prints "Invalid menu choice." |

```python
try:
    add_expense(expenses, description, amount, category, date)
    print("Expense recorded.")
except ValueError as error:
    print("Could not add expense:", error)
```

**Unexpected programming errors:** The program catches only specific exceptions (`ValueError`, `FileNotFoundError`, `json.JSONDecodeError`). It does not use a bare `except:`, because that would hide real bugs such as a typo in a variable name. If an unexpected error occurs, Python shows the traceback so the problem can be found and fixed.

## J. Testing, Debugging, and Results

**How testing was done:** The functions in T01–T09 and T11–T12 were tested by importing them into a short test script (possible because of the `if __name__ == "__main__"` guard) and printing what each call returned or raised. The menu behavior (T05 and T06 summaries, T10, T13, T14) was tested by running `expense_tracker.py` and typing the inputs.

| Test ID | Scenario | Input | Expected result | Actual result | Status |
|---|---|---|---|---|---|
| T01 | Normal: add a valid expense | `"Lunch", 85.5, "Food", "2026-11-10"` | Expense added to the list | Added; list held one dictionary with the correct fields | Pass |
| T02 | Normal: totals | Lunch 85.5 (Food), Jeepney 14.5 (Transportation), Dinner 100 (Food) | Total 200.0; Food 185.5; Transportation 14.5 | Total `200.0`; `{'Food': 185.5, 'Transportation': 14.5}` | Pass |
| T03 | Boundary: amount of zero | `0` | `ValueError` | `ValueError: Amount must be a finite number greater than zero` | Pass |
| T04 | Invalid: negative amount | `-5` | `ValueError` | `ValueError: Amount must be a finite number greater than zero` | Pass |
| T05 | Boundary: spending equals budget | Budget `100`, one expense of `100` (menu summary) | Remaining 0.00, no warning | Summary showed `Remaining: 0.00` and no warning; function check with budget `200.0` and spent `200.0` returned `0.0` | Pass |
| T06 | Over budget | Budget `50`, one expense of `80` (menu summary) | Remaining -30.00 and a warning | `Remaining: -30.00` and `WARNING: You have exceeded your budget!`; function check with budget `150.0` and spent `200.0` returned `-50.0` | Pass |
| T07 | Invalid date format | `"13-11-2026"` | `ValueError` | `ValueError: Date must be in YYYY-MM-DD format` | Pass |
| T08 | Invalid category | `"Games"` | `ValueError` | `ValueError: Unknown category: Games` | Pass |
| T09 | Blank description | `"   "` | `ValueError` | `ValueError: Description is required` | Pass |
| T10 | Non-numeric amount in the menu | Amount typed as `abc`, then `85.5` | Message, then asks again | Printed "Invalid number. Please try again." and prompted for the amount again; the expense was then recorded | Pass |
| T11 | Amount is `nan` / `inf` | `float("nan")`, `float("inf")` | `ValueError` | `ValueError: Amount must be a finite number greater than zero` for both (after the fix below) | Pass |
| T12 | Missing data file | `load_data("nofile.json")` (file absent) | `(0.0, [])` | `(0.0, [])` | Pass |
| T13 | Corrupted data file | File containing `{broken` | Message, then program starts with empty records | "Problem loading saved data: Data file is corrupted (not valid JSON)", then "Starting with empty records." | Pass |
| T14 | Persistence between runs | Add expenses, choose option 5, run the program again, choose option 2 | Saved expenses appear | The saved Lunch and Jeepney expenses were listed after restarting, with no budget prompt | Pass |

### Debugging observation

**Defect found:** In the first version of the program, `add_expense()` only checked `if amount <= 0`. When I tested the amounts `float("nan")` and `float("inf")` (test T11), the function returned normally and accepted them as valid expenses.

**Cause:** Python can convert the text `"nan"` or `"inf"` into a float, so `float()` raised no error. The comparison `nan <= 0` is `False` (any comparison with `nan` is `False`), so the check passed. A `nan` amount would turn the total and the remaining balance into `nan`, and `inf` would make the total `inf`.

**Correction:** I imported the `math` module and changed the check to:

```python
if not math.isfinite(amount) or amount <= 0:
    raise ValueError("Amount must be a finite number greater than zero")
```

**Verification:** I reran the tests. T11 (`nan` and `inf`) now raises `ValueError`, and T03 and T04 still raise `ValueError`, so the fix did not break the zero and negative checks. I also typed `nan` as an amount in the menu, and the program printed "Could not add expense: Amount must be a finite number greater than zero".

## K. Conclusion

SpendWise lets a user record expenses, see totals per category, track the remaining budget, and receive a warning when the budget is exceeded. It uses a list, dictionaries, and a tuple to hold data, functions to organize the code, and a JSON file with specific exception handling to keep records safe between runs.

Its limitations are that expenses cannot be edited or deleted, data is saved only when the user chooses option 5, the summary covers all expenses rather than one period, and the whole program is in a single file. Possible improvements are adding edit/delete options and splitting the code into separate modules.

## L. References

- Python Software Foundation. *Python 3 documentation*. https://docs.python.org/3/ (`json`, `datetime`, `math` modules and exception handling).
- Course materials for CS 26 – Software Development Fundamentals, Exam 2 instructions and sample documentation.
- AI assistance: Claude (Anthropic) helped draft the program code and the structure of this document. I reviewed the code and test results and edited the explanations. *(Edit this line so it accurately describes your own use of assistance, following your institution's academic-integrity policy.)*

---

## Appendix: Complete Source Code (`expense_tracker.py`)

The complete program is shown below. Each part is explained in sections E to I above.

```python
"""SpendWise: Personal Expense Tracker (single-file console program)."""
import json
import math
from datetime import datetime

DATA_FILE = "expenses.json"
DATE_FORMAT = "%Y-%m-%d"
# Tuple: the allowed categories are fixed, so they should not change
CATEGORIES = ("Food", "Transportation", "School Supplies", "Entertainment", "Others")


# ---------- Calculations ----------
def add_expense(expenses, description, amount, category, date):
    """Check every field, then add the expense (a dictionary) to the list."""
    description = description.strip()
    if not description:
        raise ValueError("Description is required")
    if not math.isfinite(amount) or amount <= 0:
        raise ValueError("Amount must be a finite number greater than zero")
    if category not in CATEGORIES:
        raise ValueError(f"Unknown category: {category}")
    try:
        datetime.strptime(date, DATE_FORMAT)
    except ValueError:
        raise ValueError("Date must be in YYYY-MM-DD format")
    expenses.append({"description": description, "amount": amount,
                     "category": category, "date": date})


def total_spent(expenses):
    """Return the sum of all expense amounts."""
    return sum(item["amount"] for item in expenses)


def totals_by_category(expenses):
    """Return a dictionary of total spending per category."""
    totals = {}
    for item in expenses:
        totals[item["category"]] = totals.get(item["category"], 0) + item["amount"]
    return totals


def remaining_balance(budget, expenses):
    """Return budget minus total spent (a negative number means overspent)."""
    return budget - total_spent(expenses)


# ---------- File handling ----------
def save_data(budget, expenses, filename=DATA_FILE):
    """Write the budget and expenses to a JSON file."""
    with open(filename, "w", encoding="utf-8") as file:
        json.dump({"budget": budget, "expenses": expenses}, file, indent=2)


def load_data(filename=DATA_FILE):
    """Return (budget, expenses). A missing file gives (0.0, [])."""
    try:
        with open(filename, "r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        return 0.0, []
    except json.JSONDecodeError:
        raise ValueError("Data file is corrupted (not valid JSON)")
    if (not isinstance(data, dict) or "budget" not in data
            or not isinstance(data.get("expenses"), list)):
        raise ValueError("Data file has an unexpected structure")
    return data["budget"], data["expenses"]


# ---------- User interface ----------
def read_number(prompt):
    """Keep asking until the user types a valid number."""
    while True:
        try:
            return float(input(prompt))
        except ValueError:
            print("Invalid number. Please try again.")


def set_budget():
    """Ask for a budget greater than zero."""
    while True:
        budget = read_number("Enter your budget: ")
        if budget > 0:
            return budget
        print("Budget must be greater than zero.")


def choose_category():
    """Show the categories and return the one the user picks."""
    for number, name in enumerate(CATEGORIES, start=1):
        print(f"  {number}. {name}")
    while True:
        choice = input("Choose category number: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(CATEGORIES):
            return CATEGORIES[int(choice) - 1]
        print("Invalid choice.")


def add_expense_menu(expenses):
    """Ask for the expense details and try to add them."""
    description = input("Description: ")
    amount = read_number("Amount: ")
    category = choose_category()
    today = datetime.now().strftime(DATE_FORMAT)
    date = input(f"Date (YYYY-MM-DD) [{today}]: ").strip() or today
    try:
        add_expense(expenses, description, amount, category, date)
        print("Expense recorded.")
    except ValueError as error:
        print("Could not add expense:", error)


def view_expenses(expenses):
    """Print all expenses as a numbered list."""
    if not expenses:
        print("No expenses recorded yet.")
        return
    for number, item in enumerate(expenses, start=1):
        print(f"{number}. {item['date']} | {item['category']} | "
              f"{item['description']} | {item['amount']:.2f}")


def show_summary(budget, expenses):
    """Print totals, remaining balance, and an over-budget warning."""
    print(f"Budget: {budget:.2f}")
    print(f"Total spent: {total_spent(expenses):.2f}")
    for category, total in totals_by_category(expenses).items():
        print(f"  {category}: {total:.2f}")
    remaining = remaining_balance(budget, expenses)
    print(f"Remaining: {remaining:.2f}")
    if remaining < 0:
        print("WARNING: You have exceeded your budget!")


def main():
    try:
        budget, expenses = load_data()
    except ValueError as error:
        print("Problem loading saved data:", error)
        print("Starting with empty records.")
        budget, expenses = 0.0, []
    if budget <= 0:
        budget = set_budget()

    while True:
        print("\n=== SpendWise ===")
        print("1. Add expense\n2. View expenses\n3. Summary\n"
              "4. Change budget\n5. Save and exit")
        choice = input("Choose: ").strip()
        if choice == "1":
            add_expense_menu(expenses)
        elif choice == "2":
            view_expenses(expenses)
        elif choice == "3":
            show_summary(budget, expenses)
        elif choice == "4":
            budget = set_budget()
        elif choice == "5":
            save_data(budget, expenses)
            print("Data saved. Goodbye!")
            break
        else:
            print("Invalid menu choice.")


if __name__ == "__main__":
    main()
```

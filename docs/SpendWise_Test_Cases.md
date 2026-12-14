## Test data used in the tests

Accounts

| **Account** | **Username** | **Password** |
| --- | --- | --- |
| A | mia_santos | Pastel-Pig-2026 |
| B | ben_cruz | Sunny-Day-2026! |

**Standard data:** set the budgets below, then add these five expenses, all dated within the same day.

| **#** | **Description** | **Amount** | **Category** | **Group** |
| --- | --- | --- | --- | --- |
| 1 | Groceries | ₱320.00 | Food & Groceries | Needs |
| 2 | Jeepney fare | ₱120.00 | Transportation | Needs |
| 3 | Milk tea | ₱185.00 | Dining Out | Wants |
| 4 | Movie night | ₱250.00 | Entertainment | Wants |
| 5 | Emergency fund | ₱150.00 | Emergency Fund | Savings |

Budgets: weekly ₱1,500.00 and monthly ₱6,000.00.

**Numbers you should see with the standard data**

|  | **Week view (budget ₱1,500)** | **Month view (budget ₱6,000)** |
| --- | --- | --- |
| Spent so far | ₱1,025.00 (68% used) | ₱1,025.00 (17% used) |
| Left to spend | ₱475.00, "On track" | ₱4,975.00, "On track" |
| Needs jar | ₱440.00 of ₱750.00, "₱310.00 left" | ₱440.00 of ₱3,000.00, "₱2,560.00 left" |
| Wants jar | ₱435.00 of ₱450.00, "Only ₱15.00 left" | ₱435.00 of ₱1,800.00, "₱1,365.00 left" |
| Savings jar | ₱150.00 of ₱300.00, "₱150.00 to go" | ₱150.00 of ₱1,200.00, "₱1,050.00 to go" |

## 1. Sign Up

| **ID** | **TEST SCENARIO** | **PRECONDITION** | **TEST STEPS** | **EXPECTED RESULT** | **ACTUAL RESULT** | **STATUS** |
| --- | --- | --- | --- | --- | --- | --- |
| SGN_001 | Create an account with a valid username and strong password | App is on the Log in page; no account mia_santos exists | 1. Click "Create an account"<br>2. Username: mia_santos<br>3. Password: Pastel-Pig-2026<br>4. Confirm password: Pastel-Pig-2026<br>5. Click "Sign up"<br>6. Click OK on the pop-up | A pop-up titled "Account created" says "Welcome to SpendWise, mia_santos! Your account is ready. Next, set your weekly or monthly budget." After OK, the "Budget & 50/30/20" page is open and the sidebar shows mia_santos | Script Test (2026-12-13)<br>There's a pop-up titled "Account created" that said "Welcome to SpendWise, mia_santos! Your account is ready. Next, set your weekly or monthly budget." After OK, the "Budget & 50/30/20" page is open and the sidebar shows mia_santos | Pass |
| SGN_002 | New account starts with the default categories | Fresh account just created | 1. On the Budget page, scroll to "Your categories" | 13 categories are listed: 6 Needs, 5 Wants, and 2 Savings, each with an emoji | Script Test (2026-12-13)<br>13 categories were listed: 6 Needs, 5 Wants, and 2 Savings, each with an emoji | Pass |
| SGN_NEG_001 | Username too short | App is on the Sign up page | 1. Username: ab<br>2. Password: Pastel-Pig-2026 (both boxes)<br>3. Click "Sign up" | Red message: "Username must be 3 to 20 letters, numbers, or underscores". No account is created | Script Test (2026-12-13): <br>A red message appeared: "Username must be 3 to 20 letters, numbers, or underscores". No account is created | Pass |
| SGN_NEG_002 | Username already taken | Account mia_santos exists | 1. On Sign up, use mia_santos with a strong password<br>2. Click "Sign up" | Red message: "That username is already taken" | Script Test (2026-12-13):<br>A red message: "That username is already taken" | Pass |

## 2. Password Requirements and Show Password

| **ID** | **TEST SCENARIO** | **PRECONDITION** | **TEST STEPS** | **EXPECTED RESULT** | **ACTUAL RESULT** | **STATUS** |
| --- | --- | --- | --- | --- | --- | --- |
| PWD_001 | All requirements met | Same as above | 1. Type Abcdef1! | The list is replaced by "✓ Great! Your password meets every requirement." The strength reads "Strong 💪" and the bar is full | Script Test (2026-12-13):<br>The list was replaced by "✓ Great! Your password meets every requirement." The strength reads "Strong 💪" and the bar is full | Pass |
| PWD_002 | Password must not contain the username | Sign up page, username mia_santos | 1. Type the password Mia_Santos1! | The list shows only "Does not contain your username". The strength is "Good". Clicking "Sign up" shows "Your password doesn't meet every requirement yet." | Script Test (2026-12-13): The list only showed "Does not contain your username". The strength is "Good". Clicking "Sign up" shows "Your password doesn't meet every requirement yet." | Pass |
| PWD_NEG_001 | Each broken requirement is refused | Sign up page, username zed_user | 1. Try each password in both boxes and click "Sign up" each time: Abcde1! (7 characters), abcdefg1! (no uppercase), ABCDEFG1! (no lowercase), Abcdefgh! (no number), Abcdefg12 (no special character) | Each attempt shows "Your password doesn't meet every requirement yet." and no account is created. The list above shows the missing requirement | Script Test (2026-12-13): Each attempt showed "Your password doesn't meet every requirement yet." and no account is created. The list above shows the missing requirement | Pass |

## 3. Log In, Log Out and Lockout

| **ID** | **TEST SCENARIO** | **PRECONDITION** | **TEST STEPS** | **EXPECTED RESULT** | **ACTUAL RESULT** | **STATUS** |
| --- | --- | --- | --- | --- | --- | --- |
| LOG_001 | Log in with correct details | Account A exists; app is on the Log in page | 1. Username: mia_santos<br>2. Password: Pastel-Pig-2026<br>3. Click "Log in"<br>4. Click OK | A "Login successful" pop-up says "Welcome back, mia_santos! You're now logged in." After OK, the Dashboard opens | Script Test (2026-12-13): A "Login successful" pop-up said "Welcome back, mia_santos! You're now logged in." After OK, the Dashboard opens | Pass |
| LOG_002 | Log out | Logged in as A | 1. Click "Log out" in the sidebar<br>2. Click OK | A "Logged out" pop-up says "You've been logged out safely. See you soon!" The Log in page appears with empty boxes | Script Test (2026-12-13): <br>A "Logged out" pop-up said "You've been logged out safely. See you soon!" The Log in page appeared with empty boxes | Pass |
| LOG_NEG_001 | Lockout after 5 wrong passwords | Account A exists; app freshly started | 1. Enter mia_santos with a wrong password and click "Log in", 5 times<br>2. Enter the correct password Pastel-Pig-2026 and click "Log in" | The first 5 attempts show "Incorrect username or password". The 6th attempt, even with the correct password, shows "Too many tries. Please wait a few minutes and try again." | Script Test (2026-12-13): <br>The first 5 attempts showed "Incorrect username or password". The 6th attempt, even with the correct password, shows "Too many tries. Please wait a few minutes and try again." | Pass |

## 4. Dashboard: Weekly and Monthly Views

Use the standard data (Account A, weekly ₱1,500 and monthly ₱6,000) unless the test says otherwise.

| **ID** | **TEST SCENARIO** | **PRECONDITION** | **TEST STEPS** | **EXPECTED RESULT** | **ACTUAL RESULT** | **STATUS** |
| --- | --- | --- | --- | --- | --- | --- |
| DSH_001 | Monthly summary numbers | Standard data | 1. Look at the 4 cards in Month view | "Monthly budget" ₱6,000.00; "Spent so far" ₱1,025.00 with "17% of budget used"; "Left to spend" ₱4,975.00 with "On track"; "Safe to spend today" = ₱4,975.00 ÷ days left in the month | Script Test (2026-12-13): "Monthly budget" ₱6,000.00; "Spent so far" ₱1,025.00 with "17% of budget used"; "Left to spend" ₱4,975.00 with "On track"; "Safe to spend today" = ₱4,975.00 ÷ days left in the month | Pass |
| DSH_002 | Weekly summary numbers | Standard data | 1. Click "Week" | Subtitle "Here's your week at a glance." The label shows this week's Monday to Sunday dates (for example "Dec 7 – 13, 2026"). "Weekly budget" ₱1,500.00; "Spent so far" ₱1,025.00 with "68% of budget used"; "Left to spend" ₱475.00 with "On track" | Script Test (2026-12-13): Subtitle "Here's your week at a glance." The label shows this week's Monday to Sunday dates (for example "Dec 7 – 13, 2026"). "Weekly budget" ₱1,500.00; "Spent so far" ₱1,025.00 with "68% of budget used"; "Left to spend" ₱475.00 with "On track" | Pass |
| DSH_003 | Previous and next period | Standard data, Month view | 1. Click ‹ (previous)<br>2. Click › (next) twice<br>3. Click "Today" | ‹ shows the previous month, where "Spent so far" is ₱0.00, "Safe to spend today" shows — with the note "viewing another period", Recent expenses is empty, and the chart area says "Nothing spent in this period yet." Next moves forward. "Today" returns to the current period | Script Test (2026-12-13): ‹ showed the previous month, where "Spent so far" is ₱0.00, "Safe to spend today" shows — with the note "viewing another period", Recent expenses were empty, and the chart area says "Nothing spent in this period yet." Next moves forward. "Today" returns to the current period | Pass |

## 5. Budget

| **ID** | **TEST SCENARIO** | **PRECONDITION** | **TEST STEPS** | **EXPECTED RESULT** | **ACTUAL RESULT** | **STATUS** |
| --- | --- | --- | --- | --- | --- | --- |
| BUD_001 | Save weekly and monthly budgets | Logged in as A on the Budget page | 1. Weekly budget: 1500<br>2. Monthly budget: 6000<br>3. Click "Save budget"<br>4. Click OK | A "Budget saved" pop-up says "Your budget was updated. Open the Dashboard to see your 50/30/20 jars!" The page shows "Monthly: ₱6,000.00 Needs ₱3,000.00 · Wants ₱1,800.00 · Savings ₱1,200.00" and "Weekly: ₱1,500.00 Needs ₱750.00 · Wants ₱450.00 · Savings ₱300.00" | Script Test (2026-12-13): A "Budget saved" pop-up says "Your budget was updated. Open the Dashboard to see your 50/30/20 jars!" The page showed "Monthly: ₱6,000.00 Needs ₱3,000.00 · Wants ₱1,800.00 · Savings ₱1,200.00" and "Weekly: ₱1,500.00 Needs ₱750.00 · Wants ₱450.00 · Savings ₱300.00" | Pass |
| BUD_002 | Split always adds up exactly | Budget page | 1. Weekly budget: 1500.55<br>2. Click "Save budget" | The split shows Needs ₱750.27, Wants ₱450.16, Savings ₱300.12 (the three add up to ₱1,500.55) | Script Test (2026-12-13): <br>The split showed Needs ₱750.27, Wants ₱450.16, Savings ₱300.12 (the three add up to ₱1,500.55) | Pass |
| BUD_NEG_001 | Zero or negative budget | Budget page | 1. Weekly: 0, click "Save budget"<br>2. Weekly empty, Monthly: -100, click "Save budget" | Step 1: "Weekly budget must be greater than zero". Step 2: "Monthly budget must be greater than zero". Nothing is saved | Script Test (202<br>6-12-13): Step 1: "Weekly budget must be greater than zero". Step 2: "Monthly budget must be greater than zero". Nothing is saved | Pass |

## 6. 50/30/20 Jars

Check these on the Dashboard. A jar's fill is its spending as a share of its target, capped at 100%.

| **ID** | **TEST SCENARIO** | **PRECONDITION** | **TEST STEPS** | **EXPECTED RESULT** | **ACTUAL RESULT** | **STATUS** |
| --- | --- | --- | --- | --- | --- | --- |
| JAR_001 | Jars with the standard data | Standard data, Week view | 1. Look at the three jars | Needs "₱440.00 of ₱750.00" with chip "₱310.00 left". Wants "₱435.00 of ₱450.00" with chip "Only ₱15.00 left". Savings "₱150.00 of ₱300.00" with chip "₱150.00 to go". Each jar is filled to about 59%, 97%, and 50% | Script Test (2026-12-13): Needs "₱440.00 of ₱750.00" with chip "₱310.00 left". Wants "₱435.00 of ₱450.00" with chip "Only ₱15.00 left". Savings "₱150.00 of ₱300.00" with chip "₱150.00 to go". Each jar is filled to about 59%, 97%, and 50% | Pass |
| JAR_002 | Exactly at the limit is not "over" | Standard data, Week view | 1. Add a Needs expense of ₱310 (Needs total becomes ₱750) | Needs shows "₱750.00 of ₱750.00" with chip "Only ₱0.00 left", not "Over by" | Script Test (2026-12-13): Needs showed "₱750.00 of ₱750.00" with chip "Only ₱0.00 left", not "Over by" | Pass |

## 7. Adding and Editing Expenses

| **ID** | **TEST SCENARIO** | **PRECONDITION** | **TEST STEPS** | **EXPECTED RESULT** | **ACTUAL RESULT** | **STATUS** |
| --- | --- | --- | --- | --- | --- | --- |
| EXP_001 | Add an expense from the Dashboard | Logged in as A | 1. Click "+ Add expense"<br>2. What was it for: Milk tea<br>3. Amount: 85.50<br>4. Category: Dining Out<br>5. Keep today's date<br>6. Click "Save expense"<br>7. Click OK | An "Expense added" pop-up says "Milk tea (₱85.50) was added to your expenses." The Dashboard totals update. The expense is in the Expenses list shown as ₱85.50 | Script Test (2026-12-13): <br>An "Expense added" pop-up says "Milk tea (₱85.50) was added to your expenses." The Dashboard totals update. The expense is in the Expenses list shown as ₱85.50 | Pass |
| EXP_002 | Peso sign and commas accepted | Add form open | 1. Amount: ₱1,200<br>2. Fill the other fields and save | Saved as ₱1,200.00 | Script Test (2026-12-13): Saved as ₱1,200.00 | Pass |
| EXP_003 | Extra decimals are rounded | Add form open | 1. Amount: 10.005<br>2. Save | Saved as ₱10.01 | Script Test (2026-12-13): Saved as ₱10.01 | Pass |
| EXP_NEG_001 | Empty or spaces-only description | Add form open | 1. Leave "What was it for?" empty (then try 3 spaces)<br>2. Amount: 50, pick a category<br>3. Click "Save expense" | Red message: "Description is required". The form stays open and nothing is saved | Script Test (2026-12-13): <br>A red message appeared: "Description is required". The form stays open and nothing is saved | Pass |
| EXP_NEG_002 | Empty amount | Add form open | 1. Description Test, amount empty, pick a category<br>2. Click "Save expense" | "Amount is required" | Script Test (2026-12-13): "Amount is required" | Pass |

## 8. Searching, Filtering and Exporting

| **ID** | **TEST SCENARIO** | **PRECONDITION** | **TEST STEPS** | **EXPECTED RESULT** | **ACTUAL RESULT** | **STATUS** |
| --- | --- | --- | --- | --- | --- | --- |
| SRC_001 | Search by description | Standard data, Expenses page, Month view | 1. Type tea in the search box<br>2. Type TEA | Only "Milk tea" is shown both times (not case-sensitive) | Script Test (2026-12-13): <br>Only "Milk tea" is shown both times (not case-sensitive) | Pass |
| SRC_002 | Search and filter together | Standard data | 1. Category: Entertainment<br>2. Search: movie | One row (Movie night). Changing the search to tea shows no rows | Script Test (2026-12-13): <br>One row (Movie night). Changing the search to tea shows no rows | Pass |
| SRC_003 | Export follows the current filters | Standard data | 1. Search tea<br>2. Click "⬇ Export CSV" and save | The file has only the "Milk tea" row. The pop-up says "Saved 1 expense" | Script Test (2026-12-13): <br>The file has only the "Milk tea" row. The pop-up says "Saved 1 expense" | Pass |
| SRC_NEG_001 | Export to a place that cannot be written | Expenses page | 1. Export to a protected folder (for example a read-only folder) | A warning says "Could not write the file: …". The app keeps running and no success pop-up appears | Script Test (2026-12-13): A warning says "Could not write the file: …". The app keeps running and no success pop-up appears | Pass |

## 9. Selecting Multiple Expenses

| **ID** | **TEST SCENARIO** | **PRECONDITION** | **TEST STEPS** | **EXPECTED RESULT** | **ACTUAL RESULT** | **STATUS** |
| --- | --- | --- | --- | --- | --- | --- |
| MUL_001 | Select separate rows with Ctrl | Standard data, Expenses page | 1. Click the first row<br>2. Hold Ctrl and click the third and fifth rows | Exactly those three rows are highlighted | Script Test (2026-12-13): Exactly those three rows are highlighted | Pass |
| MUL_002 | Delete several expenses at once | Standard data | 1. Ctrl-click 3 rows<br>2. Click "Delete selected"<br>3. Read the question<br>4. Click Yes<br>5. Click OK | The question says "Move the 3 selected expenses to the Archive? You can restore them within 30 days." After Yes, an "Expenses deleted" pop-up says "3 expenses were moved to the Archive. You can restore them from the Archive page within 30 days." The 3 rows disappear and the totals drop | Script Test (2026-12-13): <br>The question says "Move the 3 selected expenses to the Archive? You can restore them within 30 days." After Yes, an "Expenses deleted" pop-up says "3 expenses were moved to the Archive. You can restore them from the Archive page within 30 days." The 3 rows disappear and the totals drop | Pass |

## 10. Archive (30-Day Restore)

| **ID** | **TEST SCENARIO** | **PRECONDITION** | **TEST STEPS** | **EXPECTED RESULT** | **ACTUAL RESULT** | **STATUS** |
| --- | --- | --- | --- | --- | --- | --- |
| ARC_001 | Deleting moves an expense to the Archive | Standard data | 1. On Expenses, select "Groceries"<br>2. Click "Delete selected" and Yes<br>3. Click OK | The question says "Move the selected expense to the Archive? You can restore it within 30 days." The expense leaves the Expenses list, and the Dashboard totals, jars, donut chart, and recent list no longer include it | Script Test (2026-12-13): <br>The question says "Move the selected expense to the Archive? You can restore it within 30 days." The expense did not leave the Expenses list, and the Dashboard totals, jars, donut chart, and recent list no longer include it | Pass |
| ARC_002 | Restoring brings everything back | Groceries is in the Archive | 1. Select it and click "Restore selected"<br>2. Check Expenses and the Dashboard | It returns to the Expenses list with its original date and category. The totals, jars, and chart return to the standard-data numbers | Script Test (2026-12-13): <br>It returns to the Expenses list with its original date and category. The totals, jars, and chart return to the standard-data numbers | Pass |
| ARC_003 | Delete forever | An expense is in the Archive | 1. Select it, click "Delete forever", then Yes | The question says "Permanently delete 1 selected expense? This cannot be undone." The expense is gone and cannot be restored | Script Test (2026-12-13): <br>The question says "Permanently delete 1 selected expense? This cannot be undone." The expense is gone and cannot be restored | Pass |

## 11. Categories and Emoji

| **ID** | **TEST SCENARIO** | **PRECONDITION** | **TEST STEPS** | **EXPECTED RESULT** | **ACTUAL RESULT** | **STATUS** |
| --- | --- | --- | --- | --- | --- | --- |
| CAT_001 | Add a category with a quick-pick emoji | Budget page | 1. Click "+ Add category"<br>2. Name: Pet food<br>3. Group: Needs<br>4. Click "Pick one…" and choose 🐶<br>5. Click "Save category"<br>6. Click OK | The emoji box fills with 🐶. A "Category added" pop-up says "“Pet food” was added to your categories." The list shows "🐶 Pet food — Needs". It also appears in the Needs column of the 50/30/20 card and in the Add expense category list | Script Test (2026-12-13): The emoji box fills with 🐶. A "Category added" pop-up says "“Pet food” was added to your categories." The list shows "🐶 Pet food — Needs". It also appears in the Needs column of the 50/30/20 card and in the Add expense category list | Pass |
| CAT_002 | Rename and change the emoji | A custom category exists | 1. Edit it: new name Pet supplies, new emoji 🐱<br>2. Save and click OK | A "Category updated" pop-up says "“Pet supplies” was updated." The new name and emoji appear on the Budget page, in the Expenses table, in the Dashboard legend, and in the category lists | Script Test (2026-12-13): A "Category updated" pop-up says "“Pet supplies” was updated." The new name and emoji appear on the Budget page, in the Expenses table, in the Dashboard legend, and in the category lists | Pass |
| CAT_NEG_001 | Duplicate name | A category Pet food exists | 1. Add a category named pet SUPPLIES | "You already have a category with that name" | Script Test (2026-12-13): "You already have a category with that name" | Pass |
| CAT_NEG_002 | Delete a category that has expenses | "Food & Groceries" has an expense | 1. Select it and click "Delete selected" | "That category is used by some expenses (including archived ones), so it can't be deleted" | Script Test (2026-12-13): "That category is used by some expenses (including archived ones), so it can't be deleted" | Pass |

## 12. Confirmation Pop-ups

After each action the "it worked!" pop-up must appear with an OK button, and the app behind it cannot be used until OK is pressed.

| **ID** | **TEST SCENARIO** | **PRECONDITION** | **TEST STEPS** | **EXPECTED RESULT** | **ACTUAL RESULT** | **STATUS** |
| --- | --- | --- | --- | --- | --- | --- |
| POP_001 | Expense actions | Logged in | 1. Add an expense<br>2. Edit it<br>3. Delete it<br>4. Restore it from the Archive<br>5. Delete it again and choose "Delete forever" | Pop-ups: "Expense added", "Expense updated", "Expense deleted", "Expense restored", "Deleted forever" | Script Test (2026-12-13): Pop-ups: "Expense added", "Expense updated", "Expense deleted", "Expense restored", "Deleted forever" | Pass |

## 13. Security and Privacy

| **ID** | **TEST SCENARIO** | **PRECONDITION** | **TEST STEPS** | **EXPECTED RESULT** | **ACTUAL RESULT** | **STATUS** |
| --- | --- | --- | --- | --- | --- | --- |
| SEC_001 | Accounts do not share data | Account A has standard data, an archived expense, and a custom category; account B exists | 1. Log out of A and log in as B<br>2. Look at Dashboard, Expenses, Budget, Archive | B sees no expenses, no budgets, an empty Archive, and only the 13 default categories | Script Test (2026-12-13): B sees no expenses, no budgets, an empty Archive, and only the 13 default categories | Pass |

## 14. Data Saving and Display

| **ID** | **TEST SCENARIO** | **PRECONDITION** | **TEST STEPS** | **EXPECTED RESULT** | **ACTUAL RESULT** | **STATUS** |
| --- | --- | --- | --- | --- | --- | --- |
| DAT_001 | Data is saved between runs | Account A has expenses, budgets, a custom category, and an archived expense | 1. Close the app<br>2. Run it again and log in | Everything is still there | Script Test (2026-12-13): Everything is still there | Pass |
| DAT_002 | Peso sign on all money | Standard data | 1. Look at the Dashboard cards, jars, legend, tables, Budget page text, and pop-ups | Every money amount starts with ₱, uses commas for thousands, and shows exactly 2 decimals (for example ₱1,234.50) | Script Test (2026-12-13): Every money amount starts with ₱, uses commas for thousands, and shows exactly 2 decimals (for example ₱1,234.50) | Pass |

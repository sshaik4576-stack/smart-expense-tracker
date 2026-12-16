from abc import ABC, abstractmethod
from datetime import datetime
import json
import os


class FinanceRecord(ABC):
    """Abstract base class demonstrating abstraction and encapsulation."""

    def __init__(self, record_id: int, title: str, amount: float, date_str: str):
        self._record_id = record_id
        self._title = title.strip()
        self._amount = self._validate_amount(amount)
        self._date = self._validate_date(date_str)

    @staticmethod
    def _validate_amount(amount: float) -> float:
        value = float(amount)
        if value <= 0:
            raise ValueError("Amount must be greater than zero.")
        return round(value, 2)

    @staticmethod
    def _validate_date(date_str: str) -> str:
        parsed = datetime.strptime(date_str.strip(), "%Y-%m-%d")
        return parsed.strftime("%Y-%m-%d")

    @property
    def record_id(self) -> int:
        return self._record_id

    @property
    def title(self) -> str:
        return self._title

    @property
    def amount(self) -> float:
        return self._amount

    @amount.setter
    def amount(self, new_amount: float) -> None:
        self._amount = self._validate_amount(new_amount)

    @property
    def date(self) -> str:
        return self._date

    @abstractmethod
    def record_type(self) -> str:
        """Polymorphic method implemented by subclasses."""

    @abstractmethod
    def to_dict(self) -> dict:
        """Serialize record to a dictionary for JSON storage."""

    def __str__(self) -> str:
        return (
            f"[{self._record_id}] {self._date} | {self.record_type():<7} | "
            f"{self._title:<20} | Rs. {self._amount:>8.2f}"
        )


class Expense(FinanceRecord):
    """Subclass representing an expense item (inheritance & polymorphism)."""

    def __init__(
        self,
        record_id: int,
        title: str,
        amount: float,
        category: str,
        date_str: str,
    ):
        super().__init__(record_id, title, amount, date_str)
        self._category = category.strip().title() if category.strip() else "General"

    @property
    def category(self) -> str:
        return self._category

    def record_type(self) -> str:
        return "EXPENSE"

    def to_dict(self) -> dict:
        return {
            "id": self._record_id,
            "type": "expense",
            "title": self._title,
            "amount": self._amount,
            "category": self._category,
            "date": self._date,
        }

    def __str__(self) -> str:
        return (
            f"[{self._record_id}] {self._date} | EXPENSE | "
            f"{self._category:<12} | {self._title:<18} | Rs. {self._amount:>8.2f}"
        )


class ExpenseManager:
    """Manages expenses, monthly budget, file persistence, and analytics."""

    def __init__(self, data_file: str = "expenses_data.json"):
        self.data_file = data_file
        self.monthly_budget: float = 0.0
        self.expenses: list[Expense] = []
        self._next_id: int = 1
        self.load_data()

    def load_data(self) -> None:
        """Load budget and expense records from JSON file safely."""
        if not os.path.exists(self.data_file):
            self.save_data()
            return

        try:
            with open(self.data_file, "r", encoding="utf-8") as file:
                payload = json.load(file)

            self.monthly_budget = float(payload.get("monthly_budget", 0.0))
            loaded_items = payload.get("expenses", [])
            self.expenses = []

            for item in loaded_items:
                exp = Expense(
                    record_id=int(item["id"]),
                    title=str(item["title"]),
                    amount=float(item["amount"]),
                    category=str(item.get("category", "General")),
                    date_str=str(item["date"]),
                )
                self.expenses.append(exp)

            max_id = max([e.record_id for e in self.expenses], default=0)
            self._next_id = max_id + 1
        except (json.JSONDecodeError, KeyError, ValueError, OSError) as err:
            print(f"[Warning] Could not parse existing data cleanly ({err}). Starting fresh.")
            self.expenses = []
            self._next_id = 1

    def save_data(self) -> None:
        """Persist budget and expenses to JSON file."""
        payload = {
            "monthly_budget": self.monthly_budget,
            "expenses": [exp.to_dict() for exp in self.expenses],
        }
        try:
            with open(self.data_file, "w", encoding="utf-8") as file:
                json.dump(payload, file, indent=2)
        except OSError as err:
            print(f"[Error] Failed to save data: {err}")

    def set_budget(self, budget: float) -> None:
        value = float(budget)
        if value < 0:
            raise ValueError("Budget cannot be negative.")
        self.monthly_budget = round(value, 2)
        self.save_data()

    def add_expense(self, title: str, amount: float, category: str, date_str: str) -> Expense:
        if not title.strip():
            raise ValueError("Expense title cannot be empty.")
        expense = Expense(
            record_id=self._next_id,
            title=title,
            amount=amount,
            category=category,
            date_str=date_str,
        )
        self.expenses.append(expense)
        self._next_id += 1
        self.save_data()
        return expense

    def delete_expense(self, record_id: int) -> bool:
        for idx, exp in enumerate(self.expenses):
            if exp.record_id == record_id:
                del self.expenses[idx]
                self.save_data()
                return True
        return False

    def total_spent(self) -> float:
        return round(sum(exp.amount for exp in self.expenses), 2)

    def category_breakdown(self) -> dict[str, float]:
        totals: dict[str, float] = {}
        for exp in self.expenses:
            totals[exp.category] = round(totals.get(exp.category, 0.0) + exp.amount, 2)
        return totals

    def search_by_category(self, category_query: str) -> list[Expense]:
        query = category_query.strip().lower()
        return [exp for exp in self.expenses if query in exp.category.lower()]


def print_menu() -> None:
    print("\n" + "=" * 52)
    print("       SMART EXPENSE & BUDGET TRACKER")
    print("=" * 52)
    print("1. Set / Update Monthly Budget")
    print("2. Add New Expense")
    print("3. View All Expenses")
    print("4. Search Expenses by Category")
    print("5. View Budget & Category Summary")
    print("6. Delete Expense by ID")
    print("7. Exit")
    print("=" * 52)


def run_app() -> None:
    manager = ExpenseManager()
    today_default = datetime.now().strftime("%Y-%m-%d")

    while True:
        print_menu()
        choice = input("Enter your choice (1-7): ").strip()

        try:
            if choice == "1":
                budget = float(input("Enter monthly budget (Rs.): "))
                manager.set_budget(budget)
                print(f"Monthly budget updated to Rs. {manager.monthly_budget:.2f}")

            elif choice == "2":
                title = input("Enter expense title: ")
                amount = float(input("Enter amount (Rs.): "))
                category = input("Enter category (e.g., Food, Travel, Study, Bills): ")
                date_input = input(f"Enter date (YYYY-MM-DD) [default {today_default}]: ").strip()
                date_str = date_input if date_input else today_default

                created = manager.add_expense(title, amount, category, date_str)
                print("Expense added successfully:")
                print(created)

            elif choice == "3":
                if not manager.expenses:
                    print("No expenses recorded yet.")
                else:
                    print("\n--- All Recorded Expenses ---")
                    for exp in manager.expenses:
                        print(exp)

            elif choice == "4":
                cat = input("Enter category to search: ")
                matches = manager.search_by_category(cat)
                if not matches:
                    print(f"No expenses found matching '{cat}'.")
                else:
                    print(f"\n--- Expenses matching '{cat}' ---")
                    for exp in matches:
                        print(exp)

            elif choice == "5":
                spent = manager.total_spent()
                budget = manager.monthly_budget
                remaining = round(budget - spent, 2)
                print("\n--- Budget & Category Summary ---")
                print(f"Monthly Budget : Rs. {budget:.2f}")
                print(f"Total Spent    : Rs. {spent:.2f}")
                if budget > 0:
                    if remaining >= 0:
                        print(f"Remaining      : Rs. {remaining:.2f}")
                    else:
                        print(f"Over Budget By : Rs. {abs(remaining):.2f} [ALERT]")

                breakdown = manager.category_breakdown()
                if breakdown:
                    print("\nCategory-wise Spending:")
                    for category, amt in breakdown.items():
                        print(f"  - {category:<15}: Rs. {amt:.2f}")

            elif choice == "6":
                rec_id = int(input("Enter Expense ID to delete: "))
                if manager.delete_expense(rec_id):
                    print(f"Expense ID {rec_id} deleted.")
                else:
                    print(f"No expense found with ID {rec_id}.")

            elif choice == "7":
                manager.save_data()
                print("Exiting Smart Expense & Budget Tracker. Goodbye!")
                break

            else:
                print("Invalid choice. Please enter a number between 1 and 7.")

        except ValueError as err:
            print(f"[Input Error] {err}")
        except Exception as err:
            print(f"[Unexpected Error] {err}")


if __name__ == "__main__":
    run_app()
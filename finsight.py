import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import csv
from datetime import date, datetime
from collections import defaultdict

# Optional chart library
try:
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    CHARTS_AVAILABLE = True
except ImportError:
    CHARTS_AVAILABLE = False


# ---------------- DATABASE ----------------

DB_NAME = "finsight_working.db"

def connect_db():
    return sqlite3.connect(DB_NAME)


def create_database():
    with connect_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trans_date TEXT NOT NULL,
                trans_type TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                amount REAL NOT NULL,
                payment TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                month TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                UNIQUE(month, category)
            )
        """)


def get_transactions():
    with connect_db() as conn:
        return conn.execute("""
            SELECT id, trans_date, trans_type, category,
                   description, amount, payment
            FROM transactions
            ORDER BY trans_date DESC, id DESC
        """).fetchall()


# ---------------- APPLICATION ----------------

class FinSightApp:

    def __init__(self, root):
        self.root = root
        self.root.title("FinSight AI | Personal Finance Manager")
        self.root.geometry("1200x760")
        self.root.minsize(950, 650)
        self.root.configure(bg="#101827")

        self.bg = "#101827"
        self.panel = "#1b2638"
        self.accent = "#38bdf8"
        self.green = "#34d399"
        self.red = "#fb7185"
        self.white = "#f1f5f9"
        self.muted = "#9ca3af"

        create_database()
        self.setup_style()
        self.build_interface()
        self.refresh_all()

    def setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "TNotebook",
            background=self.bg,
            borderwidth=0
        )
        style.configure(
            "TNotebook.Tab",
            background=self.panel,
            foreground=self.white,
            padding=(18, 12),
            font=("Segoe UI", 10, "bold")
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", self.accent)],
            foreground=[("selected", "#07111f")]
        )
        style.configure(
            "Treeview",
            background=self.panel,
            foreground=self.white,
            fieldbackground=self.panel,
            rowheight=30,
            borderwidth=0,
            font=("Segoe UI", 10)
        )
        style.configure(
            "Treeview.Heading",
            background="#26364d",
            foreground=self.white,
            font=("Segoe UI", 10, "bold"),
            padding=8
        )
        style.map(
            "Treeview",
            background=[("selected", "#075985")]
        )

    def make_button(self, parent, text, command, color=None):
        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=color or self.accent,
            fg="#07111f",
            activebackground="#7dd3fc",
            activeforeground="#07111f",
            relief="flat",
            bd=0,
            padx=16,
            pady=9,
            cursor="hand2",
            font=("Segoe UI", 10, "bold")
        )

    def make_label(self, parent, text, size=11, color=None, bold=False):
        return tk.Label(
            parent,
            text=text,
            bg=parent.cget("bg"),
            fg=color or self.white,
            font=("Segoe UI", size, "bold" if bold else "normal")
        )

    def build_interface(self):
        header = tk.Frame(self.root, bg=self.bg)
        header.pack(fill="x", padx=25, pady=(20, 12))

        tk.Label(
            header,
            text="FinSight AI",
            bg=self.bg,
            fg=self.accent,
            font=("Segoe UI", 25, "bold")
        ).pack(side="left")

        tk.Label(
            header,
            text="SMART PERSONAL FINANCE MANAGEMENT",
            bg=self.bg,
            fg=self.muted,
            font=("Segoe UI", 9, "bold")
        ).pack(side="left", padx=18, pady=(12, 0))

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=20, pady=10)

        self.dashboard_tab = tk.Frame(self.notebook, bg=self.bg)
        self.add_tab = tk.Frame(self.notebook, bg=self.bg)
        self.history_tab = tk.Frame(self.notebook, bg=self.bg)
        self.budget_tab = tk.Frame(self.notebook, bg=self.bg)
        self.insights_tab = tk.Frame(self.notebook, bg=self.bg)
        self.reports_tab = tk.Frame(self.notebook, bg=self.bg)

        self.notebook.add(self.dashboard_tab, text="  Dashboard  ")
        self.notebook.add(self.add_tab, text="  Add Transaction  ")
        self.notebook.add(self.history_tab, text="  History  ")
        self.notebook.add(self.budget_tab, text="  Budgets  ")
        self.notebook.add(self.insights_tab, text="  AI Insights  ")
        self.notebook.add(self.reports_tab, text="  Reports  ")

        self.build_dashboard()
        self.build_add_transaction()
        self.build_history()
        self.build_budgets()
        self.build_insights()
        self.build_reports()

    # ---------------- DASHBOARD ----------------

    def build_dashboard(self):
        tab = self.dashboard_tab

        self.make_label(
            tab, "Your Financial Overview", 19, self.white, True
        ).pack(anchor="w", padx=22, pady=(20, 12))

        cards = tk.Frame(tab, bg=self.bg)
        cards.pack(fill="x", padx=15)

        self.income_value = self.create_card(
            cards, "TOTAL INCOME", "₹0.00", self.green
        )
        self.expense_value = self.create_card(
            cards, "TOTAL EXPENSES", "₹0.00", self.red
        )
        self.balance_value = self.create_card(
            cards, "NET BALANCE", "₹0.00", self.accent
        )
        self.count_value = self.create_card(
            cards, "TRANSACTIONS", "0", "#c4b5fd"
        )

        self.dashboard_chart = tk.Frame(tab, bg=self.panel)
        self.dashboard_chart.pack(
            fill="both", expand=True, padx=20, pady=20
        )

    def create_card(self, parent, heading, value, color):
        card = tk.Frame(parent, bg=self.panel, padx=20, pady=18)
        card.pack(side="left", fill="both", expand=True, padx=7)

        tk.Label(
            card, text=heading, bg=self.panel,
            fg=self.muted, font=("Segoe UI", 9, "bold")
        ).pack(anchor="w")

        label = tk.Label(
            card, text=value, bg=self.panel,
            fg=color, font=("Segoe UI", 20, "bold")
        )
        label.pack(anchor="w", pady=(10, 0))
        return label

    # ---------------- ADD TRANSACTION ----------------

    def build_add_transaction(self):
        tab = self.add_tab

        self.make_label(
            tab, "Add a New Transaction", 19, self.white, True
        ).pack(anchor="w", padx=25, pady=22)

        form = tk.Frame(tab, bg=self.panel, padx=30, pady=25)
        form.pack(anchor="n", padx=25, pady=5, fill="x")

        self.trans_date = tk.StringVar(value=date.today().isoformat())
        self.trans_type = tk.StringVar(value="Expense")
        self.category = tk.StringVar(value="Food")
        self.description = tk.StringVar()
        self.amount = tk.StringVar()
        self.payment = tk.StringVar(value="Cash")

        fields = [
            ("Date (YYYY-MM-DD)", self.trans_date, "entry"),
            ("Transaction Type", self.trans_type, "type"),
            ("Category", self.category, "category"),
            ("Description", self.description, "entry"),
            ("Amount (₹)", self.amount, "entry"),
            ("Payment Method", self.payment, "payment")
        ]

        for index, (label, variable, kind) in enumerate(fields):
            row = index // 2
            column = (index % 2) * 2

            tk.Label(
                form, text=label, bg=self.panel,
                fg=self.white, font=("Segoe UI", 10, "bold")
            ).grid(row=row, column=column, sticky="w",
                   padx=12, pady=(15, 5))

            if kind == "entry":
                widget = tk.Entry(
                    form, textvariable=variable,
                    bg="#26364d", fg=self.white,
                    insertbackground=self.white,
                    relief="flat", font=("Segoe UI", 11),
                    width=27
                )
            else:
                options = {
                    "type": ["Income", "Expense"],
                    "category": [
                        "Food", "Transport", "Shopping", "Bills",
                        "Education", "Health", "Entertainment",
                        "Salary", "Business", "Investment", "Other"
                    ],
                    "payment": [
                        "Cash", "UPI", "Credit Card",
                        "Debit Card", "Bank Transfer"
                    ]
                }
                widget = ttk.Combobox(
                    form, textvariable=variable,
                    values=options[kind],
                    state="readonly", width=25,
                    font=("Segoe UI", 10)
                )

            widget.grid(row=row, column=column + 1,
                        sticky="ew", padx=12, pady=(15, 5))

        form.columnconfigure(1, weight=1)
        form.columnconfigure(3, weight=1)

        self.make_button(
            form, "SAVE TRANSACTION", self.save_transaction, self.green
        ).grid(row=3, column=0, columnspan=4, pady=28)

        self.make_label(
            tab,
            "Your transactions are stored in a local SQLite database.",
            10, self.muted
        ).pack(pady=8)

    def save_transaction(self):
        trans_date = self.trans_date.get().strip()
        trans_type = self.trans_type.get()
        category = self.category.get().strip()
        description = self.description.get().strip()
        payment = self.payment.get()

        try:
            datetime.strptime(trans_date, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror(
                "Invalid Date", "Enter the date as YYYY-MM-DD."
            )
            return

        if not category or not description:
            messagebox.showerror(
                "Missing Details", "Please enter category and description."
            )
            return

        try:
            amount = float(self.amount.get())
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Invalid Amount", "Enter an amount greater than zero."
            )
            return

        try:
            with connect_db() as conn:
                conn.execute("""
                    INSERT INTO transactions
                    (trans_date, trans_type, category,
                     description, amount, payment)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    trans_date, trans_type, category,
                    description, amount, payment
                ))

            messagebox.showinfo(
                "Success", "Transaction saved successfully!"
            )

            self.description.set("")
            self.amount.set("")
            self.refresh_all()

        except sqlite3.Error as error:
            messagebox.showerror("Database Error", str(error))

    # ---------------- HISTORY ----------------

    def build_history(self):
        tab = self.history_tab

        self.make_label(
            tab, "Transaction History", 19, self.white, True
        ).pack(anchor="w", padx=20, pady=18)

        search_bar = tk.Frame(tab, bg=self.bg)
        search_bar.pack(fill="x", padx=20, pady=5)

        self.search_text = tk.StringVar()
        tk.Entry(
            search_bar, textvariable=self.search_text,
            bg=self.panel, fg=self.white,
            insertbackground=self.white,
            relief="flat", font=("Segoe UI", 11), width=30
        ).pack(side="left", padx=(0, 10), ipady=7)

        self.make_button(
            search_bar, "SEARCH", self.search_history
        ).pack(side="left")

        self.make_button(
            search_bar, "SHOW ALL", self.refresh_history
        ).pack(side="left", padx=8)

        self.make_button(
            search_bar, "DELETE SELECTED",
            self.delete_transaction, self.red
        ).pack(side="right")

        columns = (
            "ID", "Date", "Type", "Category",
            "Description", "Amount", "Payment"
        )

        self.history_tree = ttk.Treeview(
            tab, columns=columns, show="headings"
        )

        widths = [55, 105, 90, 110, 220, 110, 120]

        for col, width in zip(columns, widths):
            self.history_tree.heading(col, text=col)
            self.history_tree.column(col, width=width, anchor="center")

        self.history_tree.pack(
            fill="both", expand=True, padx=20, pady=15
        )

    def insert_history_rows(self, rows):
        self.history_tree.delete(*self.history_tree.get_children())

        for row in rows:
            display = list(row)
            display[5] = f"₹{display[5]:,.2f}"
            self.history_tree.insert("", "end", values=display)

    def refresh_history(self):
        self.insert_history_rows(get_transactions())

    def search_history(self):
        keyword = self.search_text.get().strip()

        with connect_db() as conn:
            rows = conn.execute("""
                SELECT id, trans_date, trans_type, category,
                       description, amount, payment
                FROM transactions
                WHERE category LIKE ? OR description LIKE ?
                      OR trans_type LIKE ? OR payment LIKE ?
                ORDER BY trans_date DESC, id DESC
            """, tuple([f"%{keyword}%"] * 4)).fetchall()

        self.insert_history_rows(rows)

    def delete_transaction(self):
        selected = self.history_tree.selection()

        if not selected:
            messagebox.showwarning(
                "Select Transaction", "Please select a transaction first."
            )
            return

        transaction_id = self.history_tree.item(
            selected[0], "values"
        )[0]

        if messagebox.askyesno(
            "Confirm Delete", "Are you sure you want to delete this transaction?"
        ):
            with connect_db() as conn:
                conn.execute(
                    "DELETE FROM transactions WHERE id = ?",
                    (transaction_id,)
                )

            self.refresh_all()
            messagebox.showinfo("Deleted", "Transaction deleted.")

    # ---------------- BUDGETS ----------------

    def build_budgets(self):
        tab = self.budget_tab

        self.make_label(
            tab, "Monthly Budget Planner", 19, self.white, True
        ).pack(anchor="w", padx=20, pady=18)

        form = tk.Frame(tab, bg=self.panel, padx=20, pady=18)
        form.pack(fill="x", padx=20, pady=5)

        self.budget_month = tk.StringVar(
            value=date.today().strftime("%Y-%m")
        )
        self.budget_category = tk.StringVar(value="Food")
        self.budget_amount = tk.StringVar()

        tk.Label(
            form, text="Month (YYYY-MM)", bg=self.panel, fg=self.white
        ).grid(row=0, column=0, padx=8, pady=8)

        tk.Entry(
            form, textvariable=self.budget_month,
            bg="#26364d", fg=self.white,
            insertbackground=self.white, relief="flat"
        ).grid(row=0, column=1, padx=8, pady=8)

        tk.Label(
            form, text="Category", bg=self.panel, fg=self.white
        ).grid(row=0, column=2, padx=8, pady=8)

        ttk.Combobox(
            form, textvariable=self.budget_category,
            values=[
                "Food", "Transport", "Shopping", "Bills",
                "Education", "Health", "Entertainment", "Other"
            ],
            state="readonly", width=17
        ).grid(row=0, column=3, padx=8, pady=8)

        tk.Label(
            form, text="Budget Amount (₹)",
            bg=self.panel, fg=self.white
        ).grid(row=1, column=0, padx=8, pady=8)

        tk.Entry(
            form, textvariable=self.budget_amount,
            bg="#26364d", fg=self.white,
            insertbackground=self.white, relief="flat"
        ).grid(row=1, column=1, padx=8, pady=8)

        self.make_button(
            form, "SAVE BUDGET", self.save_budget, self.green
        ).grid(row=1, column=2, columnspan=2, padx=10)

        self.budget_tree = ttk.Treeview(
            tab,
            columns=("Month", "Category", "Budget", "Spent",
                     "Remaining", "Status"),
            show="headings"
        )

        for col in (
            "Month", "Category", "Budget",
            "Spent", "Remaining", "Status"
        ):
            self.budget_tree.heading(col, text=col)
            self.budget_tree.column(col, anchor="center", width=150)

        self.budget_tree.pack(
            fill="both", expand=True, padx=20, pady=20
        )

    def save_budget(self):
        month = self.budget_month.get().strip()
        category = self.budget_category.get()

        try:
            datetime.strptime(month, "%Y-%m")
            amount = float(self.budget_amount.get())
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Invalid Input",
                "Enter a valid month (YYYY-MM) and positive budget."
            )
            return

        with connect_db() as conn:
            conn.execute("""
                INSERT INTO budgets (month, category, amount)
                VALUES (?, ?, ?)
                ON CONFLICT(month, category)
                DO UPDATE SET amount = excluded.amount
            """, (month, category, amount))

        self.budget_amount.set("")
        self.refresh_budgets()
        messagebox.showinfo("Success", "Budget saved successfully!")

    def refresh_budgets(self):
        self.budget_tree.delete(*self.budget_tree.get_children())

        with connect_db() as conn:
            budgets = conn.execute("""
                SELECT month, category, amount
                FROM budgets ORDER BY month DESC
            """).fetchall()

            for month, category, budget in budgets:
                spent = conn.execute("""
                    SELECT COALESCE(SUM(amount), 0)
                    FROM transactions
                    WHERE trans_type = 'Expense'
                    AND category = ?
                    AND substr(trans_date, 1, 7) = ?
                """, (category, month)).fetchone()[0]

                remaining = budget - spent

                if spent > budget:
                    status = "Exceeded"
                elif spent >= budget * 0.8:
                    status = "Near Limit"
                else:
                    status = "On Track"

                self.budget_tree.insert(
                    "", "end",
                    values=(
                        month, category, f"₹{budget:,.2f}",
                        f"₹{spent:,.2f}", f"₹{remaining:,.2f}",
                        status
                    )
                )

    # ---------------- AI INSIGHTS ----------------

    def build_insights(self):
        tab = self.insights_tab

        self.make_label(
            tab, "Smart Financial Insights", 19, self.white, True
        ).pack(anchor="w", padx=20, pady=18)

        self.insight_box = tk.Text(
            tab, bg=self.panel, fg=self.white,
            insertbackground=self.white,
            relief="flat", font=("Segoe UI", 12),
            wrap="word", padx=20, pady=20
        )
        self.insight_box.pack(
            fill="both", expand=True, padx=20, pady=10
        )

        self.make_button(
            tab, "GENERATE INSIGHTS", self.generate_insights
        ).pack(pady=12)

    def generate_insights(self):
        rows = get_transactions()

        income = sum(r[5] for r in rows if r[2] == "Income")
        expenses = sum(r[5] for r in rows if r[2] == "Expense")
        balance = income - expenses

        categories = defaultdict(float)
        for row in rows:
            if row[2] == "Expense":
                categories[row[3]] += row[5]

        self.insight_box.delete("1.0", "end")
        self.insight_box.insert("end", "FINSIGHT AI FINANCIAL ANALYSIS\n")
        self.insight_box.insert("end", "=" * 45 + "\n\n")

        self.insight_box.insert(
            "end", f"Total Income: ₹{income:,.2f}\n"
        )
        self.insight_box.insert(
            "end", f"Total Expenses: ₹{expenses:,.2f}\n"
        )
        self.insight_box.insert(
            "end", f"Net Balance: ₹{balance:,.2f}\n\n"
        )

        if income > 0:
            savings_rate = (balance / income) * 100
            self.insight_box.insert(
                "end", f"Savings Rate: {savings_rate:.1f}%\n\n"
            )
        else:
            self.insight_box.insert(
                "end", "Add income transactions to calculate your savings rate.\n\n"
            )

        if categories:
            top_category = max(categories, key=categories.get)
            self.insight_box.insert(
                "end",
                f"Highest Spending Category: {top_category} "
                f"(₹{categories[top_category]:,.2f})\n\n"
            )

            self.insight_box.insert("end", "CATEGORY BREAKDOWN\n")
            self.insight_box.insert("end", "-" * 35 + "\n")

            for category, amount in sorted(
                categories.items(), key=lambda x: x[1], reverse=True
            ):
                self.insight_box.insert(
                    "end", f"{category}: ₹{amount:,.2f}\n"
                )

        self.insight_box.insert("end", "\nSUGGESTIONS\n")
        self.insight_box.insert("end", "-" * 35 + "\n")

        if balance < 0:
            suggestion = "Your expenses exceed your income. Review non-essential spending."
        elif income > 0 and balance / income < 0.2:
            suggestion = "Your savings rate is below 20%. Try setting a monthly savings target."
        elif income > 0:
            suggestion = "Good progress! Continue tracking expenses and maintaining savings."
        else:
            suggestion = "Record your income and expenses to receive useful financial insights."

        self.insight_box.insert("end", suggestion + "\n")
        self.insight_box.insert(
            "end",
            "\nNote: These are rule-based insights from your recorded transactions, "
            "not professional financial advice."
        )

    # ---------------- REPORTS ----------------

    def build_reports(self):
        tab = self.reports_tab

        self.make_label(
            tab, "Financial Reports", 19, self.white, True
        ).pack(anchor="w", padx=20, pady=18)

        self.make_label(
            tab,
            "Export your transaction history to a CSV file.",
            11, self.muted
        ).pack(anchor="w", padx=20, pady=5)

        self.make_button(
            tab, "EXPORT TRANSACTIONS TO CSV",
            self.export_csv, self.green
        ).pack(anchor="w", padx=20, pady=20)

        self.report_summary = tk.Label(
            tab, text="", bg=self.bg, fg=self.white,
            font=("Segoe UI", 13), justify="left"
        )
        self.report_summary.pack(anchor="w", padx=20, pady=15)

    def export_csv(self):
        rows = get_transactions()

        if not rows:
            messagebox.showwarning(
                "No Data", "There are no transactions to export."
            )
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile="FinSight_Transactions.csv"
        )

        if not path:
            return

        try:
            with open(path, "w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow([
                    "ID", "Date", "Type", "Category",
                    "Description", "Amount", "Payment"
                ])
                writer.writerows(rows)

            messagebox.showinfo(
                "Export Complete", f"Report saved successfully:\n{path}"
            )
        except OSError as error:
            messagebox.showerror("Export Error", str(error))

    # ---------------- REFRESH DATA ----------------

    def refresh_dashboard(self):
        rows = get_transactions()

        income = sum(r[5] for r in rows if r[2] == "Income")
        expenses = sum(r[5] for r in rows if r[2] == "Expense")
        balance = income - expenses

        self.income_value.config(text=f"₹{income:,.2f}")
        self.expense_value.config(text=f"₹{expenses:,.2f}")
        self.balance_value.config(text=f"₹{balance:,.2f}")
        self.count_value.config(text=str(len(rows)))

        for widget in self.dashboard_chart.winfo_children():
            widget.destroy()

        if not CHARTS_AVAILABLE:
            tk.Label(
                self.dashboard_chart,
                text="Install matplotlib to display spending charts.\n"
                     "Run: python -m pip install matplotlib",
                bg=self.panel, fg=self.white,
                font=("Segoe UI", 12)
            ).pack(pady=50)
            return

        categories = defaultdict(float)
        for row in rows:
            if row[2] == "Expense":
                categories[row[3]] += row[5]

        if not categories:
            tk.Label(
                self.dashboard_chart,
                text="Add expense transactions to view your spending chart.",
                bg=self.panel, fg=self.white,
                font=("Segoe UI", 12)
            ).pack(pady=50)
            return

        fig, ax = plt.subplots(figsize=(8, 4), facecolor=self.panel)
        ax.set_facecolor(self.panel)

        ax.pie(
            list(categories.values()),
            labels=list(categories.keys()),
            autopct="%1.1f%%",
            startangle=90
        )
        ax.set_title(
            "Expense Distribution by Category",
            color="white", fontsize=13
        )

        for text_item in ax.texts:
            text_item.set_color("white")

        fig.tight_layout()

        canvas = FigureCanvasTkAgg(
            fig, master=self.dashboard_chart
        )
        canvas.draw()
        canvas.get_tk_widget().pack(
            fill="both", expand=True, padx=10, pady=10
        )
        plt.close(fig)

    def refresh_all(self):
        self.refresh_dashboard()
        self.refresh_history()
        self.refresh_budgets()


# ---------------- START APPLICATION ----------------

if __name__ == "__main__":
    root = tk.Tk()
    app = FinSightApp(root)
    root.mainloop()
    
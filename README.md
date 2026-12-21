
import gradio as gr
import sqlite3
import pandas as pd
import plotly.express as px
from datetime import date, datetime
import os

DB = "finsight_working.db"

# ================= DATABASE =================

def setup_database():
    with sqlite3.connect(DB) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS transactions(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                type TEXT,
                category TEXT,
                description TEXT,
                amount REAL,
                payment TEXT
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS budgets(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                month TEXT,
                category TEXT,
                amount REAL,
                UNIQUE(month, category)
            )
        """)

setup_database()


def read_transactions():
    with sqlite3.connect(DB) as con:
        return pd.read_sql_query(
            "SELECT * FROM transactions ORDER BY date DESC, id DESC",
            con
        )


# ================= DASHBOARD =================

def dashboard():
    df = read_transactions()

    if df.empty:
        fig = px.pie(
            names=["No transactions yet"],
            values=[1],
            title="Your Spending Pattern"
        )
        fig.update_layout(template="plotly_dark")
        return 0, 0, 0, 0, fig, df

    income = df.loc[df.type == "Income", "amount"].sum()
    expense = df.loc[df.type == "Expense", "amount"].sum()
    balance = income - expense

    expenses = df[df.type == "Expense"]

    if expenses.empty:
        fig = px.bar(title="No expenses recorded yet")
    else:
        grouped = expenses.groupby("category", as_index=False)["amount"].sum()
        fig = px.pie(
            grouped,
            names="category",
            values="amount",
            hole=0.5,
            title="Spending by Category"
        )

    fig.update_layout(template="plotly_dark")

    return (
        round(income, 2),
        round(expense, 2),
        round(balance, 2),
        len(df),
        fig,
        df.head(10)
    )


# ================= ADD TRANSACTION =================

def add_transaction(d, t, c, desc, amount, payment):
    try:
        datetime.strptime(str(d), "%Y-%m-%d")

        if not desc or not desc.strip():
            return "❌ Please enter a description."

        amount = float(amount)

        if amount <= 0:
            return "❌ Amount must be greater than zero."

        if not c:
            return "❌ Select a category."

        with sqlite3.connect(DB) as con:
            con.execute("""
                INSERT INTO transactions
                (date, type, category, description, amount, payment)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (d, t, c, desc.strip(), amount, payment))

        return "✅ Transaction saved successfully!"

    except ValueError:
        return "❌ Check your date (YYYY-MM-DD) and amount."

    except Exception as e:
        return f"❌ Error: {e}"


# ================= HISTORY =================

def show_history():
    return read_transactions()


def search_history(keyword):
    df = read_transactions()

    if df.empty or not keyword:
        return df

    mask = df.astype(str).apply(
        lambda col: col.str.contains(keyword, case=False, na=False)
    ).any(axis=1)

    return df[mask]


def delete_transaction(transaction_id):
    try:
        transaction_id = int(transaction_id)

        with sqlite3.connect(DB) as con:
            cur = con.execute(
                "DELETE FROM transactions WHERE id=?",
                (transaction_id,)
            )

        if cur.rowcount == 0:
            return "❌ Transaction ID not found.", read_transactions()

        return "✅ Transaction deleted.", read_transactions()

    except (ValueError, TypeError):
        return "❌ Enter a valid transaction ID.", read_transactions()


# ================= BUDGETS =================

def add_budget(month, category, amount):
    try:
        datetime.strptime(str(month), "%Y-%m")
        amount = float(amount)

        if amount <= 0:
            return "❌ Enter a positive budget amount.", budget_report()

        with sqlite3.connect(DB) as con:
            con.execute("""
                INSERT INTO budgets(month, category, amount)
                VALUES(?,?,?)
                ON CONFLICT(month,category)
                DO UPDATE SET amount=excluded.amount
            """, (month, category, amount))

        return "✅ Budget saved successfully!", budget_report()

    except ValueError:
        return "❌ Enter month as YYYY-MM and a valid amount.", budget_report()


def budget_report():
    with sqlite3.connect(DB) as con:
        budgets = pd.read_sql_query("SELECT * FROM budgets", con)

    transactions = read_transactions()

    result = []

    for _, b in budgets.iterrows():
        month = b["month"]
        category = b["category"]
        limit = b["amount"]

        if transactions.empty:
            spent = 0
        else:
            spent = transactions[
                (transactions.type == "Expense") &
                (transactions.category == category) &
                (transactions.date.str[:7] == month)
            ]["amount"].sum()

        remaining = limit - spent

        if spent > limit:
            status = "Exceeded"
        elif spent >= limit * 0.8:
            status = "Near Limit"
        else:
            status = "On Track"

        result.append([
            month, category, limit, spent, remaining, status
        ])

    return pd.DataFrame(
        result,
        columns=[
            "Month", "Category", "Budget",
            "Spent", "Remaining", "Status"
        ]
    )


# ================= FINANCIAL INSIGHTS =================

def insights():
    df = read_transactions()

    if df.empty:
        return "Add transactions to generate financial insights."

    income = df[df.type == "Income"].amount.sum()
    expense = df[df.type == "Expense"].amount.sum()
    balance = income - expense

    result = "# 🧠 FINSIGHT AI FINANCIAL REPORT\n\n"

    result += f"### 💰 Total Income: ₹{income:,.2f}\n"
    result += f"### 💸 Total Expenses: ₹{expense:,.2f}\n"
    result += f"### 🏦 Available Balance: ₹{balance:,.2f}\n\n"

    if income > 0:
        rate = balance / income * 100
        result += f"### 📈 Savings Rate: {rate:.1f}%\n\n"

    expense_df = df[df.type == "Expense"]

    if not expense_df.empty:
        categories = expense_df.groupby("category").amount.sum()
        highest = categories.idxmax()

        result += "## Spending Analysis\n\n"
        result += (
            f"Your highest spending category is **{highest}**, "
            f"with ₹{categories[highest]:,.2f} spent.\n\n"
        )

        result += "## Category Breakdown\n\n"

        for cat, value in categories.sort_values(ascending=False).items():
            result += f"- **{cat}:** ₹{value:,.2f}\n"

    result += "\n## 💡 Smart Suggestions\n\n"

    if income == 0:
        result += "- Add income records to calculate your savings rate."
    elif balance < 0:
        result += "- Your expenses exceed your income. Reduce unnecessary spending."
    elif balance / income < 0.2:
        result += "- Try increasing your savings by reviewing optional expenses."
    else:
        result += "- Great! Your recorded income is higher than your expenses."

    result += (
        "\n\n*These are automated, rule-based observations "
        "based on your recorded transactions.*"
    )

    return result


# ================= REPORT EXPORT =================

def export_csv():
    df = read_transactions()

    if df.empty:
        return None

    path = os.path.abspath("FinSight_Report.csv")
    df.to_csv(path, index=False)

    return path


# ================= USER INTERFACE =================

css = """
.gradio-container {
    background: #101827 !important;
    color: white !important;
}
"""

with gr.Blocks(
    theme=gr.themes.Soft(primary_hue="sky"),
    css=css,
    title="FinSight AI"
) as app:

    gr.Markdown("""
    # 💎 FINSIGHT AI
    ### SMART PERSONAL FINANCE MANAGEMENT SYSTEM
    **Track your money | Control your spending | Plan your future**
    """)

    with gr.Tabs():

        # DASHBOARD
        with gr.Tab("📊 Dashboard"):

            gr.Markdown("## Financial Overview")

            with gr.Row():
                income_out = gr.Number(label="💚 Total Income", interactive=False)
                expense_out = gr.Number(label="❤️ Total Expenses", interactive=False)

            with gr.Row():
                balance_out = gr.Number(label="💎 Net Balance", interactive=False)
                count_out = gr.Number(label="🧾 Transactions", interactive=False)

            refresh = gr.Button("🔄 Refresh Dashboard", variant="primary")

            chart_out = gr.Plot(label="Spending Pattern")
            recent_out = gr.Dataframe(label="Recent Transactions")

            refresh.click(
                dashboard,
                outputs=[
                    income_out, expense_out, balance_out,
                    count_out, chart_out, recent_out
                ]
            )

        # ADD TRANSACTION
        with gr.Tab("➕ Add Transaction"):

            gr.Markdown("## Enter Transaction Details")

            with gr.Row():
                d = gr.Textbox(
                    label="Date (YYYY-MM-DD)",
                    value=date.today().isoformat()
                )
                t = gr.Dropdown(
                    ["Income", "Expense"],
                    value="Expense",
                    label="Type"
                )

            with gr.Row():
                c = gr.Dropdown(
                    [
                        "Food", "Transport", "Shopping", "Bills",
                        "Education", "Health", "Entertainment",
                        "Salary", "Business", "Investment", "Other"
                    ],
                    value="Food",
                    label="Category"
                )

                amount = gr.Number(label="Amount (₹)")

            desc = gr.Textbox(label="Description")

            payment = gr.Dropdown(
                ["UPI", "Cash", "Credit Card", "Debit Card", "Bank Transfer"],
                value="UPI",
                label="Payment Method"
            )

            save = gr.Button("💾 SAVE TRANSACTION", variant="primary")
            save_status = gr.Markdown()

            save.click(
                add_transaction,
                inputs=[d, t, c, desc, amount, payment],
                outputs=save_status
            )

        # HISTORY
        with gr.Tab("📜 Transaction History"):

            gr.Markdown("## Your Saved Transactions")

            keyword = gr.Textbox(label="Search transactions")
            search = gr.Button("🔍 Search")
            all_records = gr.Button("Show All")

            history = gr.Dataframe(value=read_transactions())

            search.click(
                search_history,
                inputs=keyword,
                outputs=history
            )

            all_records.click(
                show_history,
                outputs=history
            )

            gr.Markdown("### Delete Transaction")

            delete_id = gr.Number(
                label="Enter Transaction ID",
                precision=0
            )

            delete_btn = gr.Button("🗑️ Delete", variant="stop")
            delete_status = gr.Markdown()

            delete_btn.click(
                delete_transaction,
                inputs=delete_id,
                outputs=[delete_status, history]
            )

        # BUDGET
        with gr.Tab("🎯 Budget Planner"):

            gr.Markdown("## Monthly Budget Planner")

            with gr.Row():
                month = gr.Textbox(
                    label="Month (YYYY-MM)",
                    value=date.today().strftime("%Y-%m")
                )

                budget_cat = gr.Dropdown(
                    [
                        "Food", "Transport", "Shopping", "Bills",
                        "Education", "Health", "Entertainment", "Other"
                    ],
                    value="Food",
                    label="Category"
                )

                budget_amount = gr.Number(label="Budget Amount (₹)")

            budget_save = gr.Button("💾 Save Budget", variant="primary")
            budget_status = gr.Markdown()

            budget_table = gr.Dataframe(value=budget_report())

            budget_save.click(
                add_budget,
                inputs=[month, budget_cat, budget_amount],
                outputs=[budget_status, budget_table]
            )

            budget_refresh = gr.Button("Refresh Budget")
            budget_refresh.click(budget_report, outputs=budget_table)

        # INSIGHTS
        with gr.Tab("🧠 AI Insights"):

            gr.Markdown("## Smart Financial Analysis")

            insight_btn = gr.Button(
                "✨ GENERATE INSIGHTS",
                variant="primary"
            )

            insight_output = gr.Markdown()

            insight_btn.click(
                insights,
                outputs=insight_output
            )

        # REPORTS
        with gr.Tab("📁 Reports"):

            gr.Markdown("## Download Financial Report")

            export_btn = gr.Button(
                "📥 EXPORT CSV",
                variant="primary"
            )

            file_out = gr.File(label="Your CSV Report")

            export_btn.click(
                export_csv,
                outputs=file_out
            )


print("FinSight AI is starting...")

app.launch(
    inline=True,
    share=False,
    show_error=True
)

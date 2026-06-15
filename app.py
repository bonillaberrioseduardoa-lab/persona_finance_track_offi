import streamlit as st
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime, date
import plotly.express as px
import plotly.graph_objects as go
import uuid

st.set_page_config(page_title="Personal Finance Tracker Pro", page_icon="💰", layout="wide")

SHEET_NAME = "Personal Finance Tracker"
SCOPES = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]

HEADERS = {
    "Transactions": ["ID", "Date", "Type", "Category", "Amount", "Description", "Payment Method", "Month", "Year", "Month Label", "Submitted At"],
    "Fixed Expenses": ["ID", "Name", "Category", "Amount", "Due Day", "Active", "Notes", "Submitted At"],
    "Categories": ["Category", "Type"],
    "Budgets": ["ID", "Month Label", "Category", "Budget Amount", "Submitted At"],
    "Savings Goals": ["ID", "Goal Name", "Target Amount", "Current Amount", "Deadline", "Notes", "Submitted At"],
}

DEFAULT_CATEGORIES = [
    ["Food", "Expense"], ["Gas", "Expense"], ["Rent", "Expense"], ["Phone", "Expense"],
    ["Car", "Expense"], ["Insurance", "Expense"], ["Credit Card", "Expense"],
    ["Subscriptions", "Expense"], ["Entertainment", "Expense"], ["Health", "Expense"],
    ["University", "Expense"], ["Pet", "Expense"], ["Savings", "Expense"],
    ["Investment", "Expense"], ["Other", "Expense"], ["Salary", "Income"],
    ["Business", "Income"], ["Refund", "Income"], ["Scholarship", "Income"], ["Other Income", "Income"],
]

@st.cache_resource(show_spinner=False)
def connect_spreadsheet():
    creds = Credentials.from_service_account_info(st.secrets["gcp_service_account"], scopes=SCOPES)
    client = gspread.authorize(creds)
    return client.open(SHEET_NAME)

def get_or_create_worksheet(name: str):
    spreadsheet = connect_spreadsheet()
    try:
        ws = spreadsheet.worksheet(name)
    except gspread.WorksheetNotFound:
        ws = spreadsheet.add_worksheet(title=name, rows=2000, cols=30)
        ws.append_row(HEADERS[name])
        if name == "Categories":
            ws.append_rows(DEFAULT_CATEGORIES)
        return ws
    values = ws.get_all_values()
    if not values:
        ws.append_row(HEADERS[name])
        if name == "Categories":
            ws.append_rows(DEFAULT_CATEGORIES)
    return ws

@st.cache_data(ttl=120, show_spinner=False)
def read_sheet(name: str) -> pd.DataFrame:
    ws = get_or_create_worksheet(name)
    return pd.DataFrame(ws.get_all_records())

def append_to_sheet(name: str, row: list):
    get_or_create_worksheet(name).append_row(row)
    st.cache_data.clear()

def money(value) -> str:
    try:
        return f"${float(value):,.2f}"
    except Exception:
        return "$0.00"

def percent(value) -> str:
    try:
        return f"{float(value):.1f}%"
    except Exception:
        return "0.0%"

def prepare_transactions() -> pd.DataFrame:
    df = read_sheet("Transactions")
    if df.empty:
        return df
    for col in HEADERS["Transactions"]:
        if col not in df.columns:
            df[col] = ""
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df["Amount"] = pd.to_numeric(df["Amount"], errors="coerce").fillna(0)
    df["Month Label"] = df["Date"].dt.strftime("%Y-%m")
    df["Month"] = df["Date"].dt.month
    df["Year"] = df["Date"].dt.year
    return df.dropna(subset=["Date"])

def get_categories(kind: str) -> list:
    try:
        df = read_sheet("Categories")
        if df.empty or "Category" not in df.columns or "Type" not in df.columns:
            return ["Other"]
        cats = df[df["Type"] == kind]["Category"].dropna().astype(str).tolist()
        return cats if cats else ["Other"]
    except Exception:
        return ["Other"]

def get_fixed_expenses() -> pd.DataFrame:
    df = read_sheet("Fixed Expenses")
    if df.empty:
        return df
    if "Amount" in df.columns:
        df["Amount"] = pd.to_numeric(df["Amount"], errors="coerce").fillna(0)
    return df

def get_budgets() -> pd.DataFrame:
    df = read_sheet("Budgets")
    if df.empty:
        return df
    if "Budget Amount" in df.columns:
        df["Budget Amount"] = pd.to_numeric(df["Budget Amount"], errors="coerce").fillna(0)
    return df

def get_goals() -> pd.DataFrame:
    df = read_sheet("Savings Goals")
    if df.empty:
        return df
    if "Target Amount" in df.columns:
        df["Target Amount"] = pd.to_numeric(df["Target Amount"], errors="coerce").fillna(0)
    if "Current Amount" in df.columns:
        df["Current Amount"] = pd.to_numeric(df["Current Amount"], errors="coerce").fillna(0)
    return df

st.sidebar.title("💰 Finance Tracker Pro")
st.sidebar.caption("Google Sheets storage")
menu = st.sidebar.radio("Menu", ["Dashboard", "Add Transaction", "Fixed Expenses", "Budgets", "Savings Goals", "Analytics", "History", "Settings"])
if st.sidebar.button("🔄 Refresh data"):
    st.cache_data.clear()
    st.rerun()

try:
    if menu == "Dashboard":
        st.title("📊 Executive Financial Dashboard")
        df = prepare_transactions()
        if df.empty:
            st.info("No transactions registered yet. Go to Add Transaction to start.")
        else:
            months = sorted(df["Month Label"].dropna().unique(), reverse=True)
            selected_month = st.selectbox("Select Month", months)
            month_df = df[df["Month Label"] == selected_month]
            income = month_df[month_df["Type"] == "Income"]["Amount"].sum()
            expenses = month_df[month_df["Type"] == "Expense"]["Amount"].sum()
            balance = income - expenses
            savings_rate = (balance / income * 100) if income > 0 else 0
            fixed_df = get_fixed_expenses()
            fixed_total = 0
            if not fixed_df.empty and "Active" in fixed_df.columns:
                fixed_total = fixed_df[fixed_df["Active"] == "Yes"]["Amount"].sum()
            variable_expenses = max(expenses - fixed_total, 0)
            col1, col2, col3, col4, col5 = st.columns(5)
            col1.metric("Income", money(income)); col2.metric("Expenses", money(expenses)); col3.metric("Balance", money(balance)); col4.metric("Savings Rate", percent(savings_rate)); col5.metric("Fixed Expenses", money(fixed_total))
            st.divider()
            expense_df = month_df[month_df["Type"] == "Expense"]
            if not expense_df.empty:
                category_summary = expense_df.groupby("Category")["Amount"].sum().reset_index().sort_values("Amount", ascending=False)
                left, right = st.columns(2)
                with left:
                    st.subheader("Expenses by Category")
                    st.plotly_chart(px.bar(category_summary, x="Category", y="Amount", text_auto=".2s", title="Monthly Spending by Category"), use_container_width=True)
                with right:
                    st.subheader("Expense Distribution")
                    st.plotly_chart(px.pie(category_summary, names="Category", values="Amount", title="Expense Share"), use_container_width=True)
                st.subheader("Fixed vs Variable Expenses")
                fv_df = pd.DataFrame({"Expense Type": ["Fixed", "Variable"], "Amount": [fixed_total, variable_expenses]})
                st.plotly_chart(px.pie(fv_df, names="Expense Type", values="Amount"), use_container_width=True)
            daily_summary = month_df.groupby(["Date", "Type"])["Amount"].sum().reset_index().sort_values("Date")
            if not daily_summary.empty:
                st.subheader("Daily Cash Flow")
                st.plotly_chart(px.line(daily_summary, x="Date", y="Amount", color="Type", markers=True, title="Daily Income vs Expenses"), use_container_width=True)
            st.subheader("Monthly Transactions")
            st.dataframe(month_df.sort_values("Date", ascending=False), use_container_width=True)

    elif menu == "Add Transaction":
        st.title("➕ Add Income or Expense")
        with st.form("transaction_form", clear_on_submit=True):
            trans_date = st.date_input("Date", date.today())
            trans_type = st.selectbox("Type", ["Expense", "Income"])
            category = st.selectbox("Category", get_categories(trans_type))
            amount = st.number_input("Amount", min_value=0.01, step=0.01, format="%.2f")
            description = st.text_input("Description")
            payment_method = st.selectbox("Payment Method", ["Cash", "Debit Card", "Credit Card", "ATH Móvil", "Bank Transfer", "Other"])
            submitted = st.form_submit_button("Save Transaction")
            if submitted:
                append_to_sheet("Transactions", [str(uuid.uuid4())[:8], str(trans_date), trans_type, category, float(amount), description, payment_method, trans_date.month, trans_date.year, trans_date.strftime("%Y-%m"), datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
                st.success("Transaction saved successfully.")

    elif menu == "Fixed Expenses":
        st.title("📌 Fixed Monthly Expenses")
        with st.form("fixed_expense_form", clear_on_submit=True):
            name = st.text_input("Expense Name")
            category = st.selectbox("Category", get_categories("Expense"))
            amount = st.number_input("Monthly Amount", min_value=0.01, step=0.01, format="%.2f")
            due_day = st.number_input("Due Day", min_value=1, max_value=31, step=1)
            active = st.selectbox("Active", ["Yes", "No"])
            notes = st.text_area("Notes")
            submitted = st.form_submit_button("Save Fixed Expense")
            if submitted:
                append_to_sheet("Fixed Expenses", [str(uuid.uuid4())[:8], name, category, float(amount), int(due_day), active, notes, datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
                st.success("Fixed expense saved successfully.")
        st.divider(); st.subheader("Current Fixed Expenses")
        fixed_df = get_fixed_expenses()
        if fixed_df.empty:
            st.info("No fixed expenses registered yet.")
        else:
            st.dataframe(fixed_df, use_container_width=True)
            st.metric("Total Active Fixed Expenses", money(fixed_df[fixed_df["Active"] == "Yes"]["Amount"].sum()))

    elif menu == "Budgets":
        st.title("🎯 Monthly Budgets")
        with st.form("budget_form", clear_on_submit=True):
            month_label = st.text_input("Month", value=datetime.now().strftime("%Y-%m"))
            category = st.selectbox("Category", get_categories("Expense"))
            budget_amount = st.number_input("Budget Amount", min_value=0.01, step=0.01, format="%.2f")
            submitted = st.form_submit_button("Save Budget")
            if submitted:
                append_to_sheet("Budgets", [str(uuid.uuid4())[:8], month_label, category, float(budget_amount), datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
                st.success("Budget saved successfully.")
        st.divider(); st.subheader("Budget Performance")
        budgets_df = get_budgets(); transactions_df = prepare_transactions()
        if budgets_df.empty or transactions_df.empty:
            st.info("No budget comparison available yet.")
        else:
            budget_months = sorted(budgets_df["Month Label"].dropna().unique(), reverse=True)
            selected_budget_month = st.selectbox("Select Budget Month", budget_months)
            budget_month_df = budgets_df[budgets_df["Month Label"] == selected_budget_month]
            spent_df = transactions_df[(transactions_df["Month Label"] == selected_budget_month) & (transactions_df["Type"] == "Expense")]
            spent_summary = spent_df.groupby("Category")["Amount"].sum().reset_index().rename(columns={"Amount": "Spent"})
            comparison = budget_month_df.merge(spent_summary, on="Category", how="left")
            comparison["Spent"] = comparison["Spent"].fillna(0)
            comparison["Remaining"] = comparison["Budget Amount"] - comparison["Spent"]
            comparison["Used %"] = (comparison["Spent"] / comparison["Budget Amount"] * 100).round(1)
            st.dataframe(comparison, use_container_width=True)
            st.plotly_chart(px.bar(comparison, x="Category", y=["Budget Amount", "Spent"], barmode="group", title="Budget vs Actual Spending"), use_container_width=True)

    elif menu == "Savings Goals":
        st.title("🏦 Savings Goals")
        with st.form("goal_form", clear_on_submit=True):
            goal_name = st.text_input("Goal Name", placeholder="Example: Emergency Fund")
            target_amount = st.number_input("Target Amount", min_value=0.01, step=0.01, format="%.2f")
            current_amount = st.number_input("Current Amount", min_value=0.00, step=0.01, format="%.2f")
            deadline = st.date_input("Deadline", date.today())
            notes = st.text_area("Notes")
            submitted = st.form_submit_button("Save Goal")
            if submitted:
                append_to_sheet("Savings Goals", [str(uuid.uuid4())[:8], goal_name, float(target_amount), float(current_amount), str(deadline), notes, datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
                st.success("Savings goal saved successfully.")
        st.divider(); goals_df = get_goals()
        if goals_df.empty:
            st.info("No savings goals registered yet.")
        else:
            goals_df["Progress %"] = (goals_df["Current Amount"] / goals_df["Target Amount"] * 100).round(1)
            st.dataframe(goals_df, use_container_width=True)
            for _, row in goals_df.iterrows():
                st.subheader(row["Goal Name"])
                progress = min(row["Progress %"] / 100, 1.0)
                st.progress(progress)
                st.write(f"{money(row['Current Amount'])} of {money(row['Target Amount'])} ({row['Progress %']}%)")

    elif menu == "Analytics":
        st.title("📈 Financial Analytics")
        df = prepare_transactions()
        if df.empty:
            st.info("No data available yet.")
        else:
            monthly_summary = df.groupby(["Month Label", "Type"])["Amount"].sum().reset_index()
            pivot = monthly_summary.pivot(index="Month Label", columns="Type", values="Amount").fillna(0)
            if "Income" not in pivot.columns: pivot["Income"] = 0
            if "Expense" not in pivot.columns: pivot["Expense"] = 0
            pivot["Balance"] = pivot["Income"] - pivot["Expense"]
            pivot["Savings Rate %"] = (pivot["Balance"] / pivot["Income"].replace(0, pd.NA) * 100).fillna(0).round(1)
            pivot = pivot.reset_index()
            st.subheader("Monthly Income, Expenses, and Balance")
            fig = go.Figure()
            fig.add_trace(go.Bar(x=pivot["Month Label"], y=pivot["Income"], name="Income"))
            fig.add_trace(go.Bar(x=pivot["Month Label"], y=pivot["Expense"], name="Expense"))
            fig.add_trace(go.Scatter(x=pivot["Month Label"], y=pivot["Balance"], name="Balance", mode="lines+markers"))
            fig.update_layout(barmode="group", title="Monthly Financial Performance")
            st.plotly_chart(fig, use_container_width=True)
            st.subheader("Monthly Summary Table")
            st.dataframe(pivot, use_container_width=True)
            st.subheader("All-Time Spending by Category")
            all_time = df[df["Type"] == "Expense"].groupby("Category")["Amount"].sum().reset_index().sort_values("Amount", ascending=False)
            st.plotly_chart(px.bar(all_time, x="Category", y="Amount", title="All-Time Spending"), use_container_width=True)

    elif menu == "History":
        st.title("📚 Transaction History")
        df = prepare_transactions()
        if df.empty:
            st.info("No transactions registered yet.")
        else:
            c1, c2, c3 = st.columns(3)
            type_filter = c1.selectbox("Type", ["All", "Income", "Expense"])
            month_filter = c2.selectbox("Month", ["All"] + sorted(df["Month Label"].dropna().unique(), reverse=True))
            category_filter = c3.selectbox("Category", ["All"] + sorted(df["Category"].dropna().unique()))
            filtered = df.copy()
            if type_filter != "All": filtered = filtered[filtered["Type"] == type_filter]
            if month_filter != "All": filtered = filtered[filtered["Month Label"] == month_filter]
            if category_filter != "All": filtered = filtered[filtered["Category"] == category_filter]
            st.dataframe(filtered.sort_values("Date", ascending=False), use_container_width=True)
            csv = filtered.to_csv(index=False).encode("utf-8")
            st.download_button("Download CSV", csv, "personal_finance_transactions.csv", "text/csv")

    elif menu == "Settings":
        st.title("⚙️ Settings")
        st.subheader("Categories")
        st.write("Edit categories directly in Google Sheets, tab: Categories.")
        st.dataframe(read_sheet("Categories"), use_container_width=True)
        st.subheader("Google Sheet tabs used")
        st.write(list(HEADERS.keys()))
        if st.button("Clear app cache"):
            clear_cache()
            st.success("Cache cleared. Refresh the app.")

except Exception as error:
    st.error("The app found an error. Details below:")
    st.exception(error)

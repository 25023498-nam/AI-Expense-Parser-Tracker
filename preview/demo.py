import sys
from functools import partial
from pathlib import Path

# Streamlit adds the entry point's directory to sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from expense_tracker.ui.intake import render_intake
from expense_tracker.ui.shell import run_app
from preview.sample import extract_invoice_batch, extract_invoice_data, load_expenses, save_expense

run_app(
    partial(
        render_intake,
        load_expenses=load_expenses,
        save_expense=save_expense,
        extract_invoice_data=extract_invoice_data,
        extract_invoice_batch=extract_invoice_batch,
        demo=True,
    ),
    load_expenses,
    monthly_path="theo-thang",
    demo=True,
)

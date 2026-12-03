from functools import partial

from expense_tracker.extraction import extract_invoice_batch, extract_invoice_data
from expense_tracker.storage import load_expenses, save_expense
from expense_tracker.ui.intake import render_intake
from expense_tracker.ui.shell import run_app

run_app(
    partial(
        render_intake,
        load_expenses=load_expenses,
        save_expense=save_expense,
        extract_invoice_data=extract_invoice_data,
        extract_invoice_batch=extract_invoice_batch,
    ),
    load_expenses,
)

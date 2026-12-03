import base64
from functools import partial
from pathlib import Path

import streamlit as st

from expense_tracker.ui.reports import categories, invoices, monthly

ASSETS = Path(__file__).resolve().parents[2] / "assets"


def run_app(intake, load_expenses, *, monthly_path="Dashboard", demo=False):
    st.set_page_config(page_title="Sổ chi tiêu", page_icon=":material/receipt_long:", layout="wide")

    page = st.navigation({
        "Hóa đơn": [
            st.Page(intake, title="Nhập hóa đơn", icon=":material/add_a_photo:", default=True),
        ],
        "Dashboard": [
            st.Page(partial(monthly, load_expenses), title="Chi tiêu theo tháng", icon=":material/calendar_month:", url_path=monthly_path),
            st.Page(partial(categories, load_expenses), title="Chi tiêu theo danh mục", icon=":material/donut_large:", url_path="danh-muc"),
            st.Page(partial(invoices, load_expenses), title="Chi tiết hóa đơn", icon=":material/receipt_long:", url_path="hoa-don"),
        ],
    })

    st.html(ASSETS / "style.css")

    if page.url_path == "":
        images = []
        for name in ("light_background.png", "dark_background.png"):
            image = base64.b64encode((ASSETS / "images" / name).read_bytes()).decode("ascii")
            images.append(f'url("data:image/png;base64,{image}")')
        st.html(f"""
            <style>
            .stApp {{
                background-image: {images[st.context.theme.type == "dark"]};
                background-image: light-dark({", ".join(images)});
                background-size: 100% 100%;
                background-position: top center;
                background-repeat: no-repeat;
                background-attachment: fixed;
            }}
            .stMainBlockContainer {{ max-width: 760px; }}
            </style>
        """)

    with st.sidebar:
        st.markdown("**Sổ chi tiêu**")
        if demo:
            st.caption("Bản demo · Dữ liệu mẫu")

    page.run()

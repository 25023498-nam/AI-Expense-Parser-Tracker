import base64
from pathlib import Path

import streamlit as st

from expense_tracker.ui.intake import render_intake
from expense_tracker.ui.reports import categories, invoices, monthly

ASSETS = Path(__file__).resolve().parents[2] / "assets"


def run_app():
    """Cấu hình Streamlit, áp dụng giao diện và chạy trang được chọn.

    Đăng ký trang nhập hóa đơn làm mặc định, nạp CSS dùng chung và đặt ảnh
    nền theo giao diện sáng hoặc tối trên trang nhập.

    Raises:
        OSError: Khi không thể đọc tệp CSS hoặc ảnh nền.
    """
    st.set_page_config(page_title="Sổ chi tiêu", page_icon=":material/receipt_long:", layout="wide")

    page = st.navigation({
        "Hóa đơn": [
            st.Page(render_intake, title="Nhập hóa đơn", icon=":material/add_a_photo:", default=True),
        ],
        "Báo cáo": [
            st.Page(monthly, title="Chi tiêu theo tháng", icon=":material/calendar_month:", url_path="Dashboard"),
            st.Page(categories, title="Chi tiêu theo danh mục", icon=":material/donut_large:", url_path="danh-muc"),
            st.Page(invoices, title="Chi tiết hóa đơn", icon=":material/receipt_long:", url_path="hoa-don"),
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
                background-size: cover;
                background-position: top center;
                background-repeat: no-repeat;
                background-attachment: fixed;
            }}
            .stMainBlockContainer {{ max-width: 840px; }}
            </style>
        """)

    with st.sidebar:
        st.markdown("**Sổ chi tiêu**")

    page.run()

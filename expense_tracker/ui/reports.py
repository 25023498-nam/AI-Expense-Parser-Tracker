import json
from html import escape

import pandas as pd
import streamlit as st

from expense_tracker import storage
from expense_tracker.invoice import CATEGORIES, parse_vnd


def money(amount):
    """Định dạng số tiền theo cách trình bày của báo cáo VND.

    Args:
        amount: Giá trị số cần hiển thị, có thể là số lẻ khi tính trung bình.

    Returns:
        Chuỗi làm tròn đến đơn vị đồng, phân cách hàng nghìn bằng dấu chấm
        và kết thúc bằng ký hiệu đ.
    """
    return f"{amount:,.0f}".replace(",", ".") + " đ"


def expenses():
    """Đọc và chuẩn hóa dữ liệu sổ chi tiêu cho các trang báo cáo.

    Returns:
        DataFrame có tên cửa hàng và danh mục dạng chuỗi, cột ngay kiểu
        datetime đã bỏ phần giờ và cột thang kiểu Period. Ngày trống hoặc
        không đọc được thành NaT.
    """
    frame = storage.load_expenses()
    frame["ten_cua_hang"] = frame["ten_cua_hang"].fillna("").astype(str)
    frame["danh_muc"] = frame["danh_muc"].fillna("Khác").astype(str)
    frame["ngay"] = pd.to_datetime(frame["ngay_thanh_toan"], errors="coerce", format="mixed").dt.normalize()
    frame["thang"] = frame["ngay"].dt.to_period("M")
    return frame


def heading(title, description):
    """Hiển thị tiêu đề và đoạn mô tả ở đầu trang báo cáo.

    Args:
        title: Tiêu đề hiển thị trong phần tử h1.
        description: Nội dung mô tả hiển thị dưới tiêu đề.
    """
    st.html(f'<div class="report-heading"><h1>{title}</h1><p>{description}</p></div>')


def chart(frame, label, title, mark):
    """Vẽ biểu đồ chi tiêu bằng Vega-Lite với màu theo giao diện Streamlit.

    Args:
        frame: DataFrame chứa cột tong_tien và cột nhãn trục ngang.
        label: Tên cột dùng cho trục ngang.
        title: Nhãn trục ngang trong thông tin hiện khi rê chuột lên biểu đồ.
        mark: Kiểu biểu đồ Vega-Lite, dùng bar cho cột hoặc line cho đường.
    """
    frame = frame.assign(tien=frame["tong_tien"].map(money))
    st.vega_lite_chart(frame, {
        "height": 240,
        "background": "transparent",
        "mark": {"type": mark, "color": "#80c9a6" if st.context.theme.type == "dark" else "#287051", **(
            {"cornerRadiusTopLeft": 6, "cornerRadiusTopRight": 6, "size": 28}
            if mark == "bar" else {"point": True}
        )},
        "encoding": {
            "x": {"field": label, "type": "ordinal", "sort": "ascending",
                  "axis": {"title": None, "labelAngle": 0, "labelOverlap": True}},
            "y": {"field": "tong_tien", "type": "quantitative",
                  "axis": {"title": "VND", "format": "~s", "tickCount": 4}},
            "tooltip": [{"field": label, "title": title}, {"field": "tien", "title": "Tổng chi"}],
        },
    }, width="stretch")


def monthly():
    """Hiển thị báo cáo chi tiêu theo năm và tháng được chọn.

    Tính tổng chi, số hóa đơn và trung bình tháng. So sánh tổng chi các tháng
    trong năm và hiển thị diễn biến theo ngày của tháng có hóa đơn. Hóa đơn
    thiếu ngày không được cộng vào báo cáo này.
    """
    heading("Chi tiêu theo tháng", "So sánh các tháng và xem thời điểm phát sinh chi tiêu trong tháng đã chọn.")
    frame = expenses()
    dated = frame.dropna(subset=["thang"])
    if dated.empty:
        st.info("Chưa có hóa đơn có ngày thanh toán.")
        return

    months = pd.period_range(dated["thang"].min(), dated["thang"].max(), freq="M")
    year_filter, month_filter = st.columns(2)
    year = year_filter.selectbox("Năm", sorted({month.year for month in months}, reverse=True))
    options = [month for month in reversed(months) if month.year == year]
    month = month_filter.selectbox("Tháng xem chi tiết", options, format_func=lambda value: value.strftime("%m/%Y"))
    selected = dated[dated["thang"].eq(month)]
    total, count, average = st.columns(3)
    total.container(key="report-total").metric("Tổng chi trong tháng", money(selected["tong_tien"].sum()))
    count.metric("Hóa đơn trong tháng", len(selected))
    average.metric("Trung bình mỗi hóa đơn", money(selected["tong_tien"].mean()) if len(selected) else "—")

    with st.container(key="report"):
        st.markdown(f"## So sánh các tháng trong năm {year}")
        totals = dated.groupby("thang")["tong_tien"].sum().reindex(options, fill_value=0).reset_index()
        totals["nhan"] = totals["thang"].dt.strftime("%m/%Y")
        chart(totals[["nhan", "tong_tien"]], "nhan", "Tháng", "bar")
        with st.expander(f"Chi tiêu theo ngày trong tháng {month.strftime('%m/%Y')}"):
            if selected.empty:
                st.info("Tháng này chưa có hóa đơn.")
            else:
                days = pd.date_range(month.start_time, month.end_time.normalize())
                daily = selected.groupby("ngay")["tong_tien"].sum().reindex(days, fill_value=0)
                daily = daily.rename_axis("ngay").reset_index()
                daily["nhan"] = daily["ngay"].dt.strftime("%d/%m")
                chart(daily[["nhan", "tong_tien"]], "nhan", "Ngày", "line")

    missing = frame["ngay"].isna().sum()
    if missing:
        st.caption(f"{missing} hóa đơn chưa có ngày xuất hiện trong Chi tiết hóa đơn và thống kê danh mục mọi thời điểm.")


def categories():
    """Hiển thị cơ cấu chi tiêu theo danh mục trong kỳ người dùng chọn.

    Cho phép xem một tháng có dữ liệu hoặc mọi thời điểm. Vẽ biểu đồ tròn
    và bảng xếp hạng cho danh mục có tổng chi dương. Báo cáo mọi thời điểm
    tính cả hóa đơn chưa có ngày.
    """
    heading("Chi tiêu theo danh mục", "Xem khoản chi nào chiếm phần lớn trong sổ.")
    frame = expenses()
    months = sorted(frame["thang"].dropna().unique(), reverse=True)
    month = st.selectbox("Kỳ báo cáo", [None, *months],
                         format_func=lambda value: "Mọi thời điểm" if value is None else value.strftime("%m/%Y"))
    selected = frame if month is None else frame[frame["thang"].eq(month)]
    totals = selected.groupby("danh_muc")["tong_tien"].sum().sort_values(ascending=False)
    totals = totals[totals > 0]
    total = totals.sum()
    st.container(key="report-total").metric("Tổng chi trong kỳ", money(selected["tong_tien"].sum()))
    if not total:
        st.info("Kỳ này chưa có khoản chi để hiển thị.")
        return

    rows = []
    for category, amount in totals.items():
        percentage = amount / total * 100
        label = f"{percentage:.1f}".replace(".", ",")
        rows.append(f"""
            <li>
              <div class="category-line"><strong>{escape(category)}</strong>
                <span><b>{money(amount)}</b> · {label}%</span></div>
              <div class="category-track" aria-hidden="true">
                <div class="category-fill" style="width:{percentage:.4f}%"></div></div>
            </li>
        """)
    with st.container(key="report"):
        st.markdown("## Phân bổ theo danh mục")
        circle, ranking = st.tabs([":material/donut_large: Biểu đồ tròn", ":material/bar_chart: Thống kê"])
        with circle:
            data = totals.rename("amount").reset_index()
            data["money"] = data["amount"].map(money)
            data["label"] = [
                f"{name} · {amount / total:.1%}".replace(".", ",")
                for name, amount in totals.items()
            ]
            center_color = "#f4f2e8" if st.context.theme.type == "dark" else "#172c25"
            arc_encoding = {
                "theta": {"field": "amount", "type": "quantitative", "stack": True},
                "order": {"field": "amount", "type": "quantitative", "sort": "descending"},
            }
            arc = {"type": "arc", "innerRadius": 67, "outerRadius": 110,
                   "cornerRadius": 5, "padAngle": 0.02}
            st.vega_lite_chart(data, {
                "height": 440,
                "background": "transparent",
                "layer": [
                    {
                        "mark": arc,
                        "encoding": {
                            **arc_encoding,
                            "color": {
                                "field": "label", "type": "nominal", "sort": data["label"].tolist(),
                                "scale": {"range": ["#62c4a1", "#f2b66f", "#79aede", "#e990a0",
                                                    "#a6b86e", "#d09c76", "#82bec4", "#a6aaa3"]},
                                "legend": {"title": None, "orient": "bottom", "columns": 1,
                                           "labelLimit": 230, "rowPadding": 5},
                            },
                            "tooltip": [{"field": "label", "title": "Danh mục"},
                                        {"field": "money", "title": "Tổng chi"}],
                        },
                    },
                    {
                        "data": {"values": [{}]},
                        "mark": {"type": "text", "text": "Tổng chi", "color": center_color, "dy": -12, "fontSize": 12},
                    },
                    {
                        "data": {"values": [{}]},
                        "mark": {"type": "text", "text": money(total), "color": center_color, "dy": 10,
                                 "fontSize": 15, "fontWeight": "bold", "limit": 126},
                    },
                ],
            }, width="stretch")
        with ranking:
            st.html(f'<ul class="category-list">{"".join(rows)}</ul>')


def invoices():
    """Hiển thị trang tra cứu hóa đơn với bộ lọc, tổng tiền và phân trang.

    Lọc theo khoảng ngày, trạng thái thiếu ngày hoặc chuỗi con trong tên cửa
    hàng. Thống kê toàn bộ kết quả lọc rồi hiển thị tối đa tám hóa đơn mỗi
    trang, theo ngày giảm dần và để hóa đơn chưa có ngày ở cuối.
    """
    heading("Chi tiết hóa đơn", "Chọn khoảng ngày hoặc tìm theo tên cửa hàng. Mở hóa đơn để xem các mặt hàng.")
    frame = expenses()
    mode = st.radio("Tra cứu theo ngày", ["Tất cả", "Khoảng ngày", "Chưa có ngày"], horizontal=True)
    if mode == "Khoảng ngày":
        dated = frame.dropna(subset=["ngay"])
        if dated.empty:
            st.info("Chưa có hóa đơn có ngày thanh toán.")
            return
        first, last = dated["ngay"].min().date(), dated["ngay"].max().date()
        period = st.date_input("Từ ngày – đến ngày", (first, last), min_value=first, max_value=last,
                               format="DD/MM/YYYY")
        if len(period) != 2:
            st.info("Chọn ngày bắt đầu và ngày kết thúc.")
            return
        frame = dated[dated["ngay"].dt.date.between(*period)]
    if mode == "Chưa có ngày":
        frame = frame[frame["ngay"].isna()]
    search = st.text_input("Tên cửa hàng", placeholder="Ví dụ · Nhà sách").strip()
    if search:
        frame = frame[frame["ten_cua_hang"].fillna("").str.casefold().str.contains(search.casefold(), regex=False)]

    count, total = st.columns(2)
    count.metric("Hóa đơn tìm thấy", len(frame))
    total.container(key="report-total").metric("Tổng tiền", money(frame["tong_tien"].sum()))
    if frame.empty:
        st.info("Không tìm thấy hóa đơn phù hợp.")
        return

    frame = frame.sort_values("ngay", ascending=False, na_position="last")
    per_page = 8
    with st.container(key="report"):
        st.markdown("## Hóa đơn tìm thấy")
        page_count = (len(frame) + per_page - 1) // per_page
        page = st.selectbox("Trang kết quả", range(1, page_count + 1),
                            format_func=lambda value: f"{value} / {page_count}") if page_count > 1 else 1
        for row in frame.iloc[(page - 1) * per_page:page * per_page].itertuples():
            _render_invoice_details(row)


def _render_invoice_details(row):
    """Hiển thị một hóa đơn, các mặt hàng và tùy chọn mở biểu mẫu quản lý.

    Dùng danh sách rỗng nếu JSON của các mặt hàng không đọc được hoặc sai
    cấu trúc. Chỉ hiện mặt hàng có tên và dùng nhãn riêng khi giá thiếu hoặc sai.

    Args:
        row: Hàng từ DataFrame báo cáo, gồm ID, ngày đã chuẩn hóa, tên cửa
            hàng, tổng tiền, danh mục và danh sách mặt hàng dạng JSON nếu có.
    """
    date = row.ngay.strftime("%d/%m/%Y") if pd.notna(row.ngay) else "Chưa có ngày"
    with st.expander(f"{row.ten_cua_hang or 'Chưa có tên'} · {money(row.tong_tien)}"):
        st.caption(f"{date} · {row.danh_muc}")
        try:
            items = json.loads(getattr(row, "danh_sach_mon", None) or "[]")
        except (TypeError, ValueError):
            items = []
        if isinstance(items, list):
            items = [item for item in items if isinstance(item, dict) and item.get("ten_mon")]
        else:
            items = []
        if not items:
            st.write("Hóa đơn chưa có danh sách mặt hàng.")
        else:
            for item in items:
                amount = parse_vnd(item.get("gia"))
                price = money(amount) if amount is not None else "Chưa có giá"
                st.text(f'{item["ten_mon"]} · {price}')

        if st.toggle("Sửa hoặc xóa", key=f"manage_{row.invoice_id}"):
            manage_invoice(row)


def manage_invoice(row):
    """Hiển thị biểu mẫu sửa hóa đơn và nút xóa có bước xác nhận.

    Hiển thị lỗi kiểm tra dữ liệu hoặc ghi tệp ngay trong trang. Chạy lại
    trang sau khi lưu thay đổi hoặc xóa thành công để cập nhật kết quả.

    Args:
        row: Hàng hóa đơn chứa ID, tên cửa hàng, ngày thanh toán, tổng tiền
            và danh mục dùng làm giá trị ban đầu của biểu mẫu.
    """
    with st.form(f"edit_{row.invoice_id}"):
        name = st.text_input("Cửa hàng hoặc dịch vụ", value=row.ten_cua_hang)
        day = st.text_input("Ngày thanh toán (YYYY-MM-DD)", value=row.ngay_thanh_toan or "")
        amount = st.text_input("Tổng tiền (đ)", value=str(row.tong_tien))
        category = st.selectbox("Danh mục", CATEGORIES,
                                index=CATEGORIES.index(row.danh_muc) if row.danh_muc in CATEGORIES else 7)
        save = st.form_submit_button("Lưu thay đổi")
    confirmed = st.checkbox("Tôi muốn xóa hóa đơn này", key=f"confirm_{row.invoice_id}")
    delete = st.button("Xóa hóa đơn", key=f"delete_{row.invoice_id}", disabled=not confirmed)
    if save or delete:
        try:
            changes = dict(ten_cua_hang=name, ngay_thanh_toan=day, tong_tien=amount, danh_muc=category)
            storage.change_invoice(row.invoice_id, None if delete else changes)
        except ValueError as error:
            st.error(str(error))
        except OSError:
            st.error("Không thể cập nhật sổ. Hãy đóng tệp CSV nếu đang mở và thử lại.")
        else:
            st.rerun()

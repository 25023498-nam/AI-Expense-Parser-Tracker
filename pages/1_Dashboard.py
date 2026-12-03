import pandas as pd
import streamlit as st

from utils.data_core import load_expenses


def dinh_dang_tien(so):
    """Hiển thị số tiền kiểu Việt Nam: 215000 -> 215.000 đ"""
    return f"{so:,.0f}".replace(",", ".") + " đ"


def ve_bieu_do_cot(du_lieu, truong_x, thu_tu, goc_nhan):
    st.vega_lite_chart(
        du_lieu,
        {
            "mark": {"type": "bar", "tooltip": True},
            "encoding": {
                "x": {
                    "field": truong_x,
                    "type": "ordinal",
                    "sort": thu_tu,
                    "axis": {"labelAngle": goc_nhan, "labelOverlap": "greedy", "title": None},
                },
                "color": {
                    "field": truong_x,
                    "type": "nominal",
                    "scale": {"scheme": "tableau20"},
                    "legend": None,
                },
                "y": {"field": "tong_tien", "type": "quantitative", "title": None},
            },
        },
    )


st.set_page_config(page_title="Dashboard chi tiêu", page_icon="📊")
st.title("📊 Dashboard chi tiêu")

# ---------- Bước 1: đọc sổ và làm sạch ----------

df = load_expenses()

if df.empty:
    st.info("Chưa có hóa đơn nào. Hãy nhập hóa đơn ở trang chính.")
    st.stop()

df["ngay"] = pd.to_datetime(df["ngay_thanh_toan"], errors="coerce", format="mixed")

# Tạo bảng phụ chỉ gồm các hóa đơn có ngày hợp lệ
df_co_ngay = df.dropna(subset=["ngay"]).copy()

# Tạo cột tháng cho biểu đồ
df_co_ngay["thang"] = df_co_ngay["ngay"].dt.strftime("%Y-%m")


# ---------- Bước 2: con số tóm tắt ----------
c1, c2, c3 = st.columns(3)
c1.metric("Tổng chi", dinh_dang_tien(df["tong_tien"].sum()))
c2.metric("Số hóa đơn", len(df))
c3.metric("Trung bình mỗi hóa đơn", dinh_dang_tien(df["tong_tien"].mean()))
so_hoa_don_thieu_ngay = len(df) - len(df_co_ngay)
if so_hoa_don_thieu_ngay:
    st.caption(
        f"{so_hoa_don_thieu_ngay} hóa đơn chưa có ngày hợp lệ. "
        "Các hóa đơn này vẫn được tính vào tổng chi và thống kê theo danh mục."
    )

# ---------- Bước 3: biểu đồ theo tháng ----------
st.subheader("Chi tiêu theo tháng")

if df_co_ngay.empty:
    st.info("Chưa có hóa đơn nào có ngày hợp lệ.")
else:
    theo_thang = df_co_ngay.groupby("thang", as_index=False)["tong_tien"].sum()
    ve_bieu_do_cot(theo_thang, "thang", "ascending", 0)


# ---------- Bước 4: biểu đồ theo ngày ----------
st.subheader("Chi tiêu theo ngày")

if df_co_ngay.empty:
    st.info("Chưa có hóa đơn nào có ngày hợp lệ.")
else:
    theo_ngay = (
        df_co_ngay.groupby("ngay")["tong_tien"]
        .sum()
        .sort_index()
    )
    st.line_chart(theo_ngay)

# ---------- Bước 5: biểu đồ theo danh mục ----------
st.subheader("Chi tiêu theo danh mục")
theo_dm = df.groupby("danh_muc", as_index=False)["tong_tien"].sum()
theo_dm = theo_dm.loc[theo_dm["tong_tien"] > 0].sort_values("tong_tien", ascending=False).copy()

if theo_dm.empty:
    st.info("Chưa có khoản chi dương để hiển thị theo danh mục.")
else:
    theo_dm["ty_le"] = theo_dm["tong_tien"] / theo_dm["tong_tien"].sum()
    ty_le_hien_thi = theo_dm["ty_le"].map("{:.1%}".format).str.replace(".", ",", regex=False)
    theo_dm["nhan"] = theo_dm["danh_muc"] + " (" + ty_le_hien_thi + ")"
    theo_dm["tien_hien_thi"] = theo_dm["tong_tien"].apply(dinh_dang_tien)
    st.vega_lite_chart(
        theo_dm,
        {
            "height": 320,
            "mark": {"type": "arc", "innerRadius": 72, "padAngle": 0.025, "cornerRadius": 5},
            "encoding": {
                "theta": {"field": "tong_tien", "type": "quantitative", "stack": True},
                "color": {
                    "field": "nhan",
                    "type": "nominal",
                    "sort": theo_dm["nhan"].tolist(),
                    "scale": {"scheme": "tableau20"},
                    "legend": {"orient": "bottom", "title": None, "labelLimit": 240},
                },
                "order": {"field": "tong_tien", "type": "quantitative", "sort": "descending"},
                "tooltip": [
                    {"field": "danh_muc", "type": "nominal", "title": "Danh mục"},
                    {"field": "tien_hien_thi", "type": "nominal", "title": "Tổng chi"},
                    {"field": "ty_le", "type": "quantitative", "title": "Tỷ lệ", "format": ".1%"},
                ],
            },
        },
    )

# ---------- Bước 6: bảng chi tiết ----------
st.subheader("Chi tiết từng hóa đơn")

df["ngay_hien_thi"] = (df["ngay"].dt.strftime("%Y-%m-%d").fillna("Chưa có ngày"))

bang = (
    df.sort_values("ngay", ascending=False, na_position="last")
    [["ngay_hien_thi", "ten_cua_hang", "tong_tien", "danh_muc"]]
    .rename(columns={
        "ngay_hien_thi": "Ngày",
        "ten_cua_hang": "Cửa hàng/Đơn vị",
        "tong_tien": "Tổng tiền",
        "danh_muc": "Danh mục",
    })
)

bang["Tổng tiền"] = bang["Tổng tiền"].apply(dinh_dang_tien)

HOA_DON_MOI_LUOT = 10
KHOA_SO_DONG = "dashboard_visible_invoice_count"
if KHOA_SO_DONG not in st.session_state:
    st.session_state[KHOA_SO_DONG] = HOA_DON_MOI_LUOT


def xem_them_hoa_don():
    st.session_state[KHOA_SO_DONG] += HOA_DON_MOI_LUOT


bang_hien_thi = bang.head(st.session_state[KHOA_SO_DONG])
st.dataframe(
    bang_hien_thi,
    hide_index=True,
    height=35 * (len(bang_hien_thi) + 1) + 3,
)
if len(bang_hien_thi) < len(bang):
    st.button("Xem thêm", on_click=xem_them_hoa_don)

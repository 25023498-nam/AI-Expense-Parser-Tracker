from hashlib import sha256

import pandas as pd
import streamlit as st

from expense_tracker import extraction, storage
from expense_tracker.invoice import CATEGORIES, MAX_VND, parse_payment_date, parse_vnd

MAX_IMAGES_PER_REQUEST = 5
DUPLICATE_MESSAGE = "Ảnh này đã được dùng cho một hóa đơn đã lưu."
SAVE_ERROR = "Chưa lưu được hóa đơn. Hãy đóng sổ CSV nếu đang mở rồi thử lại."


def review_invoice(image_hash, draft, drafts):
    col1, col2 = st.columns(2, vertical_alignment="bottom")
    ten = col1.text_input("Tên cửa hàng", value=str(draft.get("ten_cua_hang") or ""), key=f"store_{image_hash}")
    ngay = col2.text_input(
        "Ngày thanh toán (YYYY-MM-DD)",
        value=draft["ngay_thanh_toan"] or "",
        help="Nhập hoặc sửa ngày theo hóa đơn. Có thể để trống nếu không xác định được.",
        key=f"date_{image_hash}",
    )
    col1, col2 = st.columns(2, vertical_alignment="bottom")
    tong = col1.number_input(
        "Tổng tiền (đ)", min_value=0, max_value=MAX_VND, step=1, value=draft["tong_tien"],
        key=f"total_{image_hash}"
    )
    danh_muc = col2.selectbox(
        "Danh mục",
        CATEGORIES,
        index=CATEGORIES.index(draft["danh_muc"]),
        key=f"category_{image_hash}",
    )

    st.markdown("**Danh sách món** (sửa, thêm hoặc xóa dòng được)")
    items_df = pd.DataFrame(draft["danh_sach_mon"], columns=["ten_mon", "gia"]).astype(
        {"ten_mon": "string", "gia": "Int64"}
    )
    items = st.data_editor(
        items_df,
        column_config={"ten_mon": "Tên món", "gia": st.column_config.NumberColumn("Giá (đ)", min_value=0, step=1)},
        num_rows="dynamic",
        key=f"items_{image_hash}",
    )

    if tong is None:
        st.warning("Tổng tiền còn thiếu. Hãy đối chiếu với số tiền phải trả trên ảnh.")
    try:
        if parse_payment_date(ngay) is None:
            st.caption("Ngày thanh toán còn trống. Hóa đơn sẽ chưa xuất hiện trong báo cáo tháng.")
    except ValueError as error:
        st.warning(f"Kiểm tra ngày thanh toán: {error}")
    prices = items.loc[items["ten_mon"].fillna("").str.strip().ne(""), "gia"]
    if prices.isna().any():
        st.warning("Danh sách món có dòng thiếu giá. Hãy kiểm tra ảnh gốc.")
    elif len(prices) and tong is not None and sum(map(int, prices)) != tong:
        st.warning("Tổng giá các món khác tổng tiền hóa đơn. Hãy kiểm tra giảm giá, thuế hoặc phí trước khi lưu.")

    # ---------- Bước 3: kiểm tra và lưu ----------
    if st.button("Xác nhận và lưu", type="primary", key=f"save_{image_hash}"):
        mon = []
        for ten_mon, gia in items.dropna(subset=["ten_mon"]).itertuples(index=False, name=None):
            ten_mon = str(ten_mon).strip()
            if not ten_mon:
                continue
            amount = parse_vnd(gia)
            if pd.notna(gia) and amount is None:
                st.error(f"Giá của món {ten_mon} phải là số nguyên VND không âm.")
                return
            mon.append({"ten_mon": ten_mon, "gia": amount})

        # Dữ liệu chuẩn bị lưu
        hoa_don_moi = {
            "ngay_thanh_toan": ngay,
            "ten_cua_hang": ten,
            "tong_tien": tong,
            "danh_muc": danh_muc,
            "danh_sach_mon": mon,
            "image_hash": image_hash,
        }

        # Ghi thật vào CSV
        try:
            storage.save_expense(hoa_don_moi)
        except storage.DuplicateImageError:
            st.warning(DUPLICATE_MESSAGE)
        except ValueError as error:
            st.error(str(error))
        except OSError:
            st.error(SAVE_ERROR)
        else:
            drafts.pop(image_hash, None)
            st.success("Đã lưu hóa đơn vào sổ.")


def save_manual_invoice():
    state = st.session_state
    day = state.manual_day
    try:
        storage.save_expense({
            "ten_cua_hang": state.manual_name,
            "ngay_thanh_toan": day.isoformat() if day else None,
            "tong_tien": state.manual_amount,
            "danh_muc": state.manual_category,
        })
    except ValueError as error:
        state.manual_error = str(error)
    except OSError:
        state.manual_error = SAVE_ERROR
    else:
        for key in ("manual_name", "manual_day", "manual_amount", "manual_category"):
            del state[key]
        state.manual_saved = True


def render_manual_invoice():
    with st.form("manual_invoice"):
        st.text_input("Cửa hàng hoặc dịch vụ", placeholder="Ví dụ: Grab", key="manual_name")
        st.number_input("Tổng tiền (đ)", value=None, min_value=0, max_value=MAX_VND,
                        step=1, key="manual_amount")
        st.date_input("Ngày thanh toán (có thể để trống)", value=None,
                      format="DD/MM/YYYY", key="manual_day")
        st.selectbox("Danh mục", CATEGORIES, index=CATEGORIES.index("Khác"), key="manual_category")
        st.form_submit_button("Lưu hóa đơn", type="primary", on_click=save_manual_invoice)
    error = st.session_state.pop("manual_error", None)
    if error:
        st.error(error)
    if st.session_state.pop("manual_saved", False):
        st.success("Đã lưu hóa đơn vào sổ.")


def render_photo_invoice():
    uploads = st.file_uploader(
        f"Chọn ảnh PNG, JPG hoặc JPEG (tối đa {MAX_IMAGES_PER_REQUEST} ảnh)",
        type=["png", "jpg", "jpeg"],
        accept_multiple_files=True,
    )
    vuot_gioi_han = len(uploads) > MAX_IMAGES_PER_REQUEST
    if vuot_gioi_han:
        st.warning(f"Vui lòng bỏ bớt ảnh đã chọn để còn tối đa {MAX_IMAGES_PER_REQUEST} ảnh.")
    saved_hashes = set(storage.load_expenses()["image_hash"].dropna()) if uploads else set()
    selected = {}
    for uploaded in uploads:
        image_hash = sha256(uploaded.getbuffer()).hexdigest()
        if image_hash in saved_hashes:
            st.warning(f"{uploaded.name} — {DUPLICATE_MESSAGE}")
        elif image_hash in selected:
            st.warning(f"{uploaded.name} — Ảnh trùng trong lượt tải lên.")
        else:
            selected[image_hash] = uploaded

    drafts = {
        image_hash: draft
        for image_hash, draft in st.session_state.get("drafts", {}).items()
        if image_hash in selected
    }
    st.session_state["drafts"] = drafts
    pending = {image_hash: file for image_hash, file in selected.items() if image_hash not in drafts}

    # Giữ khả năng trích xuất lại khi chỉ chọn một ảnh.
    if len(selected) == 1:
        pending = selected

    multiple = len(selected) > 1
    scan = st.button(
        "Quét tất cả" if multiple else "Trích xuất bằng AI",
        icon=":material/document_scanner:",
        type="primary",
        width="stretch",
        disabled=vuot_gioi_han or not pending,
    )

    if scan and pending and not vuot_gioi_han:
        with st.spinner("AI đang đọc hóa đơn..."):
            if multiple:
                try:
                    results = extraction.extract_invoice_batch(pending)
                except Exception as error:
                    st.error(f"Không đọc được nhóm ảnh: {error}")
                else:
                    drafts.update(results)
                    for image_hash in pending.keys() - results.keys():
                        st.warning(f"{pending[image_hash].name} — Không nhận được kết quả cho ảnh này.")
            else:
                image_hash, uploaded = next(iter(pending.items()))
                uploaded.seek(0)
                try:
                    draft = extraction.extract_invoice_data(uploaded)
                except Exception as error:
                    st.error(f"Không đọc được hóa đơn: {error}")
                else:
                    drafts[image_hash] = draft
                    for widget in ("store", "date", "total", "category", "items"):
                        st.session_state.pop(f"{widget}_{image_hash}", None)

    if drafts:
        st.subheader("Kiểm tra và sửa")
        for image_hash, uploaded in selected.items():
            if image_hash in drafts:
                with st.container(border=True):
                    st.write(uploaded.name)
                    st.image(uploaded.getvalue(), width=220)
                    review_invoice(image_hash, drafts[image_hash], drafts)


def render_intake():
    with st.container(key="intake"):
        st.html("""
            <header class="intake-heading">
                <h1>Nhập hóa đơn</h1>
                <p>Kiểm tra thông tin trước khi ghi khoản chi vào sổ.</p>
            </header>
        """)
        photo, manual = st.tabs(["Đọc từ ảnh", "Nhập tay"])
        with photo:
            render_photo_invoice()
        with manual:
            render_manual_invoice()

        count = len(storage.load_expenses())
        st.html(f'<footer class="ledger-count">Hóa đơn trong sổ <strong>{count}</strong></footer>')

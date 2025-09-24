import streamlit as st
import pandas as pd
from pathlib import Path

st.set_page_config(layout="wide", page_title="Catalogue bất động sản")

# đường dẫn tương đối, cùng thư mục với app.py
DATA_FILE = Path(__file__).parent / "catalogue.xlsx"

@st.cache_data
def load_data(path):
    if not path.exists():
        st.error(f"File Excel không tồn tại: {path}")
        return pd.DataFrame(), pd.DataFrame()

    # đọc dữ liệu
    try:
        nha = pd.read_excel(path, sheet_name="DanhSachNha")
    except ValueError:
        st.error("Sheet 'DanhSachNha' không tìm thấy trong file Excel.")
        nha = pd.DataFrame()

    try:
        hinhanh = pd.read_excel(path, sheet_name="HinhAnh")
    except ValueError:
        st.error("Sheet 'HinhAnh' không tìm thấy trong file Excel.")
        hinhanh = pd.DataFrame()

    # ép kiểu số cho các cột
    nha["Gia"] = pd.to_numeric(nha["Gia"], errors="coerce")
    nha["DienTich"] = pd.to_numeric(nha["DienTich"], errors="coerce")
    nha = nha.dropna(subset=["Gia", "DienTich"])

    # thêm các cột mới nếu chưa có
    for col in ["Quan", "TinhTrang", "SDT", "HuongNha", "LoGioi", "DxR"]:
        if col not in nha.columns:
            nha[col] = ""

    return nha, hinhanh

def get_images_for_house(hinhanh_df, house_id):
    return hinhanh_df[hinhanh_df["ID"] == house_id]["HinhAnh"].tolist()

# Load data
nha, hinhanh = load_data(DATA_FILE)
if nha.empty:
    st.stop()

# --- Sidebar Filter ---
st.sidebar.header("Bộ lọc")
search_quan = st.sidebar.text_input("Tìm theo Quận (một phần)")
min_price, max_price = st.sidebar.slider("Khoảng giá (tỷ VNĐ)", 0.0, 20.0, (0.0, 20.0), step=0.5)
min_area, max_area = st.sidebar.slider("Diện tích (m2)", 0, 50, (0, 50), step=1)
so_do_options = ["Y", "N"]
so_do_filter = st.sidebar.multiselect("Sổ đỏ (chọn để lọc, để trống bỏ qua)", so_do_options)

# --- Apply Filter ---
filtered = nha.copy()

# lọc theo Quận
if search_quan:
    filtered = filtered[filtered["Quan"].str.contains(search_quan, case=False, na=False)]

# lọc Sổ đỏ nếu chọn
if so_do_filter:
    filtered = filtered[filtered["SoDo"].isin(so_do_filter)]

# lọc giá và diện tích
filtered = filtered[
    (filtered["Gia"] >= min_price) &
    (filtered["Gia"] <= max_price) &
    (filtered["DienTich"] >= min_area) &
    (filtered["DienTich"] <= max_area)
]

st.write(f"Hiển thị {len(filtered)} bất động sản")

# --- Session state cho chỉ số nhà ---
if "current_index" not in st.session_state:
    st.session_state.current_index = 0

# --- Nút Trước / Sau ---
col_prev, col_next = st.columns([1, 1])
with col_prev:
    if st.button("Trước"):
        st.session_state.current_index -= 1
        if st.session_state.current_index < 0:
            st.session_state.current_index = 0
with col_next:
    if st.button("Sau"):
        st.session_state.current_index += 1
        if st.session_state.current_index >= len(filtered):
            st.session_state.current_index = len(filtered) - 1

# --- Hiển thị nhà hiện tại ---
if len(filtered) > 0:
    row = filtered.iloc[st.session_state.current_index]
    images = get_images_for_house(hinhanh, row["ID"])

    col1, col2 = st.columns([1, 2])
    with col1:
        if images:
            # gallery dạng next image
            img_index = st.session_state.get("img_index", 0)
            st.image(images[img_index], width=300)
            # nút next/back cho gallery
            col_img_prev, col_img_next = st.columns([1, 1])
            with col_img_prev:
                if st.button("⟵ Hình trước"):
                    img_index -= 1
                    if img_index < 0:
                        img_index = 0
                    st.session_state.img_index = img_index
            with col_img_next:
                if st.button("Hình tiếp ⟶"):
                    img_index += 1
                    if img_index >= len(images):
                        img_index = len(images) - 1
                    st.session_state.img_index = img_index
        else:
            st.write("Chưa có hình ảnh")

    with col2:
        data_dict = {
            "Trường": ["ID", "Địa chỉ", "Quận", "Giá (tỷ)", "Diện tích (m2)", "DxR",
                       "Sổ đỏ", "Tình trạng", "SĐT", "Hướng nhà", "Lộ giới"],
            "Giá trị": [
                row["ID"], row["DiaChi"], row["Quan"], row["Gia"], row["DienTich"], row["DxR"],
                row["SoDo"], row["TinhTrang"], row["SDT"], row["HuongNha"], row["LoGioi"]
            ]
        }
        df_detail = pd.DataFrame(data_dict)
        # in Trường đậm, Giá trị bình thường
        st.markdown(
            df_detail.to_html(index=False, escape=False),
            unsafe_allow_html=True
        )
else:
    st.write("Không có kết quả nào")

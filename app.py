import streamlit as st
import pandas as pd
from pathlib import Path

st.set_page_config(layout="wide", page_title="Catalogue bất động sản")

# đường dẫn tuyệt đối tới file Excel
DATA_FILE = Path(r"C:\Users\HP\Desktop\catalogue_app\catalogue.xlsx")

@st.cache_data
def load_data(path):
    if not path.exists():
        st.error(f"File Excel không tồn tại: {path}")
        return pd.DataFrame(), pd.DataFrame()
    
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
search_text = st.sidebar.text_input("Tìm theo Quận (một phần)")
min_price, max_price = st.sidebar.slider("Khoảng giá (tỷ VNĐ)", 0.0, 20.0, (0.0, 20.0), step=0.5)
min_area, max_area = st.sidebar.slider("Diện tích (m2)", 0, 50, (0, 50), step=1)
so_do_options = ["Y", "N"]
so_do_filter = st.sidebar.multiselect("Sổ đỏ", so_do_options, default=[])

# --- Apply Filter ---
filtered = nha.copy()
if search_text:
    filtered = filtered[filtered["Quan"].str.contains(search_text, case=False, na=False)]

if so_do_filter:
    filt = filtered["SoDo"].isin(so_do_filter)
    filtered = filtered[filt]

filtered = filtered[
    (filtered["Gia"] >= min_price) &
    (filtered["Gia"] <= max_price) &
    (filtered["DienTich"] >= min_area) &
    (filtered["DienTich"] <= max_area)
]

st.write(f"Hiển thị {len(filtered)} bất động sản")

# --- Session state cho chỉ số nhà và ảnh ---
if "current_index" not in st.session_state:
    st.session_state.current_index = 0
if "img_index" not in st.session_state:
    st.session_state.img_index = 0
if "current_house_id" not in st.session_state:
    st.session_state.current_house_id = None

# --- Nút Trước / Sau cho nhà ---
col_prev, col_next = st.columns([1, 1])
with col_prev:
    if st.button("Trước"):
        st.session_state.current_index -= 1
        if st.session_state.current_index < 0:
            st.session_state.current_index = 0
        st.session_state.img_index = 0
with col_next:
    if st.button("Sau"):
        st.session_state.current_index += 1
        if st.session_state.current_index >= len(filtered):
            st.session_state.current_index = len(filtered) - 1
        st.session_state.img_index = 0

# --- Hiển thị nhà hiện tại ---
if len(filtered) > 0:
    row = filtered.iloc[st.session_state.current_index]
    house_id = row["ID"]
    images = get_images_for_house(hinhanh, house_id)
    
    # reset index ảnh nếu đổi nhà
    if st.session_state.current_house_id != house_id:
        st.session_state.current_house_id = house_id
        st.session_state.img_index = 0
    
    col1, col2 = st.columns([1, 2])
    
    # Hiển thị ảnh dạng gallery
    with col1:
        if images:
            col_prev_img, col_next_img = st.columns([1,1])
            with col_prev_img:
                if st.button("← Ảnh trước", key=f"prev_img_{house_id}"):
                    st.session_state.img_index -= 1
                    if st.session_state.img_index < 0:
                        st.session_state.img_index = len(images) - 1
            with col_next_img:
                if st.button("Ảnh sau →", key=f"next_img_{house_id}"):
                    st.session_state.img_index += 1
                    if st.session_state.img_index >= len(images):
                        st.session_state.img_index = 0
            st.image(images[st.session_state.img_index], width=300)
        else:
            st.write("Chưa có hình ảnh")
    
    # Hiển thị bảng thông tin dọc, trường in đậm
    with col2:
        data_dict = {
            "Trường": [
                "**ID**", "**Địa chỉ**", "**Quận**", "**Giá (tỷ)**", 
                "**Diện tích (m2)**", "**DxR**", "**Sổ đỏ**", "**Tình trạng**",
                "**SĐT**", "**Hướng nhà**", "**Lộ giới**"
            ],
            "Giá trị": [
                row["ID"], row["DiaChi"], row["Quan"], row["Gia"], 
                row["DienTich"], row["DxR"], row["SoDo"], row["TinhTrang"],
                row["SDT"], row["HuongNha"], row["LoGioi"]
            ]
        }
        df_detail = pd.DataFrame(data_dict)
        st.table(df_detail)
else:
    st.write("Không có kết quả nào")

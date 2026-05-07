import sqlite3
import streamlit as st
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from fpdf import FPDF
import io

# # ─────────────────────────────────────────────
#  DATABASE FUNCTIONS
# ─────────────────────────────────────────────
DB_PATH = "penjualan.db"

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()

    # TABEL LOGIN
    conn.execute("""
    CREATE TABLE IF NOT EXISTS login (
        username VARCHAR(20) PRIMARY KEY,
        password VARCHAR(20) NOT NULL
    )
    """)

    # TABEL DATA PENJUALAN
    conn.execute("""
    CREATE TABLE IF NOT EXISTS penjualan (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        produk VARCHAR(50) NOT NULL,
        kelompok VARCHAR(30) NOT NULL,
        harga REAL NOT NULL,
        frekuensi INTEGER NOT NULL,
        rating REAL NOT NULL,
        total_unit INTEGER NOT NULL
    )
    """)

    # TABEL REGRESI / PROSES
    conn.execute("""
    CREATE TABLE IF NOT EXISTS regresi (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        harga REAL,
        frekuensi REAL,
        rating REAL,
        hasil_prediksi REAL
    )
    """)

    # otomatis membuat akun admin jika belum ada
    conn.execute("""
    INSERT OR IGNORE INTO login (username,password)
    VALUES ('admin','123')
    """)

    conn.commit()
    conn.close()


def db_insert(p, k, h, f, r, u):
    conn = get_db_connection()
    conn.execute(
        "INSERT INTO penjualan (produk, kelompok, harga, frekuensi, rating, total_unit) VALUES (?,?,?,?,?,?)",
        (p, k, h, f, r, u)
    )
    conn.commit()
    conn.close()


def db_update(row_id, p, k, h, f, r, u):
    conn = get_db_connection()
    conn.execute(
        "UPDATE penjualan SET produk=?, kelompok=?, harga=?, frekuensi=?, rating=?, total_unit=? WHERE id=?",
        (p, k, h, f, r, u, row_id)
    )
    conn.commit()
    conn.close()


def db_delete(row_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM penjualan WHERE id=?", (row_id,))
    conn.commit()
    conn.close()

@st.cache_data
def db_load_all():
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT * FROM penjualan ORDER BY id ASC", conn)
    conn.close()

    if not df.empty:
        df = df.rename(columns={
            "produk": "Produk",
            "kelompok": "Kelompok",
            "harga": "Harga (X1)",
            "frekuensi": "Frekuensi(X2)",
            "rating": "Rating(X3)",
            "total_unit": "Total Unit(Y)"
        })

    return df


# FUNGSI CEK LOGIN (BARU)
def cek_login(username, password):
    conn = get_db_connection()
    user = conn.execute(
        "SELECT * FROM login WHERE username=? AND password=?",
        (username, password)
    ).fetchone()
    conn.close()
    return user


# inisialisasi database
init_db()

# ─────────────────────────────────────────────
#  PDF GENERATOR FUNCTION
# ─────────────────────────────────────────────
def generate_pdf_report(df):

    # Rekap data berdasarkan kelompok
    rekap = df.groupby('Kelompok').agg({
        'Total Unit(Y)': 'sum',
        'Y_Prediksi': 'sum'
    }).reset_index()

    rekap['Y_Prediksi'] = rekap['Y_Prediksi'].round().astype(int)

    # PDF
    pdf = FPDF()
    pdf.add_page()

    # ================= HEADER =================
    pdf.set_font("Arial", "B", 24)
    pdf.cell(190, 12, "UD Wong Tani", ln=True, align="C")

    pdf.set_font("Arial", "", 11)
    pdf.cell(
        190,
        7,
        "Jl. Celawan, Desa Celawan, Kec. Pantai Cermin, Kabupaten Serdang Bedagai",
        ln=True,
        align="C"
    )

    pdf.cell(
        190,
        7,
        "Toko Penjualan Pestisida dan Pertanian",
        ln=True,
        align="C"
    )

    # Garis
    pdf.set_line_width(0.8)
    pdf.line(10, 38, 200, 38)

    pdf.ln(10)

    # ================= JUDUL =================
    pdf.set_font("Arial", "B", 13)
    pdf.cell(
        190,
        10,
        "Data Hasil Rekapitulasi Prediksi Penjualan",
        ln=True
    )

    # ================= HEADER TABEL =================
    pdf.set_fill_color(30, 86, 49)
    pdf.set_text_color(255, 255, 255)

    pdf.set_font("Arial", "B", 10)

    pdf.cell(20, 10, "No", 1, 0, "C", True)
    pdf.cell(70, 10, "Kelompok Pestisida", 1, 0, "C", True)
    pdf.cell(45, 10, "Y Aktual", 1, 0, "C", True)
    pdf.cell(45, 10, "Y Prediksi", 1, 1, "C", True)

    # ================= ISI TABEL =================
    pdf.set_font("Arial", "", 10)
    pdf.set_text_color(0, 0, 0)

    for i, row in enumerate(rekap.iterrows(), start=1):

        r = row[1]

        pdf.cell(20, 10, str(i), 1, 0, "C")
        pdf.cell(70, 10, str(r['Kelompok']), 1, 0)
        pdf.cell(45, 10, str(int(r['Total Unit(Y)'])), 1, 0, "C")
        pdf.cell(45, 10, str(int(r['Y_Prediksi'])), 1, 1, "C")

    # ================= TANDA TANGAN =================
    pdf.ln(20)

    pdf.set_font("Arial", "", 11)

    pdf.cell(140, 7, "", 0, 0)
    pdf.cell(50, 7, "Mengetahui", 0, 1, "C")

    pdf.ln(20)

    pdf.cell(140, 7, "", 0, 0)
    pdf.cell(50, 7, "(______________)", 0, 1, "C")

    return pdf.output(dest='S').encode('latin-1')

# ─────────────────────────────────────────────
#  UI CONFIGURATION & CSS
# ─────────────────────────────────────────────
st.set_page_config(page_title="UD Wong Tani", page_icon="🌾", layout="wide")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    .main { background-color: #f4f7f5; }

    /* ── SEMBUNYIKAN TOOLBAR STREAMLIT CLOUD ── */
    header[data-testid="stHeader"] { display: none !important; }
    .stDeployButton { display: none !important; }
    #MainMenu { display: none !important; }
    footer { display: none !important; }
    [data-testid="stToolbar"] { display: none !important; }

    .header-box {
        background: linear-gradient(135deg, #1e5631 0%, #2d8a4e 100%);
        padding: 2rem; border-radius: 15px; color: white; margin-bottom: 25px;
    }

    /* ── KARTU DASHBOARD ── */
    .card-container {
        background-color: white; padding: 25px; border-radius: 15px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.05); text-align: center;
        border-bottom: 5px solid #1e5631;
    }
    .card-value { font-size: 42px; font-weight: 800; color: #1e5631; }

    /* ── SIDEBAR ── */
    [data-testid="stSidebar"] { background-color: #f1f4f9; }
    .logo-container { text-align: center; padding-top: 20px; }
    .logo-circle {
        background-color: #2e7d32; border-radius: 50%; width: 90px; height: 90px;
        display: flex; align-items: center; justify-content: center;
        margin: 0 auto; box-shadow: 0 4px 10px rgba(0,0,0,0.1);
    }
    .brand-name { font-weight: 800; font-size: 1.2rem; color: #1e3a2f; margin-top: 10px; }
    .sub-brand { font-size: 0.7rem; color: #4caf50; letter-spacing: 2px; text-transform: uppercase; }

    /* ── MENU RADIO SIDEBAR ── */
    .stRadio div[role="radiogroup"] { gap: 10px; }
    .stRadio div[role="radiogroup"] label {
        background-color: white; border-radius: 12px;
        padding: 15px 20px !important; box-shadow: 0 2px 5px rgba(0,0,0,0.05);
        border: 1px solid transparent; width: 100%;
    }
    .stRadio div[role="radiogroup"] label[data-selected="true"] {
        border: 2px solid #2e7d32;
    }

    /* ══════════════════════════════════════
       RESPONSIF MOBILE (lebar ≤ 768px)
    ══════════════════════════════════════ */
    @media (max-width: 768px) {

        /* Header box lebih kompak */
        .header-box { padding: 1rem; border-radius: 10px; margin-bottom: 15px; }
        .header-box h1 { font-size: 1.3rem !important; }

        /* Kartu dashboard lebih kecil */
        .card-container { padding: 15px; border-radius: 10px; }
        .card-value { font-size: 28px; }

        /* Sidebar lebih sempit & teks lebih kecil */
        .logo-circle { width: 65px; height: 65px; }
        .brand-name { font-size: 1rem; }
        [data-testid="stSidebar"] { min-width: 220px !important; max-width: 240px !important; }

        /* Konten utama tidak terpotong */
        .block-container {
            padding-left: 1rem !important;
            padding-right: 1rem !important;
            padding-top: 1rem !important;
        }

        /* Tombol lebih mudah ditekan di HP */
        .stButton > button {
            font-size: 0.85rem !important;
            padding: 0.5rem 0.6rem !important;
            border-radius: 8px !important;
        }

        /* Kolom tabel agar tidak meluber */
        [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; }

        /* Input form lebih nyaman */
        input, select, textarea {
            font-size: 16px !important;  /* cegah auto-zoom di iOS */
        }
    }

    /* ══════════════════════════════════════
       RESPONSIF TABLET (768px – 1024px)
    ══════════════════════════════════════ */
    @media (min-width: 769px) and (max-width: 1024px) {
        .card-value { font-size: 34px; }
        .header-box { padding: 1.5rem; }
        .block-container {
            padding-left: 1.5rem !important;
            padding-right: 1.5rem !important;
        }
    }
</style>
""", unsafe_allow_html=True)

if "login" not in st.session_state: st.session_state.login = False
if "edit_mode" not in st.session_state: st.session_state.edit_mode = False
if "edit_id" not in st.session_state: st.session_state.edit_id = None
if "show_add_form" not in st.session_state: st.session_state.show_add_form = False


# Login Logic
if not st.session_state.login:
    _, col, _ = st.columns([1, 1.2, 1])

    with col:
        st.markdown("<br><br><div style='text-align:center'><h1>🌿 UD Wong Tani</h1></div>", unsafe_allow_html=True)

        u = st.text_input("Username")
        p = st.text_input("Password", type="password")

        if st.button("Masuk", use_container_width=True):
            user = cek_login(u, p)

            if user:
                st.session_state.login = True
                st.rerun()
            else:
                st.error("Username atau Password salah!")

    st.stop()
# ──────────────────────────────────────────────────────────────────────────
#  SIDEBAR NAVIGATION (PERBAIKAN: Menu sekarang di dalam sidebar)
# ──────────────────────────────────────────────────────────────────────────
data = db_load_all()

with st.sidebar:
    st.markdown("""
        <div class="logo-container">
            <div class="logo-circle"><span style="font-size: 40px;">🌿</span></div>
            <div class="brand-name">UD Wong Tani</div>
            <div class="sub-brand">PESTISIDA PERTANIAN</div>
            <hr style="width: 30%; margin: 15px auto; border: 1px solid #4caf50; opacity: 0.3;">
        </div>
        <p style='font-weight:700; color:#1e3a2f; font-size:12px; margin-bottom:10px; letter-spacing:1px;'>NAVIGASI</p>
    """, unsafe_allow_html=True)

    # Menu navigasi diletakkan di sini (IDENTASI HARUS DI DALAM with st.sidebar)
    menu = st.radio(
        "Pilih Halaman:",
        ["🏠 Dashboard", "📂 Data Penjualan", "📈 Proses Regresi", "📊 Laporan"],
        label_visibility="collapsed"
    )

    st.divider()
    if st.button("🚪 Keluar", use_container_width=True):
        st.session_state.login = False
        st.rerun()

# ──────────────────────────────────────────────────────────────────────────
#  LOGIKA HALAMAN UTAMA
# ──────────────────────────────────────────────────────────────────────────


# 1. DASHBOARD
if menu == "🏠 Dashboard":
    st.markdown("<div class='header-box'><h1>🌿 Dashboard Utama</h1></div>", unsafe_allow_html=True)

    total_data = len(data)
    jenis_produk = data['Produk'].nunique() if not data.empty else 0
    total_unit = int(data['Total Unit(Y)'].sum()) if not data.empty else 0

    col1, col2, col3 = st.columns(3)

    col1.markdown(f"<div class='card-container'><div style='color:#666'>TOTAL DATA</div><div class='card-value'>{total_data}</div></div>", unsafe_allow_html=True)

    col2.markdown(f"<div class='card-container'><div style='color:#666'>JENIS PESTISIDA</div><div class='card-value'>{jenis_produk}</div></div>", unsafe_allow_html=True)

    col3.markdown(f"<div class='card-container'><div style='color:#666'>UNIT TERJUAL</div><div class='card-value'>{total_unit:,}</div></div>", unsafe_allow_html=True)
# 2. DATA PENJUALAN
elif menu == "📂 Data Penjualan":
    st.markdown("<div class='header-box'><h1>Kelola Data Penjualan</h1></div>", unsafe_allow_html=True)
    col_btn1, col_btn2, _ = st.columns([1.2, 1.2, 2])
    
    if col_btn1.button("➕ Tambah Data Baru", use_container_width=True):
        st.session_state.show_add_form = "tambah"
        st.session_state.edit_mode = False


    if st.session_state.show_add_form == "tambah" or st.session_state.edit_mode == True:
        with st.form("main_form"):
            st.markdown(f"### {'📝 Edit Data Produk' if st.session_state.edit_mode else '➕ Tambah Data Baru'}")
            val_p, val_k, val_h, val_f, val_r, val_u = "", "Insektisida", 0.0, 0, 3.0, 0
            if st.session_state.edit_mode:
                row_edit = data[data['id'] == st.session_state.edit_id].iloc[0]
                val_p, val_k, val_h, val_f, val_r, val_u = row_edit['Produk'], row_edit['Kelompok'], float(row_edit['Harga (X1)']), int(row_edit['Frekuensi(X2)']), float(row_edit['Rating(X3)']), int(row_edit['Total Unit(Y)'])

            c1, c2 = st.columns(2)
            p_in = c1.text_input("Nama Produk", value=val_p)
            k_in = c2.selectbox("Kelompok Pestisida", ["Insektisida", "Fungisida", "Herbisida", "ZPT", "Lainnya"], index=["Insektisida", "Fungisida", "Herbisida", "ZPT", "Lainnya"].index(val_k))
            c3, c4, c5, c6 = st.columns(4)
            h_in = c3.number_input("Harga (X1)", value=val_h)
            f_in = c4.number_input("Frekuensi (X2)", value=val_f)
            r_in = c5.number_input("Rating (X3)", value=val_r, min_value=1.0, max_value=5.0)
            u_in = c6.number_input("Unit Terjual (Y)", value=val_u)
            
            if st.form_submit_button("Simpan Data"):
                if st.session_state.edit_mode: db_update(st.session_state.edit_id, p_in, k_in, h_in, f_in, r_in, u_in)
                else: db_insert(p_in, k_in, h_in, f_in, r_in, u_in)
                st.session_state.edit_mode = False
                st.session_state.show_add_form = False
                st.rerun()

    st.divider()
    if not data.empty:
        hcol = st.columns([0.5, 1.5, 1.5, 1.5, 1.0, 0.8, 1.2])
        headers = ["No", "Produk", "Kelompok", "Harga", "Unit", "Rating", "Aksi"]
        for col, head in zip(hcol, headers): col.markdown(f"**{head}**")
        for i, (idx, r_d) in enumerate(data.iterrows(), start=1):
            c = st.columns([0.5, 1.5, 1.5, 1.5, 1.0, 0.8, 1.2])
            c[0].write(str(i))
            c[1].write(r_d['Produk'])
            c[2].write(r_d['Kelompok'])
            c[3].write(f"Rp {r_d['Harga (X1)']:,}")
            c[4].write(str(r_d['Total Unit(Y)']))
            c[5].write(str(r_d['Rating(X3)']))
            b_ed, b_dl = c[6].columns(2)
            if b_ed.button("✏️", key=f"e_{r_d['id']}"):
                st.session_state.edit_mode, st.session_state.edit_id = True, r_d['id']
                st.rerun()
            if b_dl.button("🗑️", key=f"d_{r_d['id']}"):
                db_delete(r_d['id'])
                st.rerun()

# 3. PROSES REGRESI
elif menu == "📈 Proses Regresi":
    st.markdown("<div class='header-box'><h1>📈 Proses Perhitungan & Prediksi</h1></div>", unsafe_allow_html=True)
    
    st.markdown("""
        <style>
            div[role="radiogroup"] { flex-direction: row !important; display: flex !important; gap: 15px !important; }
            div[role="radiogroup"] label { background-color: white !important; padding: 12px 20px !important; border-radius: 10px !important; border: 1px solid #e2e8f0 !important; }
        </style>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    with col1:
        tabel_btn = st.button("📐 Tabel Perhitungan", use_container_width=True)
    with col2:
        sigma_btn = st.button("📊 Nilai Sigma & Persamaan", use_container_width=True)
    with col3:
        prediksi_btn = st.button("🔮 Prediksi Penjualan", use_container_width=True)  
    if "sub_menu" not in st.session_state:
        st.session_state.sub_menu = "tabel" 
    if tabel_btn:
        st.session_state.sub_menu = "tabel"
    if sigma_btn:
        st.session_state.sub_menu = "sigma" 
    if prediksi_btn:
        st.session_state.sub_menu = "prediksi"
    sub_menu = st.session_state.sub_menu

    if len(data) < 2: st.warning("⚠️ Butuh minimal 2 data.")
    else:
        X = data[['Harga (X1)', 'Frekuensi(X2)', 'Rating(X3)']]
        y = data['Total Unit(Y)']
        model = LinearRegression().fit(X, y)
        b0, b1, b2, b3 = model.intercept_, model.coef_[0], model.coef_[1], model.coef_[2]

        if sub_menu == "tabel":
            df_m = data.copy()
            df_m = df_m.drop(columns=['id'])
            df_m.insert(0, 'No', range(1, len(df_m) + 1))
            df_m['X1^2'], df_m['X2^2'], df_m['X3^2'] = df_m['Harga (X1)']**2, df_m['Frekuensi(X2)']**2, df_m['Rating(X3)']**2
            df_m['X1.Y'], df_m['X2.Y'], df_m['X3.Y'] = df_m['Harga (X1)']*df_m['Total Unit(Y)'], df_m['Frekuensi(X2)']*df_m['Total Unit(Y)'], df_m['Rating(X3)']*df_m['Total Unit(Y)']
            s_v = df_m.select_dtypes(include=[np.number]).sum()
            df_f = pd.concat([df_m, pd.DataFrame(s_v).T], ignore_index=True)
            df_f.at[len(df_f)-1, 'Produk'] = 'Σ (TOTAL)'
            df_f['No'] = df_f['No'].astype('object')
            st.dataframe(df_f, use_container_width=True, hide_index=True)
            
        elif sub_menu == "sigma":
            st.success(f"**Ŷ = {b0:.3f} + ({b1:.4f})X₁ + ({b2:.4f})X₂ + ({b3:.4f})X₃**")

        elif sub_menu == "prediksi":

            c1, c2, c3 = st.columns(3)

            p_h = c1.number_input("Harga", key="px1")
            p_f = c2.number_input("Frekuensi", key="px2")
            p_r = c3.number_input("Rating", key="px3")

            if st.button("🚀 Hitung"):
                res = max(0, b0 + (b1 * p_h) + (b2 * p_f) + (b3 * p_r))

        # simpan hasil ke tabel regresi
                conn = get_db_connection()
                conn.execute(
                "INSERT INTO regresi (harga, frekuensi, rating, hasil_prediksi) VALUES (?,?,?,?)",
                (p_h, p_f, p_r, res)
                )
                conn.commit()
                conn.close()

                st.success(f"Hasil Prediksi: {res:.2f} Unit")

# 4. HASIL & LAPORAN
elif menu == "📊 Laporan":
    st.markdown("<div class='header-box'><h1>📊 Laporan</h1></div>", unsafe_allow_html=True)
    if len(data) >= 2:
        X = data[['Harga (X1)', 'Frekuensi(X2)', 'Rating(X3)']]
        y = data['Total Unit(Y)']
        model = LinearRegression().fit(X, y)
        df_r = data.copy()
        df_r['Y_Prediksi'] = model.predict(X).round(2)
        avg_y = df_r['Total Unit(Y)'].mean()
        df_r['Performa'] = df_r['Total Unit(Y)'].apply(lambda x: "📈 Tinggi" if x > avg_y else "📉 Standar")
        st.dataframe(df_r[['Produk', 'Kelompok', 'Total Unit(Y)', 'Y_Prediksi', 'Performa']], use_container_width=True, hide_index=True)
        if st.button("📝 Cetak PDF"):
            pdf_bytes = generate_pdf_report(df_r)
            st.download_button("📥 Download PDF", pdf_bytes, "Laporan_WongTani.pdf", "application/pdf")

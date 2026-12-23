from datetime import date, datetime, timedelta
import json
import os
import re
import subprocess
import sys
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st
import os
import zipfile

DB_PATH = "data/siskaperbapo.db"
ZIP_PATH = "siskaperbapo.zip"  # Sesuai posisi saat ini di folder luar GitHub

if (not os.path.exists(DB_PATH) or os.path.getsize(DB_PATH) < 1000) and os.path.exists(ZIP_PATH):
    os.makedirs("data", exist_ok=True)
    with zipfile.ZipFile(ZIP_PATH, "r") as z:
        z.extractall("data")


from db import DB_PATH, dimensions, load_prices

# ==========================================
# 1. KONFIGURASI HALAMAN
# ==========================================
st.set_page_config(
    page_title="SISKAPERBAPO - Portal Gerbang Nusantara",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==========================================
# 2. INJEKSI STYLES (BERSIH & MODERN)
# ==========================================
st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Inter:wght@300;400;500;600;700&display=swap');

    :root {
        color-scheme: light !important;
    }

    html, body, [class*="css"], [class*="st-"], button, input, select, textarea {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
        -webkit-font-smoothing: antialiased;
    }

    h1, h2, h3, h4, h5, h6, .web-title, .web-hero-title {
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        color: #0f172a !important;
    }

    #MainMenu, footer, header {visibility: hidden;}

    /* Paksa Latar & Teks Utama Light Mode */
    .stApp {
        background-color: #f8fafc !important;
        color: #0f172a !important;
    }
    .stApp p, .stApp span, .stApp label, .stApp li, .stApp div[data-testid="stCaptionContainer"] {
        color: #334155;
    }

    .block-container {
        padding-top: 1.2rem !important;
        padding-bottom: 2.5rem !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
        max-width: 100% !important;
    }

    /* Scrollbar Styling */
    ::-webkit-scrollbar { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: #f8fafc; }
    ::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 99px; }
    ::-webkit-scrollbar-thumb:hover { background: #94a3b8; }

    /* Sidebar Styling Light Mode */
    div[data-testid="stSidebar"] {
        background-color: #ffffff !important;
        border-right: 1px solid #e2e8f0 !important;
    }
    div[data-testid="stSidebar"] h1,
    div[data-testid="stSidebar"] h2,
    div[data-testid="stSidebar"] h3,
    div[data-testid="stSidebar"] p,
    div[data-testid="stSidebar"] label,
    div[data-testid="stSidebar"] span {
        color: #0f172a !important;
    }

    /* Paksa Tombol, Dropdown & Input Jadi Putih */
    div[data-testid="stSidebar"] button,
    div[data-testid="stSidebar"] button span {
        background-color: #ffffff !important;
        color: #0f172a !important;
        border: 1px solid #cbd5e1 !important;
    }
    div[data-testid="stSidebar"] button:hover {
        background-color: #f1f5f9 !important;
        border-color: #059669 !important;
    }
    div[data-baseweb="select"] > div,
    div[data-baseweb="input"] > div,
    div[data-testid="stDateInput"] input {
        background-color: #ffffff !important;
        color: #0f172a !important;
        border-color: #cbd5e1 !important;
    }
    div[data-baseweb="select"] span,
    div[data-baseweb="select"] svg {
        color: #0f172a !important;
        fill: #0f172a !important;
    }

    /* Kotak Container Berborder */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #ffffff !important;
        border-color: #e2e8f0 !important;
    }

    /* Hero Banner Header Modern */
    .web-hero-header {
        position: relative;
        background: linear-gradient(90deg, #ffffff 42%, rgba(255, 255, 255, 0.90) 62%, rgba(255, 255, 255, 0.25) 85%),
                    url('https://images.unsplash.com/photo-1500382017468-9049fed747ef?q=80&w=1600&auto=format&fit=crop');
        background-size: cover;
        background-position: center right;
        border-radius: 16px;
        padding: 34px 40px;
        margin-bottom: 22px;
        box-shadow: 0 6px 20px -5px rgba(15, 23, 42, 0.06);
        border: 1px solid #e2e8f0;
        display: flex;
        justify-content: space-between;
        align-items: center;
        min-height: 175px;
    }
    .web-hero-welcome {
        color: #059669 !important;
        font-size: 13px;
        font-weight: 800;
        margin-bottom: 6px;
        letter-spacing: 0.6px;
        text-transform: uppercase;
    }
    .web-hero-title {
        color: #0f172a !important;
        font-size: 32px;
        font-weight: 800;
        letter-spacing: -0.8px;
        line-height: 1.25;
        margin: 0 0 8px 0;
    }
    .web-hero-desc {
        color: #475569 !important;
        font-size: 14px;
        max-width: 560px;
        line-height: 1.55;
        font-weight: 450;
        margin: 0;
    }
    .web-hero-quote {
        max-width: 310px;
        text-align: right;
        background: rgba(15, 23, 42, 0.5);
        backdrop-filter: blur(8px);
        padding: 15px 18px;
        border-radius: 12px;
        border: 1px solid rgba(255, 255, 255, 0.25);
    }
    .web-hero-quote-text {
        font-size: 13px;
        font-weight: 500;
        line-height: 1.45;
        color: #ffffff !important;
        font-style: italic;
    }
    .web-hero-quote-line {
        width: 40px;
        height: 3px;
        background: #10b981;
        margin: 8px 0 0 auto;
        border-radius: 2px;
    }

    /* Kartu Angka Utama */
    div[data-testid="stMetric"] {
        background: #ffffff !important;
        border: 1px solid #e2e8f0 !important;
        border-top: 4px solid #059669 !important;
        padding: 14px 18px !important;
        border-radius: 12px;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03);
    }
    div[data-testid="stMetricLabel"], div[data-testid="stMetricLabel"] p {
        color: #64748b !important;
        font-size: 11px !important;
        font-weight: 700 !important;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    div[data-testid="stMetricValue"], div[data-testid="stMetricValue"] div {
        color: #0f172a !important;
        font-size: 20px !important;
        font-weight: 800 !important;
        margin-top: 4px;
    }

    /* Tab Navigasi */
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
        border-bottom: 1px solid #e2e8f0;
        padding-bottom: 10px;
        margin-bottom: 18px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 40px;
        background-color: #ffffff !important;
        border-radius: 10px;
        border: 1px solid #e2e8f0 !important;
        color: #64748b !important;
        padding: 0 24px;
        white-space: nowrap;
        font-size: 13px;
        font-weight: 600;
    }
    .stTabs [data-baseweb="tab"]:hover {
        background-color: #ecfdf5 !important;
        color: #065f46 !important;
        border-color: #a7f3d0 !important;
    }
    .stTabs [aria-selected="true"] {
        background-color: #059669 !important;
        color: #ffffff !important;
        border-color: #059669 !important;
    }

    /* Container Dataframe & Table */
    div[data-testid="stTable"], div[data-testid="stDataFrame"] {
        background-color: #ffffff !important;
        border-radius: 10px;
        border: 1px solid #e2e8f0;
        overflow: hidden;
    }
</style>
""",
    unsafe_allow_html=True,
)

# ==========================================
# 3. KONSTANTA & DATA MASTER
# ==========================================
CATEGORY_MAPPING = {
    "Bumbu Dapur": ["bawang", "cabai", "cabe", "garam", "merica", "ketumbar"],
    "Daging & Telur": ["ayam", "sapi", "daging", "telur"],
    "Beras & Palawija": ["beras", "jagung", "kentang", "singkong", "tepung"],
    "Minyak & Gula": ["minyak", "gula", "mentega", "margarin"],
    "Pupuk & Pertanian": ["pupuk", "urea", "npk", "za", "sp 35", "kcl"],
    "Bahan Bangunan": [
        "semen", "papan", "kayu", "besi", "bata", "pasir", "meranti", "asbes", "bambu",
    ],
}

MASTER_38_WILAYAH = [
    "Kabupaten Bangkalan", "Kabupaten Banyuwangi", "Kabupaten Blitar", "Kabupaten Bojonegoro",
    "Kabupaten Bondowoso", "Kabupaten Gresik", "Kabupaten Jember", "Kabupaten Jombang",
    "Kabupaten Kediri", "Kabupaten Lamongan", "Kabupaten Lumajang", "Kabupaten Madiun",
    "Kabupaten Magetan", "Kabupaten Malang", "Kabupaten Mojokerto", "Kabupaten Nganjuk",
    "Kabupaten Ngawi", "Kabupaten Pacitan", "Kabupaten Pamekasan", "Kabupaten Pasuruan",
    "Kabupaten Ponorogo", "Kabupaten Probolinggo", "Kabupaten Sampang", "Kabupaten Sidoarjo",
    "Kabupaten Situbondo", "Kabupaten Sumenep", "Kabupaten Trenggalek", "Kabupaten Tuban",
    "Kabupaten Tulungagung", "Kota Batu", "Kota Blitar", "Kota Kediri",
    "Kota Madiun", "Kota Malang", "Kota Mojokerto", "Kota Pasuruan",
    "Kota Probolinggo", "Kota Surabaya",
]


def clean_region_name(name_str):
    s = str(name_str).strip()
    s = re.sub(r"^(kab\.|kabupaten)\s*", "Kabupaten ", s, flags=re.IGNORECASE)
    s = re.sub(r"^(kota)\s*", "Kota ", s, flags=re.IGNORECASE)
    return s


def clean_comm_name(comm_str):
    s = str(comm_str).strip()
    s = re.sub(r"^\d+[\.\s\-]+", "", s)
    return s


def map_commodity_category(comm_str):
    s = str(comm_str).lower()
    for cat_name, keywords in CATEGORY_MAPPING.items():
        if any(k in s for k in keywords):
            return cat_name
    return "Kebutuhan Lainnya"


commodities, regions, minmax = dimensions()
today_date = date.today()
min_d = pd.to_datetime(minmax[0]).date() if minmax and minmax[0] else date(2024, 1, 1)
max_d = pd.to_datetime(minmax[1]).date() if minmax and minmax[1] else today_date

# Konfigurasi grafik statis agar tidak bergeser atau berubah ukuran saat diklik
STATIC_PLOT_CONFIG = {
    "displayModeBar": False,
    "staticPlot": False,
    "scrollZoom": False,
    "doubleClick": False,
}

# ==========================================
# 4. TOP NAVBAR LAYOUT (HERO BANNER)
# ==========================================
st.markdown(
    """
<div class="web-hero-header">
    <div>
        <div class="web-hero-welcome">Selamat Datang di</div>
        <div class="web-hero-title">Dashboard Harga Bahan Pokok</div>
        <div class="web-hero-desc">
            Pantau perkembangan harga bahan pangan dan kebutuhan pokok Kabupaten/Kota di Provinsi Jawa Timur.
        </div>
    </div>
    <div class="web-hero-quote">
        <div class="web-hero-quote-text">
            "Data harga hari ini untuk keputusan belanja dan ketahanan pangan yang lebih tepat."
        </div>
        <div class="web-hero-quote-line"></div>
    </div>
</div>
""",
    unsafe_allow_html=True,
)

# ==========================================
# 5. PANEL FILTER (SIDEBAR)
# ==========================================
with st.sidebar:
    st.markdown("### Filter Data")

    if "s_date" not in st.session_state:
        st.session_state["s_date"] = max(min_d, today_date - timedelta(days=30))
    if "e_date" not in st.session_state:
        st.session_state["e_date"] = today_date

    with st.container(border=True):
        st.markdown("**Pembaruan Data**")
        st.markdown(
            f"<span style='color:#059669; font-size: 12px; font-weight:600;'>Data Terhubung</span> <code style='font-size:10px; color:#64748b;'>{DB_PATH.name}</code><br>"
            f"<span style='font-size: 11px; color:#64748b;'>Data terakhir di database: <b>{max_d.strftime('%d %b %Y')}</b></span>",
            unsafe_allow_html=True,
        )

        col_act1, col_act2 = st.columns(2)

        if col_act1.button("Perbarui", width="stretch", help="Ambil data harga hari ini saja dari SISKAPERBAPO"):
            sync_start = today_date
            sync_end = today_date
            st.toast(f"Mengambil data harga hari ini ({today_date})...", icon="⏳")

            with st.spinner(f"Sedang mengambil data hari ini ({today_date})..."):
                try:
                    from scraper import run as run_scraper

                    records_count = run_scraper(
                        start_date=sync_start,
                        end_date=sync_end,
                        headless=True,
                        resume=False,
                        delay=0.1,
                    )

                    st.session_state["e_date"] = today_date
                    st.cache_data.clear()
                    st.toast(f"Data hari ini ({today_date}) berhasil diperbarui.", icon="✅")
                    st.rerun()
                except Exception as err:
                    st.error(f"Gagal memperbarui data: {err}")

        if col_act2.button("Muat", width="stretch", help="Muat ulang tampilan dashboard"):
            st.session_state["e_date"] = today_date
            st.cache_data.clear()
            st.toast("Tampilan berhasil dimuat ulang.", icon="🔄")
            st.rerun()

    with st.container(border=True):
        st.markdown("**Pilih Kelompok Barang**")
        selected_category = st.selectbox(
            "Kelompok Barang", options=["Semua Kelompok"] + list(CATEGORY_MAPPING.keys())
        )

        filtered_comm_options = commodities
        if selected_category != "Semua Kelompok":
            keywords = CATEGORY_MAPPING[selected_category]
            filtered_comm_options = [
                c for c in commodities if any(k in str(c).lower() for k in keywords)
            ]

        selected_commodities = st.multiselect(
            "Pilih Barang Tertentu",
            options=filtered_comm_options,
            default=[],
            placeholder="Semua Barang",
        )

    with st.container(border=True):
        st.markdown("**Pilih Wilayah**")
        selected_regions = st.multiselect(
            "Kabupaten / Kota",
            options=sorted(regions),
            default=[],
            placeholder="Semua Kabupaten / Kota",
        )

    with st.container(border=True):
        st.markdown("**Rentang Waktu**")

        start = st.date_input("Dari Tanggal", value=st.session_state["s_date"], min_value=min_d, max_value=today_date)
        end = st.date_input("Sampai Tanggal", value=st.session_state["e_date"], min_value=min_d, max_value=today_date)

        st.session_state["s_date"] = start
        st.session_state["e_date"] = end

if start > end:
    st.error("Tanggal mulai tidak boleh melewati tanggal akhir.")
    st.stop()

# ==========================================
# 6. PEMROSESAN & FILTERING DATA
# ==========================================
fetch_start = start - timedelta(days=7)


@st.cache_data(ttl=10)
def get_data(s_date, e_date):
    return load_prices(s_date, e_date, "Semua", "Semua")


df = get_data(fetch_start, end)

if df.empty:
    st.warning("Data tidak ditemukan pada rentang tanggal yang dipilih.")
    st.stop()

df["price"] = pd.to_numeric(df["price"], errors="coerce")
df = df.dropna(subset=["price"])
df = df[df["price"] > 100]

if selected_category != "Semua Kelompok":
    keywords = CATEGORY_MAPPING[selected_category]
    df = df[df["commodity"].str.contains("|".join(keywords), case=False, na=False)]

if selected_commodities:
    df = df[df["commodity"].isin(selected_commodities)]

if selected_regions:
    df = df[df["region"].isin(selected_regions)]

df["tanggal"] = pd.to_datetime(df["tanggal"])

if df.empty:
    st.error("Tidak ada data yang cocok dengan pilihan filter Anda.")
    st.stop()

df_filtered = df[(df["tanggal"].dt.date >= start) & (df["tanggal"].dt.date <= end)].copy()
if df_filtered.empty:
    df_filtered = df.copy()

latest_date = df_filtered["tanggal"].max()
latest = df_filtered[df_filtered["tanggal"] == latest_date].copy()

avg_price = latest["price"].mean() if not latest.empty else 0
highest_row = latest.loc[latest["price"].idxmax()] if not latest.empty else None
lowest_row = latest.loc[latest["price"].idxmin()] if not latest.empty else None

high_comm = highest_row["commodity"] if highest_row is not None else "-"
high_reg = highest_row["region"] if highest_row is not None else "-"
high_prc = highest_row["price"] if highest_row is not None else 0

low_comm = lowest_row["commodity"] if lowest_row is not None else "-"
low_reg = lowest_row["region"] if lowest_row is not None else "-"
low_prc = lowest_row["price"] if lowest_row is not None else 0

available_dates = sorted(df["tanggal"].dt.date.unique())

if len(available_dates) >= 2:
    date_curr_calc = available_dates[-1]
    date_prev_calc = available_dates[-2]
elif len(available_dates) == 1:
    date_curr_calc = available_dates[0]
    date_prev_calc = available_dates[0]
else:
    date_curr_calc = end
    date_prev_calc = end - timedelta(days=1)

df_curr_top = df[df["tanggal"].dt.date == date_curr_calc].groupby("commodity", as_index=False)["price"].mean()
df_curr_top.rename(columns={"price": "price_curr"}, inplace=True)

df_prev_top = df[df["tanggal"].dt.date == date_prev_calc].groupby("commodity", as_index=False)["price"].mean()
df_prev_top.rename(columns={"price": "price_prev"}, inplace=True)

df_top_merged = pd.merge(df_curr_top, df_prev_top, on="commodity", how="inner")

top_gainer_name = "-"
top_gainer_pct = 0.0
top_gainer_diff = 0.0
top_gainer_curr = 0.0
top_gainer_prev = 0.0

if not df_top_merged.empty:
    df_top_merged["diff"] = df_top_merged["price_curr"] - df_top_merged["price_prev"]
    df_top_merged["pct"] = (df_top_merged["diff"] / df_top_merged["price_prev"]) * 100

    gainers = df_top_merged[df_top_merged["diff"] > 0].sort_values(by="pct", ascending=False)

    if not gainers.empty:
        top_row = gainers.iloc[0]
        top_gainer_name = top_row["commodity"]
        top_gainer_pct = top_row["pct"]
        top_gainer_diff = top_row["diff"]
        top_gainer_curr = top_row["price_curr"]
        top_gainer_prev = top_row["price_prev"]

# ==========================================
# 7. TAMPILAN UTAMA (TABULAR WEBSITE)
# ==========================================
tab1, tab3 = st.tabs(
    [
        "Ringkasan & Grafik Harga",
        "Bandingkan Dua Wilayah",
    ]
)

# ------------------------------------------
# TAB 1: RINGKASAN & GRAFIK HARGA
# ------------------------------------------
with tab1:

    # Baris 1: 2 Kartu Ringkas (Tanggal & Rata-Rata)
    kpi_top1, kpi_top2 = st.columns(2)
    kpi_top1.metric(
        "Tanggal Data Terbaru",
        latest_date.strftime("%d %b %Y") if pd.notna(latest_date) else "-",
    )
    kpi_top2.metric(
        "Rata-Rata Harga Hari Ini",
        f"Rp {avg_price:,.0f}".replace(",", "."),
    )

    st.markdown("<div style='margin-bottom: 12px;'></div>", unsafe_allow_html=True)

    # Baris 2: Kartu Khusus Harga Termahal & Termurah Hari Ini (Tidak Terpotong)
    k_max, k_min = st.columns(2)

    tgl_str_kpi = latest_date.strftime("%d %b %Y") if pd.notna(latest_date) else "-"
    high_prc_str = f"Rp {high_prc:,.0f}".replace(",", ".")
    low_prc_str = f"Rp {low_prc:,.0f}".replace(",", ".")

    with k_max:
        st.markdown(
            f"""
            <div style="
                background:#ffffff;
                border:1px solid #e2e8f0;
                border-top:4px solid #dc2626;
                border-radius:12px;
                padding:16px 20px;
                box-shadow:0 2px 10px rgba(15,23,42,0.03);
            ">
                <div style="font-size:11px; font-weight:700; color:#dc2626; text-transform:uppercase; letter-spacing:0.5px;">
                    Harga Termahal Hari Ini ({tgl_str_kpi})
                </div>
                <div style="font-size:26px; font-weight:800; color:#0f172a; margin:6px 0 4px 0;">
                    {high_prc_str}
                </div>
                <div style="font-size:13.5px; color:#334155; font-weight:600;">
                    {clean_comm_name(high_comm)}
                </div>
                <div style="font-size:12px; color:#64748b; margin-top:2px;">
                    Wilayah: <b>{clean_region_name(high_reg)}</b>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with k_min:
        st.markdown(
            f"""
            <div style="
                background:#ffffff;
                border:1px solid #e2e8f0;
                border-top:4px solid #059669;
                border-radius:12px;
                padding:16px 20px;
                box-shadow:0 2px 10px rgba(15,23,42,0.03);
            ">
                <div style="font-size:11px; font-weight:700; color:#059669; text-transform:uppercase; letter-spacing:0.5px;">
                    Harga Termurah Hari Ini ({tgl_str_kpi})
                </div>
                <div style="font-size:26px; font-weight:800; color:#0f172a; margin:6px 0 4px 0;">
                    {low_prc_str}
                </div>
                <div style="font-size:13.5px; color:#334155; font-weight:600;">
                    {clean_comm_name(low_comm)}
                </div>
                <div style="font-size:12px; color:#64748b; margin-top:2px;">
                    Wilayah: <b>{clean_region_name(low_reg)}</b>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='margin-bottom: 20px;'></div>", unsafe_allow_html=True)

        # ==========================================
    # VISUALISASI 1: 5 KOMODITAS TERMAHAL & TERMURAH + FILTER WILAYAH
    # ==========================================
    with st.container(border=True):
        st.markdown("#### 5 Komoditas Termahal & Termurah")
        st.caption("Perbandingan lima barang dengan harga rata-rata tertinggi dan terendah pada tanggal terbaru.")

        # Siapkan opsi filter Kabupaten/Kota
        df_v1_source = df_filtered[~df_filtered["region"].str.contains("Jawa Timur|Provinsi", case=False, na=False)].copy()
        if not df_v1_source.empty:
            df_v1_source["region_clean"] = df_v1_source["region"].apply(clean_region_name)
            avail_regs_v1 = sorted(df_v1_source["region_clean"].dropna().unique().tolist())
        else:
            avail_regs_v1 = []

        selected_reg_v1 = st.selectbox(
            "Pilih Kabupaten / Kota:",
            options=["Semua Wilayah (Rata-Rata Jawa Timur)"] + avail_regs_v1,
            key="v1_region_filter",
        )

        # Saring data sesuai wilayah yang dipilih
        if selected_reg_v1 != "Semua Wilayah (Rata-Rata Jawa Timur)" and not df_v1_source.empty:
            df_v1_reg = df_v1_source[df_v1_source["region_clean"] == selected_reg_v1].copy()
        else:
            df_v1_reg = df_filtered.copy()

        if not df_v1_reg.empty:
            target_date_v1 = df_v1_reg["tanggal"].max()
            df_v1_latest = df_v1_reg[df_v1_reg["tanggal"] == target_date_v1].copy()
            df_v1_latest["commodity_clean"] = df_v1_latest["commodity"].apply(clean_comm_name)

            df_v1_grp = (
                df_v1_latest.groupby("commodity_clean", as_index=False)["price"]
                .mean()
                .dropna(subset=["price"])
            )

            top5_expensive = df_v1_grp.sort_values(by="price", ascending=False).head(5).copy()
            top5_cheapest = df_v1_grp.sort_values(by="price", ascending=True).head(5).copy()

            st.caption(
                f"Wilayah: **{selected_reg_v1}** | Tanggal Data: **{target_date_v1.strftime('%d %b %Y')}**"
            )

            v1_col_max, v1_col_min = st.columns(2)

            with v1_col_max:
                st.markdown("**5 Komoditas Termahal**")
                if not top5_expensive.empty:
                    top5_expensive["label_rp"] = top5_expensive["price"].apply(
                        lambda x: f"Rp {x:,.0f}".replace(",", ".")
                    )
                    max_exp_val = top5_expensive["price"].max()
                    fig_exp = px.bar(
                        top5_expensive,
                        x="price",
                        y="commodity_clean",
                        orientation="h",
                        text="label_rp",
                        template="plotly_white",
                        color_discrete_sequence=["#dc2626"],
                    )
                    fig_exp.update_traces(
                        textposition="outside",
                        cliponaxis=False,
                        textfont=dict(size=10.5, color="#0f172a"),
                    )
                    fig_exp.update_layout(
                        height=300,
                        margin={"r": 80, "t": 10, "l": 10, "b": 10},
                        separators=".,",
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)",
                        dragmode=False,
                        xaxis=dict(
                            title="Harga (Rp)",
                            showgrid=True,
                            gridcolor="#f1f5f9",
                            fixedrange=True,
                            tickprefix="Rp ",
                            range=[0, max_exp_val * 1.28] if max_exp_val > 0 else None,
                        ),
                        yaxis=dict(autorange="reversed", title="", fixedrange=True),
                    )
                    st.plotly_chart(fig_exp, width="stretch", config=STATIC_PLOT_CONFIG)
                else:
                    st.info("Data komoditas termahal belum tersedia.")

            with v1_col_min:
                st.markdown("**5 Komoditas Termurah**")
                if not top5_cheapest.empty:
                    top5_cheapest["label_rp"] = top5_cheapest["price"].apply(
                        lambda x: f"Rp {x:,.0f}".replace(",", ".")
                    )
                    max_chp_val = top5_cheapest["price"].max()
                    fig_chp = px.bar(
                        top5_cheapest,
                        x="price",
                        y="commodity_clean",
                        orientation="h",
                        text="label_rp",
                        template="plotly_white",
                        color_discrete_sequence=["#059669"],
                    )
                    fig_chp.update_traces(
                        textposition="outside",
                        cliponaxis=False,
                        textfont=dict(size=10.5, color="#0f172a"),
                    )
                    fig_chp.update_layout(
                        height=300,
                        margin={"r": 80, "t": 10, "l": 10, "b": 10},
                        separators=".,",
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)",
                        dragmode=False,
                        xaxis=dict(
                            title="Harga (Rp)",
                            showgrid=True,
                            gridcolor="#f1f5f9",
                            fixedrange=True,
                            tickprefix="Rp ",
                            range=[0, max_chp_val * 1.28] if max_chp_val > 0 else None,
                        ),
                        yaxis=dict(autorange="reversed", title="", fixedrange=True),
                    )
                    st.plotly_chart(fig_chp, width="stretch", config=STATIC_PLOT_CONFIG)
                else:
                    st.info("Data komoditas termurah belum tersedia.")
        else:
            st.info("Data harga untuk wilayah yang dipilih belum tersedia.")

    st.markdown("<div style='margin-bottom: 20px;'></div>", unsafe_allow_html=True)

    # ==========================================
    # VISUALISASI 2: DAFTAR PERUBAHAN HARGA HARI INI (KONSEP KARTU RAMAH AWAM)
    # ==========================================
    with st.container(border=True):
        w_col1, w_col2 = st.columns([3, 1])
        with w_col1:
            st.markdown("#### Barang Paling Naik & Paling Turun Hari")
        with w_col2:
            daily_metric_mode = st.radio(
                "Urutkan Menurut:",
                options=["Rupiah (Rp)", "Persen (%)"],
                horizontal=True,
                key="daily_change_unit",
            )

        df_day_curr = (
            df[df["tanggal"].dt.date == date_curr_calc]
            .groupby("commodity", as_index=False)["price"]
            .mean()
            .rename(columns={"price": "price_now"})
        )
        df_day_prev = (
            df[df["tanggal"].dt.date == date_prev_calc]
            .groupby("commodity", as_index=False)["price"]
            .mean()
            .rename(columns={"price": "price_old"})
        )

        df_day_comp = pd.merge(df_day_curr, df_day_prev, on="commodity", how="inner")

        if not df_day_comp.empty and date_curr_calc != date_prev_calc:
            df_day_comp["commodity_clean"] = df_day_comp["commodity"].apply(clean_comm_name)
            df_day_comp["selisih_rp"] = df_day_comp["price_now"] - df_day_comp["price_old"]
            df_day_comp["selisih_pct"] = (df_day_comp["selisih_rp"] / df_day_comp["price_old"]) * 100

            sort_col = "selisih_rp" if daily_metric_mode == "Rupiah (Rp)" else "selisih_pct"

            min_threshold = 1 if daily_metric_mode == "Rupiah (Rp)" else 0.05
            top_risers = (
                df_day_comp[df_day_comp[sort_col] >= min_threshold]
                .sort_values(by=sort_col, ascending=False)
                .head(5)
                .copy()
            )
            top_fallers = (
                df_day_comp[df_day_comp[sort_col] <= -min_threshold]
                .sort_values(by=sort_col, ascending=True)
                .head(5)
                .copy()
            )

            st.caption(
                f"Perbandingan harga **{date_curr_calc.strftime('%d %b %Y')}** dibandingkan hari sebelumnya (**{date_prev_calc.strftime('%d %b %Y')}**)"
            )

            def render_mover_card(row, is_up=True):
                name = row["commodity_clean"]
                p_old = f"Rp {row['price_old']:,.0f}".replace(",", ".")
                p_now = f"Rp {row['price_now']:,.0f}".replace(",", ".")
                diff_rp = f"Rp {abs(row['selisih_rp']):,.0f}".replace(",", ".")
                pct_val = abs(row["selisih_pct"])
                pct_part = f" ({'+' if is_up else '-'}{pct_val:.1f}%)" if pct_val >= 0.05 else ""

                if is_up:
                    accent = "#dc2626"
                    bg = "#fef2f2"
                    badge_text = f"+{diff_rp}{pct_part}"
                else:
                    accent = "#059669"
                    bg = "#ecfdf5"
                    badge_text = f"-{diff_rp}{pct_part}"

                return f"""
                <div style="
                    display:flex;
                    justify-content:space-between;
                    align-items:center;
                    background:#ffffff;
                    border:1px solid #e2e8f0;
                    border-left:4px solid {accent};
                    border-radius:10px;
                    padding:12px 14px;
                    margin-bottom:8px;
                ">
                    <div>
                        <div style="font-weight:700; color:#0f172a; font-size:14px;">{name}</div>
                        <div style="color:#64748b; font-size:12px; margin-top:2px;">
                            {p_old} → <b style="color:#0f172a;">{p_now}</b>
                        </div>
                    </div>
                    <div style="
                        background:{bg};
                        color:{accent};
                        font-weight:700;
                        font-size:12px;
                        padding:5px 10px;
                        border-radius:999px;
                        white-space:nowrap;
                    ">
                        {badge_text}
                    </div>
                </div>
                """

            col_up, col_down = st.columns(2)

            with col_up:
                st.markdown("**5 Barang Paling Naik**")
                if not top_risers.empty:
                    cards_html = "".join(render_mover_card(r, is_up=True) for _, r in top_risers.iterrows())
                    st.markdown(cards_html, unsafe_allow_html=True)
                else:
                    st.info("Tidak ada barang yang mengalami kenaikan harga berarti.")

            with col_down:
                st.markdown("**5 Barang Paling Turun**")
                if not top_fallers.empty:
                    cards_html = "".join(render_mover_card(r, is_up=False) for _, r in top_fallers.iterrows())
                    st.markdown(cards_html, unsafe_allow_html=True)
                else:
                    st.info("Tidak ada barang yang mengalami penurunan harga berarti.")
        else:
            st.info("Data pembanding harian belum mencukupi. Pastikan rentang tanggal memiliki minimal 2 hari berbeda.")

    st.markdown("<div style='margin-bottom: 20px;'></div>", unsafe_allow_html=True)

    # ==========================================
    # VISUALISASI 3: PERBANDINGAN HARGA PER KELOMPOK BARANG (KATEGORI)
    # ==========================================
    with st.container(border=True):
        st.markdown("#### Grafik Harga per Kategori")
        st.caption("Menampilkan rata-rata harga per satuan pada masing-masing kelompok kebutuhan pokok pada tanggal terbaru.")

        df_cat_latest = latest.copy()
        if not df_cat_latest.empty:
            df_cat_latest["Kelompok Barang"] = df_cat_latest["commodity"].apply(map_commodity_category)

            df_cat_prev = df[df["tanggal"].dt.date == date_prev_calc].copy()
            df_cat_prev["Kelompok Barang"] = df_cat_prev["commodity"].apply(map_commodity_category)

            cat_now_grp = (
                df_cat_latest.groupby("Kelompok Barang", as_index=False)
                .agg(rata_harga=("price", "mean"), jumlah_barang=("commodity", "nunique"))
            )
            cat_prev_grp = (
                df_cat_prev.groupby("Kelompok Barang", as_index=False)["price"]
                .mean()
                .rename(columns={"price": "rata_harga_lalu"})
            )

            cat_summary = pd.merge(cat_now_grp, cat_prev_grp, on="Kelompok Barang", how="left")
            cat_summary = cat_summary.sort_values(by="rata_harga", ascending=False).reset_index(drop=True)

            def format_cat_label(row):
                hrg_str = f"Rp {row['rata_harga']:,.0f}".replace(",", ".")
                if pd.notna(row["rata_harga_lalu"]) and row["rata_harga_lalu"] > 0:
                    pct_chg = ((row["rata_harga"] - row["rata_harga_lalu"]) / row["rata_harga_lalu"]) * 100
                    if pct_chg > 0.05:
                        return f"{hrg_str} (Naik +{pct_chg:.1f}%)"
                    elif pct_chg < -0.05:
                        return f"{hrg_str} (Turun {pct_chg:.1f}%)"
                return f"{hrg_str} (Stabil)"

            cat_summary["label_kategori"] = cat_summary.apply(format_cat_label, axis=1)

            max_cat_val = cat_summary["rata_harga"].max()
            fig_cat = px.bar(
                cat_summary,
                x="rata_harga",
                y="Kelompok Barang",
                orientation="h",
                text="label_kategori",
                template="plotly_white",
                labels={"rata_harga": "Rata-Rata Harga (Rp)", "Kelompok Barang": "Kelompok Barang"},
                color_discrete_sequence=["#059669"],
            )
            fig_cat.update_traces(
                textposition="outside",
                cliponaxis=False,
                textfont=dict(size=11, color="#0f172a"),
            )
            fig_cat.update_layout(
                height=340,
                margin={"r": 120, "t": 15, "l": 15, "b": 15},
                separators=".,",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                dragmode=False,
                xaxis=dict(
                    showgrid=True,
                    gridcolor="#e2e8f0",
                    fixedrange=True,
                    tickprefix="Rp ",
                    range=[0, max_cat_val * 1.28] if pd.notna(max_cat_val) and max_cat_val > 0 else None,
                ),
                yaxis=dict(autorange="reversed", title="", fixedrange=True),
            )
            st.plotly_chart(fig_cat, width="stretch", config=STATIC_PLOT_CONFIG)
        else:
            st.info("Data kelompok barang tidak tersedia pada periode ini.")

    st.markdown("<div style='margin-bottom: 20px;'></div>", unsafe_allow_html=True)

    # ==========================================
    # VISUALISASI 4: TOP 10 KABUPATEN / KOTA PER KOMODITAS
    # ==========================================
    with st.container(border=True):
        st.markdown("#### Grafik Top 10 Kabupaten / Kota Berdasarkan Komoditas")

        df_reg_top10 = df_filtered[~df_filtered["region"].str.contains("Jawa Timur|Provinsi", case=False, na=False)].copy()

        if not df_reg_top10.empty:
            df_reg_top10["region_clean"] = df_reg_top10["region"].apply(clean_region_name)
            df_reg_top10["commodity_clean"] = df_reg_top10["commodity"].apply(clean_comm_name)

            avail_comms_top10 = sorted(df_reg_top10["commodity_clean"].dropna().unique().tolist())

            if avail_comms_top10:
                f_col1, f_col2 = st.columns([3, 1])
                with f_col1:
                    selected_top10_comm = st.selectbox(
                        "Pilih Komoditas:",
                        options=avail_comms_top10,
                        key="top10_comm_filter",
                    )
                with f_col2:
                    sort_order_top10 = st.radio(
                        "Urutkan Berdasarkan:",
                        options=["Harga Tertinggi", "Harga Termurah"],
                        horizontal=True,
                        key="top10_sort_order",
                    )

                df_comm_top10 = df_reg_top10[df_reg_top10["commodity_clean"] == selected_top10_comm].copy()
                target_date_top10 = df_comm_top10["tanggal"].max() if not df_comm_top10.empty else df_reg_top10["tanggal"].max()
                df_target_top10 = df_comm_top10[df_comm_top10["tanggal"] == target_date_top10]

                df_grouped_top10 = df_target_top10.groupby("region_clean", as_index=False)["price"].mean().dropna(subset=["price"])

                is_ascending = sort_order_top10 == "Harga Termurah"
                df_top10_chart = df_grouped_top10.sort_values(by="price", ascending=is_ascending).head(10)

                if not df_top10_chart.empty:
                    df_top10_chart["label_rp"] = df_top10_chart["price"].apply(
                        lambda x: f"Rp {x:,.0f}".replace(",", ".")
                    )
                    bar_color = "#2563eb" if sort_order_top10 == "Harga Tertinggi" else "#059669"

                    st.caption(
                        f"Menampilkan 10 Kabupaten / Kota dengan **{sort_order_top10.lower()}** untuk **{selected_top10_comm}** per tanggal **{target_date_top10.strftime('%d %b %Y')}**"
                    )

                    fig_top10_reg = px.bar(
                        df_top10_chart,
                        x="price",
                        y="region_clean",
                        orientation="h",
                        text="label_rp",
                        template="plotly_white",
                        labels={"price": "Harga (Rp)", "region_clean": "Kabupaten / Kota"},
                        color_discrete_sequence=[bar_color],
                    )
                    max_val = df_top10_chart["price"].max()
                    fig_top10_reg.update_traces(
                        textposition="outside",
                        cliponaxis=False,
                        textfont=dict(size=11, color="#0f172a"),
                    )
                    fig_top10_reg.update_layout(
                        height=380,
                        margin={"r": 70, "t": 15, "l": 15, "b": 15},
                        separators=".,",
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)",
                        dragmode=False,
                        xaxis=dict(
                            showgrid=True,
                            gridcolor="#e2e8f0",
                            fixedrange=True,
                            tickprefix="Rp ",
                            range=[0, max_val * 1.18] if pd.notna(max_val) and max_val > 0 else None,
                        ),
                        yaxis=dict(autorange="reversed", title="", fixedrange=True),
                    )
                    st.plotly_chart(fig_top10_reg, width="stretch", config=STATIC_PLOT_CONFIG)
                else:
                    st.info("Data wilayah untuk komoditas ini tidak tersedia pada tanggal terpilih.")
            else:
                st.warning("Belum ada data komoditas yang tersedia untuk difilter.")
        else:
            st.warning("Data rincian Kabupaten / Kota belum tersedia di database.")

    st.markdown("<div style='margin-bottom: 24px;'></div>", unsafe_allow_html=True)
    st.markdown("---")
    st.markdown("### Data Rincian (Tabel Lengkap)")
    st.caption("Tabel di bawah ini menyajikan angka detail sebagai pelengkap grafik di atas.")

    # ==========================================
    # TABEL 1 (DI BAWAH): PERBANDINGAN HARGA RATA-RATA JAWA TIMUR
    # ==========================================
    with st.container(border=True):
        lbl_curr = date_curr_calc.strftime("%d/%m/%Y")
        lbl_prev = date_prev_calc.strftime("%d/%m/%Y")

        st.markdown("#### Tabel Perbandingan Harga Rata-Rata Bahan Pokok Jawa Timur")
        st.caption(f"Perbandingan perubahan harga antara tanggal **{lbl_prev}** dan **{lbl_curr}**")

        df_curr = df[df["tanggal"].dt.date == date_curr_calc].groupby("commodity", as_index=False)["price"].mean()
        df_curr.rename(columns={"price": "price_curr"}, inplace=True)

        df_prev = df[df["tanggal"].dt.date == date_prev_calc].groupby("commodity", as_index=False)["price"].mean()
        df_prev.rename(columns={"price": "price_prev"}, inplace=True)

        df_prov_merged = pd.merge(df_curr, df_prev, on="commodity", how="outer")

        if not df_prov_merged.empty:
            df_prov_merged = df_prov_merged.sort_values(by="commodity").reset_index(drop=True)
            df_prov_merged["No"] = df_prov_merged.index + 1

            def extract_unit(comm_name):
                if "/" in str(comm_name):
                    return str(comm_name).split("/")[-1].strip()
                return "kg"

            df_prov_merged["Satuan"] = df_prov_merged["commodity"].apply(extract_unit)
            df_prov_merged["Nama Barang"] = df_prov_merged["commodity"]

            def fmt_num(val):
                if pd.isna(val) or val == 0:
                    return "-"
                return f"Rp {val:,.0f}".replace(",", ".")

            def calc_change(row):
                curr = row["price_curr"]
                prev = row["price_prev"]
                if pd.isna(curr) or pd.isna(prev):
                    return "-"
                diff = curr - prev
                if diff > 0:
                    return f"🔴 Naik +Rp {diff:,.0f}".replace(",", ".")
                elif diff < 0:
                    return f"🟢 Turun -Rp {abs(diff):,.0f}".replace(",", ".")
                else:
                    return "⚪ Tetap (Rp 0)"

            col_prev_name = f"Harga ({lbl_prev})"
            col_curr_name = f"Harga ({lbl_curr})"
            if col_prev_name == col_curr_name:
                col_prev_name += " (Awal)"
                col_curr_name += " (Akhir)"

            df_prov_merged[col_prev_name] = df_prov_merged["price_prev"].apply(fmt_num)
            df_prov_merged[col_curr_name] = df_prov_merged["price_curr"].apply(fmt_num)
            df_prov_merged["Status Perubahan"] = df_prov_merged.apply(calc_change, axis=1)

            cols_show = ["No", "Nama Barang", "Satuan", col_prev_name, col_curr_name, "Status Perubahan"]

            st.dataframe(
                df_prov_merged[cols_show],
                column_config={
                    "No": st.column_config.NumberColumn("No", width="small"),
                    "Nama Barang": st.column_config.TextColumn("Nama Barang", width="large"),
                    "Satuan": st.column_config.TextColumn("Satuan", width="small"),
                    col_prev_name: st.column_config.TextColumn(col_prev_name, width="medium"),
                    col_curr_name: st.column_config.TextColumn(col_curr_name, width="medium"),
                    "Status Perubahan": st.column_config.TextColumn("Status Perubahan", width="medium"),
                },
                width="stretch",
                hide_index=True,
                height=360,
            )
        else:
            st.info("Data tidak ditemukan untuk perbandingan tanggal yang dipilih.")

    st.markdown("<div style='margin-bottom: 20px;'></div>", unsafe_allow_html=True)

    # ==========================================
    # TABEL 2 (DI BAWAH): DETAIL HARGA PER KABUPATEN / KOTA
    # ==========================================
    with st.container(border=True):
        st.markdown("#### Tabel Harga per Kabupaten / Kota (38 Wilayah)")

        df_reg_all = df_filtered[~df_filtered["region"].str.contains("Jawa Timur|Provinsi", case=False, na=False)].copy()

        if not df_reg_all.empty:
            df_reg_all["region_clean"] = df_reg_all["region"].apply(clean_region_name)
            df_reg_all["commodity_clean"] = df_reg_all["commodity"].apply(clean_comm_name)

            avail_comms_tab1 = sorted(df_reg_all["commodity_clean"].dropna().unique().tolist())

            if avail_comms_tab1:
                selected_detail_comm = st.selectbox(
                    "Pilih Nama Barang untuk Melihat Harga di Semua Kabupaten / Kota:",
                    options=avail_comms_tab1,
                    key="detail_comm_tab1_fix38",
                )

                df_comm_reg = df_reg_all[df_reg_all["commodity_clean"] == selected_detail_comm].copy()
                target_date_tab1 = df_comm_reg["tanggal"].max() if not df_comm_reg.empty else df_reg_all["tanggal"].max()
                df_target_date = df_comm_reg[df_comm_reg["tanggal"] == target_date_tab1]

                df_latest_per_reg = df_target_date.groupby("region_clean", as_index=False)["price"].mean()
                df_master = pd.DataFrame({"region_clean": [clean_region_name(w) for w in MASTER_38_WILAYAH]})
                df_merged = pd.merge(df_master, df_latest_per_reg[["region_clean", "price"]], on="region_clean", how="left")
                df_merged.rename(columns={"region_clean": "Kabupaten / Kota", "price": "Harga Rata-Rata"}, inplace=True)

                df_comm_display = df_merged.sort_values(by="Harga Rata-Rata", ascending=False, na_position="last").reset_index(drop=True)
                valid_count = len(df_comm_display.dropna(subset=["Harga Rata-Rata"]))
                st.caption(f"Tanggal Data: **{target_date_tab1.strftime('%d %b %Y') if pd.notna(target_date_tab1) else '-'}** | Wilayah Terdata: **{valid_count} dari 38 Wilayah**")

                st.dataframe(
                    df_comm_display[["Kabupaten / Kota", "Harga Rata-Rata"]],
                    column_config={
                        "Kabupaten / Kota": st.column_config.TextColumn("Kabupaten / Kota", width="medium"),
                        "Harga Rata-Rata": st.column_config.NumberColumn("Harga Rata-Rata", format="Rp %,.0f", width="small"),
                    },
                    width="stretch",
                    hide_index=True,
                    height=360,
                )
            else:
                st.warning("Belum ada data komoditas per kabupaten/kota yang tersedia.")
        else:
            st.warning("Data rincian Kabupaten / Kota belum tersedia di database.")

# ------------------------------------------
# TAB 3: BANDINGKAN DUA WILAYAH
# ------------------------------------------
with tab3:
    st.markdown("### Perbandingan Antar Wilayah")
    st.caption("Pilih dua daerah di bawah ini untuk membandingkan harga barang pokok secara langsung.")

    all_regs = sorted(latest["region"].unique().tolist())
    if len(all_regs) >= 2:
        with st.container(border=True):
            k1, k2 = st.columns(2)
            with k1:
                city_a = st.selectbox("Wilayah Pertama:", options=all_regs, index=0, key="tab3_city_a")
            with k2:
                default_b_idx = 1 if len(all_regs) > 1 else 0
                city_b = st.selectbox("Wilayah Kedua:", options=all_regs, index=default_b_idx, key="tab3_city_b")

            kat_options = ["Semua Kelompok"] + list(CATEGORY_MAPPING.keys())
            selected_tab3_cat = st.selectbox("Filter Kelompok Barang:", options=kat_options, key="tab3_cat_filter")

        if city_a == city_b:
            st.warning("Silakan pilih dua wilayah yang berbeda untuk dibandingkan.")
        else:
            latest_a = latest[latest["region"] == city_a].copy()
            latest_b = latest[latest["region"] == city_b].copy()

            if selected_tab3_cat != "Semua Kelompok":
                keywords = CATEGORY_MAPPING[selected_tab3_cat]
                pattern = "|".join(keywords)
                latest_a = latest_a[latest_a["commodity"].str.contains(pattern, case=False, na=False)]
                latest_b = latest_b[latest_b["commodity"].str.contains(pattern, case=False, na=False)]

            top10_a = latest_a.groupby("commodity", as_index=False)["price"].mean().sort_values(by="price", ascending=False).head(10)
            top10_b = latest_b.groupby("commodity", as_index=False)["price"].mean().sort_values(by="price", ascending=False).head(10)

            with st.container(border=True):
                st.markdown(f"#### Grafik 10 Barang Termahal di Masing-Masing Wilayah ({selected_tab3_cat})")

                shared_max_t3 = max(
                    top10_a["price"].max() if not top10_a.empty else 0,
                    top10_b["price"].max() if not top10_b.empty else 0,
                ) * 1.25

                g_col1, g_col2 = st.columns(2)

                with g_col1:
                    if not top10_a.empty:
                        top10_a["label_rp"] = top10_a["price"].apply(lambda x: f"Rp {x:,.0f}".replace(",", "."))
                        fig_a = px.bar(
                            top10_a,
                            x="price",
                            y="commodity",
                            orientation="h",
                            text="label_rp",
                            title=f"<b>{city_a}</b>",
                            template="plotly_white",
                            color_discrete_sequence=["#059669"],
                        )
                        fig_a.update_traces(
                            textposition="outside",
                            cliponaxis=False,
                            textfont=dict(size=10.5, color="#0f172a"),
                        )
                        fig_a.update_layout(
                            height=400,
                            margin={"r": 75, "t": 40, "l": 15, "b": 15},
                            separators=".,",
                            paper_bgcolor="rgba(0,0,0,0)",
                            plot_bgcolor="rgba(0,0,0,0)",
                            dragmode=False,
                            xaxis=dict(title="Harga (Rp)", fixedrange=True, tickprefix="Rp ", range=[0, shared_max_t3]),
                            yaxis=dict(title="", autorange="reversed", fixedrange=True),
                        )
                        st.plotly_chart(fig_a, width="stretch", config=STATIC_PLOT_CONFIG)
                    else:
                        st.info(f"Tidak ada data barang untuk {city_a}")

                with g_col2:
                    if not top10_b.empty:
                        top10_b["label_rp"] = top10_b["price"].apply(lambda x: f"Rp {x:,.0f}".replace(",", "."))
                        fig_b = px.bar(
                            top10_b,
                            x="price",
                            y="commodity",
                            orientation="h",
                            text="label_rp",
                            title=f"<b>{city_b}</b>",
                            template="plotly_white",
                            color_discrete_sequence=["#2563eb"],
                        )
                        fig_b.update_traces(
                            textposition="outside",
                            cliponaxis=False,
                            textfont=dict(size=10.5, color="#0f172a"),
                        )
                        fig_b.update_layout(
                            height=400,
                            margin={"r": 75, "t": 40, "l": 15, "b": 15},
                            separators=".,",
                            paper_bgcolor="rgba(0,0,0,0)",
                            plot_bgcolor="rgba(0,0,0,0)",
                            dragmode=False,
                            xaxis=dict(title="Harga (Rp)", fixedrange=True, tickprefix="Rp ", range=[0, shared_max_t3]),
                            yaxis=dict(title="", autorange="reversed", fixedrange=True),
                        )
                        st.plotly_chart(fig_b, width="stretch", config=STATIC_PLOT_CONFIG)
                    else:
                        st.info(f"Tidak ada data barang untuk {city_b}")

            st.markdown("<div style='margin-bottom: 24px;'></div>", unsafe_allow_html=True)
            st.markdown("---")

            df_a_full = latest_a.groupby("commodity")["price"].mean()
            df_b_full = latest_b.groupby("commodity")["price"].mean()

            comp_df = pd.DataFrame({"Harga di " + city_a: df_a_full, "Harga di " + city_b: df_b_full}).dropna()

            if not comp_df.empty:
                comp_df["Selisih Harga (Rp)"] = comp_df["Harga di " + city_a] - comp_df["Harga di " + city_b]
                comp_df["Selisih (%)"] = (comp_df["Selisih Harga (Rp)"] / comp_df["Harga di " + city_b]) * 100
                comp_df.index.name = "Nama Barang"

                st.markdown("#### Tabel Perbandingan Harga Barang yang Sama")
                st.dataframe(
                    comp_df.style.format(
                        {
                            "Harga di " + city_a: "Rp {:,.0f}",
                            "Harga di " + city_b: "Rp {:,.0f}",
                            "Selisih Harga (Rp)": "Rp {:+,.0f}",
                            "Selisih (%)": "{:+.1f}%",
                        }
                    ),
                    width="stretch",
                )
            else:
                st.info("Tidak ada barang yang sama untuk dibandingkan pada tabel.")

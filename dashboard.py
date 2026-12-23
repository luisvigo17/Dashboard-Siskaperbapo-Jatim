from datetime import date, datetime, timedelta
import json
import os
import re
import subprocess
import sys
import zipfile
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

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
# 2. INJEKSI STYLES (BERSIH, MODERN & TERKUNCI LIGHT MODE)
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

    /* Paksa Tombol, Dropdown, Input & Popover Jadi Putih */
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
    div[data-testid="stDateInput"] input,
    div[data-baseweb="popover"] > div,
    ul[role="listbox"] {
        background-color: #ffffff !important;
        color: #0f172a !important;
        border-color: #cbd5e1 !important;
    }
    div[data-baseweb="select"] span,
    div[data-baseweb="select"] svg,
    ul[role="listbox"] li {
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
                        paper_bgcolor="#ffffff",
                        plot_bgcolor="#ffffff",
                        font=dict(color="#0f172a"),
                        dragmode=False,
                        xaxis=dict(
                            title="Harga (Rp)",
                            title_font=dict(color="#0f172a"),
                            tickfont=dict(color="#334155"),
                            showgrid=True,
                            gridcolor="#f1f5f9",
                            fixedrange=True,
                            tickprefix="Rp ",
                            range=[0, max_exp_val * 1.28] if max_exp_val > 0 else None,
                        ),
                        yaxis=dict(
                            autorange="reversed",
                            title="",
                            tickfont=dict(color="#0f172a"),
                            fixedrange=True,
                        ),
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
                        paper_bgcolor="#ffffff",
                        plot_bgcolor="#ffffff",
                        font=dict(color="#0f172a"),
                        dragmode=False,
                        xaxis=dict(
                            title="Harga (Rp)",
                            title_font=dict(color="#0f172a"),
                            tickfont=dict(color="#334155"),
                            showgrid=True,
                            gridcolor="#f1f5f9",
                            fixedrange=True,
                            tickprefix="Rp ",
                            range=[0, max_chp_val * 1.28] if max_chp_val > 0 else None,
                        ),
                        yaxis=dict(
                            autorange="reversed",
                            title="",
                            tickfont=dict(color="#0f172a"),
                            fixedrange=True,
                        ),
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
            st.markdown("#### Barang Paling Naik & Paling Turun Hari Ini")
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
            st.info("Data pembanding harian belum mencukupi untuk tanggal yang dipilih.")

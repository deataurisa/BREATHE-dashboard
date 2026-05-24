import streamlit as st
import plotly.graph_objects as go
from PIL import Image
import plotly.express as px
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# =========================================================
# PAGE CONFIG
# =========================================================

st.set_page_config(
    page_title="BREATHE Dashboard",
    layout="wide",
 #   page_icon="🌿",
    initial_sidebar_state="expanded"
)

# =========================================================
# SESSION STATE INIT
# =========================================================

if "selected_halte" not in st.session_state:
    st.session_state.selected_halte = None

if "system_active" not in st.session_state:
    st.session_state.system_active = True

if "fan_mode" not in st.session_state:
    st.session_state.fan_mode = "Otomatis"

if "halte_active" not in st.session_state:
    st.session_state.halte_active = {f"Halte {i}": True for i in range(1, 9)}

# =========================================================
# DUMMY DATA
# =========================================================

halte_data = [
    {"name": "HALTE 1", "aqi": 35,  "status": "Baik",        "so2": 8,   "co": 1.2, "pm25": 10, "pm10": 18, "loc": "Area Furnace A"},
    {"name": "HALTE 2", "aqi": 42,  "status": "Baik",        "so2": 10,  "co": 1.5, "pm25": 14, "pm10": 22, "loc": "Area Kantin"},
    {"name": "HALTE 3", "aqi": 68,  "status": "Sedang",      "so2": 22,  "co": 3.1, "pm25": 28, "pm10": 45, "loc": "Area Smelter B"},
    {"name": "HALTE 4", "aqi": 72,  "status": "Sedang",      "so2": 25,  "co": 3.4, "pm25": 30, "pm10": 50, "loc": "Pintu Masuk"},
    {"name": "HALTE 5", "aqi": 115, "status": "Tidak Sehat", "so2": 48,  "co": 5.8, "pm25": 55, "pm10": 88, "loc": "Area Furnace C"},
    {"name": "HALTE 6", "aqi": 128, "status": "Tidak Sehat", "so2": 55,  "co": 6.2, "pm25": 62, "pm10": 95, "loc": "Area Produksi D"},
    {"name": "HALTE 7", "aqi": 28,  "status": "Baik",        "so2": 6,   "co": 0.9, "pm25": 8,  "pm10": 14, "loc": "Area Parkir"},
    {"name": "HALTE 8", "aqi": 81,  "status": "Sedang",      "so2": 30,  "co": 4.0, "pm25": 38, "pm10": 60, "loc": "Area Logistik"},
]

# Weekly pollutant data (7 days)
days = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
np.random.seed(42)

weekly_data = pd.DataFrame({
    "Hari": days,
    "SO₂ (µg/m³)":  [42, 38, 55, 61, 48, 32, 29],
    "CO (mg/m³)":   [3.2, 2.8, 4.1, 4.8, 3.6, 2.4, 2.1],
    "PM₂.₅ (µg/m³)":[28, 25, 38, 42, 31, 20, 18],
    "PM₁₀ (µg/m³)": [45, 40, 62, 68, 50, 32, 28],
    "NOx (µg/m³)":  [18, 15, 24, 28, 20, 12, 10],
})

# Hourly data for halte detail
hours = [f"{h:02d}:00" for h in range(6, 22)]
def gen_hourly(base, noise=0.15):
    vals = [base * (1 + noise * np.sin(i/3) + np.random.normal(0, 0.05)) for i in range(len(hours))]
    return [round(max(v, 0), 2) for v in vals]

# Power data
power_days = days
night_consumption = [18, 22, 20, 25, 19, 17, 21]
day_stored      = [85, 78, 90, 72, 88, 95, 92]

# =========================================================
# HELPER FUNCTIONS
# =========================================================

def get_status_color(status):
    return {
        "Baik":        "#4CAF50",
        "Sedang":      "#FFC107",
        "Tidak Sehat": "#FF9800",
        "Sangat Tidak Sehat": "#F44336",
    }.get(status, "#9E9E9E")

def get_aqi_color(aqi):
    if aqi <= 50:   return "#4CAF50"
    if aqi <= 100:  return "#FFC107"
    if aqi <= 150:  return "#FF9800"
    if aqi <= 200:  return "#F44336"
    return "#9C27B0"

def donut_chart(title, value, max_val, unit, color):
    remaining = max(max_val - value, 0)
    fig = go.Figure(go.Pie(
        values=[value, remaining],
        labels=[title, ""],
        hole=0.72,
        marker=dict(colors=[color, "#e8f5e9"], line=dict(width=0)),
        textinfo="none",
        hoverinfo="label+value",
        showlegend=False,
    ))
    fig.update_layout(
        margin=dict(t=10, b=10, l=10, r=10),
        height=170,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        annotations=[dict(
            text=f"<b>{value}</b><br><span style='font-size:10px'>{unit}</span>",
            x=0.5, y=0.5, font_size=16, showarrow=False,
            font=dict(color="#1F2937")
        )]
    )
    return fig

# =========================================================
# CUSTOM CSS
# =========================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Poppins', sans-serif;
}
.main { background-color: #d3e3d3; }
.block-container { padding-top: 1.5rem; padding-left: 2rem; padding-right: 2rem; }
#MainMenu, footer, { visibility: hidden; }

/* SIDEBAR */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0d3b2e, #14543f) !important;
    border-right: 1px solid rgba(255,255,255,0.1);
}
section[data-testid="stSidebar"] > div {
    background: transparent !important;
}
.sidebar-title   { font-size: 36px; font-weight: 800; color: white; margin-bottom: 0; }
.sidebar-sub     { color: rgba(255,255,255,0.75); font-size: 12px; margin-top: -8px; line-height: 1.4; }
.sidebar-divider { border-top: 1px solid rgba(255,255,255,0.15); margin: 16px 0; }

/* FORCE SIDEBAR TEXT COLOR */
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] div {
    color: white !important;
}

/* Sidebar radio nav styling */
div[data-testid="stSidebar"] .stRadio > label {
    display: none !important;
}
div[data-testid="stSidebar"] .stRadio > div {
    display: flex;
    flex-direction: column;
    gap: 4px;
}
div[data-testid="stSidebar"] .stRadio > div > label {
    background: transparent;
    border-radius: 12px;
    padding: 10px 14px;
    color: #F5F5F5 !important;
    font-size: 15px;
    font-weight: 500;
    cursor: pointer;
    transition: background 0.2s;
    border: none;
}
div[data-testid="stSidebar"] .stRadio > div > label:hover {
    background: rgba(255,255,255,0.1) !important;
}
div[data-testid="stSidebar"] .stRadio > div > label[data-baseweb="radio"] {
    background: #2E7D5B !important;
}
div[data-testid="stSidebar"] .stRadio input[type="radio"] {
    display: none !important;
}
div[data-testid="stSidebar"] .stRadio > div > label > div:first-child {
    display: none !important;
}
div[data-testid="stSidebar"] .stRadio > div > label > div {
    color: #F5F5F5 !important;
    font-size: 15px;
}
div[data-testid="stSidebar"] .stRadio > div [aria-checked="true"] {
    background: #2E7D5B !important;
    border-radius: 12px;
}

/* HEADER */
.big-title    { font-size: 48px; font-weight: 800; color: #1a2e1a; line-height: 2; }
.sub-title    { font-size: 18px; color: #2e4a2e; margin-top: 4px; }
.description  { color: #3f5e3f; font-size: 14px; margin-top: 8px; }

/* CARDS */
.card {
    background: #e6f2e6;
    border-radius: 18px;
    padding: 22px;
    box-shadow: 0 4px 14px rgba(0,0,0,0.08);
    margin-bottom: 16px;
    transition: transform 0.2s;
}
.card:hover { transform: translateY(-3px); }
.metric-title { color: #5a7a5a; font-size: 14px; margin-bottom: 8px; font-weight: 600; }
.metric-value { font-size: 40px; font-weight: 800; color: #1F2937; }
.metric-status { color: #6B7280; font-size: 13px; margin-top: 4px; }

/* HALTE CARDS — compact 4-column size */
.halte-card {
    background: white;
    border-radius: 14px;
    padding: 14px 16px;
    box-shadow: 0 3px 10px rgba(0,0,0,0.07);
    margin-bottom: 10px;
    cursor: pointer;
    transition: transform 0.2s, box-shadow 0.2s;
    border-left: 4px solid #ccc;
    min-height: 120px;
}
.halte-card:hover { transform: translateY(-3px); box-shadow: 0 6px 20px rgba(0,0,0,0.12); }
.halte-title  { font-size: 13px; font-weight: 700; color: #374151; margin-bottom: 1px; }
.halte-loc    { font-size: 10px; color: #9CA3AF; margin-bottom: 8px; }
.aqi-number   { font-size: 34px; font-weight: 800; color: #1F2937; line-height: 1; }
.halte-status { font-size: 12px; font-weight: 600; margin-top: 3px; }

/* INFO BAR */
.info-bar {
    background: #e6f2e6;
    border-radius: 16px;
    padding: 16px;
    box-shadow: 0 4px 10px rgba(0,0,0,0.06);
    text-align: center;
    color: #1F2937;
    font-size: 14px;
    margin-top: 30px;
}

/* LEGEND */
.legend-bar {
    background: white;
    border-radius: 16px;
    padding: 18px 24px;
    box-shadow: 0 4px 10px rgba(0,0,0,0.06);
    display: flex;
    gap: 24px;
    flex-wrap: wrap;
    align-items: center;
    color: #374151;
    font-size: 13px;
}

/* SECTION TITLE */
.section-title {
    font-size: 20px;
    font-weight: 800;
    color: #1a2e1a;
    margin: 20px 0 12px 0;
}

/* BACK BUTTON */
.stButton>button {
    background: #14543f;
    color: white;
    border: none;
    border-radius: 10px;
    padding: 8px 20px;
    font-weight: 600;
    font-size: 14px;
    cursor: pointer;
    transition: 0.2s;
}
.stButton>button:hover { background: #0d3b2e; transform: translateY(-1px); }

/* TOGGLE */
.stToggle { color: #1a2e1a !important; }

/* PAGE TITLE */
.page-title {
    font-size: 28px;
    font-weight: 800;
    color: #1a2e1a;
    margin-bottom: 4px;
    margin-top: 20px;
}
.page-sub {
    font-size: 14px;
    color: #4a6a4a;
    margin-bottom: 20px;
}

/* POWER CARD */
.power-card {
    background: white;
    border-radius: 18px;
    padding: 22px;
    box-shadow: 0 4px 14px rgba(0,0,0,0.08);
    margin-bottom: 16px;
}
.power-title  { font-size: 13px; color: #6B7280; font-weight: 600; margin-bottom: 6px; }
.power-value  { font-size: 38px; font-weight: 800; color: #1F2937; }
.power-sub    { font-size: 12px; color: #9CA3AF; margin-top: 4px; }

/* ADMIN CARD */
.admin-card {
    background: white;
    border-radius: 24px;
    padding: 40px;
    box-shadow: 0 8px 30px rgba(0,0,0,0.1);
    text-align: center;
    max-width: 380px;
    margin: 40px auto;
}
.admin-avatar {
    width: 90px; height: 90px;
    background: linear-gradient(135deg, #14543f, #4CAF50);
    border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 38px;
    margin: 0 auto 16px auto;
}
.admin-name { font-size: 22px; font-weight: 800; color: #1F2937; }
.admin-role { font-size: 14px; color: #6B7280; margin-top: 4px; }
.admin-badge {
    display: inline-block;
    background: #e8f5e9;
    color: #14543f;
    border-radius: 20px;
    padding: 4px 14px;
    font-size: 12px;
    font-weight: 600;
    margin-top: 12px;
}

/* SETTING CARD */
.setting-card {
    background: white;
    border-radius: 16px;
    padding: 20px 24px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.07);
    margin-bottom: 14px;
}
.setting-title { font-size: 15px; font-weight: 700; color: #1F2937; }
.setting-sub   { font-size: 12px; color: #9CA3AF; margin-top: 2px; }
</style>
""", unsafe_allow_html=True)

# =========================================================
# SIDEBAR
# =========================================================


with st.sidebar:

    col1, col2 = st.columns([1, 2])

    with col1:
        st.image("LogoBREATHE.svg", width=50)

    with col2:
        st.markdown("""
        <div style="
            margin-top:-10px;
            margin-left:-25px;
        ">
            <div style="
                font-size:35px;
                font-weight:800;
                color:white;
                line-height:1;
                margin-top:19px;
                margin-bottom:0px;
            ">
                BREATHE
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<hr>", unsafe_allow_html=True)

    st.markdown("""
            <div style="
                font-size:12px;
                color:rgba(255,255,255,0.75);
                margin-top:-50px;
                margin-bottom:20px;
                line-height:1.3;
            ">
                Barrier of Renewable Energy &<br>
                Advanced Technology for<br>
                Healthy Environment
            </div>
        </div>
    """, unsafe_allow_html=True)

    selected = st.radio(
        "nav",
        options=[
            "  Beranda",
            "  Laporan",
            "  Peta Halte",
            "  Pengaturan",
            "  Admin",
        ],
        label_visibility="collapsed",
        key="sidebar_nav"
    )

    # Strip emoji prefix to get clean page name
    selected = selected.split("  ", 1)[1]

    st.markdown("<div class='sidebar-divider'></div>", unsafe_allow_html=True)

    status_dot = "🟢" if st.session_state.system_active else "🔴"
    st.markdown(f"""
    <div style="color:rgba(255,255,255,0.7); font-size:12px; padding: 0 8px;">
        {status_dot} Sistem {'Aktif' if st.session_state.system_active else 'Nonaktif'}<br>
        <span style="color:rgba(255,255,255,0.5)">Update: {datetime.now().strftime('%H:%M WIB')}</span>
    </div>
    """, unsafe_allow_html=True)

# =========================================================
# PAGE: BERANDA
# =========================================================

if selected == "Beranda":

    # --- Halte Detail View ---
    if st.session_state.selected_halte is not None:
        h = halte_data[st.session_state.selected_halte]

        st.markdown("""
        <div style="margin-top:20px;">
        </div>
        """, unsafe_allow_html=True)

        if st.button("← Kembali ke Beranda"):
            st.session_state.selected_halte = None
            st.rerun()

        st.markdown(f"""
        <div class="page-title"> {h['name']} — Detail Monitoring</div>
        <div class="page-sub">{h['loc']} &nbsp;|&nbsp; AQI Sekarang:
        <b style="color:{get_aqi_color(h['aqi'])}">{h['aqi']} ({h['status']})</b></div>
        """, unsafe_allow_html=True)

        left, right = st.columns([1.1, 0.9], gap="large")

        with left:
            st.markdown("#####  Konsentrasi Polutan Saat Ini")

            c1, c2, c3, c4 = st.columns(4)
            pollutants = [
                ("SO₂", h["so2"], 80,  "µg/m³", "#FF7043"),
                ("CO",  h["co"],  10,  "mg/m³", "#FFA726"),
                ("PM₂.₅", h["pm25"], 75, "µg/m³", "#AB47BC"),
                ("PM₁₀", h["pm10"], 150, "µg/m³", "#42A5F5"),
            ]
            for col, (label, val, mx, unit, clr) in zip([c1, c2, c3, c4], pollutants):
                with col:
                    st.plotly_chart(
                        donut_chart(label, val, mx, unit, clr),
                        use_container_width=True, config={"displayModeBar": False}
                    )
                    st.markdown(f"<div style='text-align:center;font-size:12px;font-weight:700;color:{clr}'>{label}</div>", unsafe_allow_html=True)

            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown("#####  Tren Polutan 24 Jam Terakhir")

            hourly_df = pd.DataFrame({
                "Jam":    hours,
                "SO₂":   gen_hourly(h["so2"],   0.20),
                "CO":    gen_hourly(h["co"],    0.18),
                "PM₂.₅": gen_hourly(h["pm25"],  0.22),
                "PM₁₀":  gen_hourly(h["pm10"],  0.18),
                "NOx":   gen_hourly(h["so2"]*0.4, 0.20),
            })

            fig_line = go.Figure()
            colors_line = {"SO₂": "#FF7043", "CO": "#FFA726", "PM₂.₅": "#AB47BC", "PM₁₀": "#42A5F5", "NOx": "#26A69A"}
            for col_name, clr in colors_line.items():
                fig_line.add_trace(go.Scatter(
                    x=hourly_df["Jam"], y=hourly_df[col_name],
                    name=col_name, line=dict(color=clr, width=2),
                    mode="lines+markers", marker=dict(size=4),
                ))
            fig_line.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                margin=dict(t=10, b=20, l=10, r=10), height=230,
                legend=dict(orientation="h", yanchor="bottom", y=1, xanchor="right", x=1, font=dict(size=11)),
                xaxis=dict(gridcolor="rgba(0,0,0,0.05)", tickfont=dict(size=10)),
                yaxis=dict(gridcolor="rgba(0,0,0,0.05)", tickfont=dict(size=10)),
                font=dict(family="Poppins"),
            )
            st.plotly_chart(fig_line, use_container_width=True, config={"displayModeBar": False})

            # AQI status bar
            aqi_clr = get_aqi_color(h["aqi"])
            st.markdown(f"""
            <div style="background:{aqi_clr}22; border-left:5px solid {aqi_clr};
                        border-radius:12px; padding:14px 20px; margin-top:8px;">
                <b style="color:{aqi_clr}; font-size:15px;">
                    {'✅ Udara Baik' if h['aqi']<=50 else '⚠️ Perhatian' if h['aqi']<=100 else '🚨 Tidak Sehat — Wajib Masker'}
                </b><br>
                <span style="color:#4B5563; font-size:13px;">
                    AQI {h['aqi']} · Status: <b>{h['status']}</b> ·
                    {'Aman beraktivitas di luar.' if h['aqi']<=50 else 'Batasi aktivitas luar ruang.' if h['aqi']<=100 else 'Gunakan APD. Hindari paparan langsung.'}
                </span>
            </div>
            """, unsafe_allow_html=True)

        with right:
            st.markdown("##### ⚡ Monitoring Daya Sistem")

            battery_pct = 73
            fig_gauge = go.Figure(go.Indicator(
                mode="gauge+number+delta",
                value=battery_pct,
                delta={"reference": 85, "suffix": "%"},
                title={"text": "Kapasitas Baterai", "font": {"size": 14, "family": "Poppins"}},
                number={"suffix": "%", "font": {"size": 36}},
                gauge={
                    "axis":      {"range": [0, 100], "tickwidth": 1},
                    "bar":       {"color": "#14543f"},
                    "steps": [
                        {"range": [0, 30],  "color": "#FFCDD2"},
                        {"range": [30, 60], "color": "#FFF9C4"},
                        {"range": [60, 100],"color": "#C8E6C9"},
                    ],
                    "threshold": {"line": {"color": "#F44336", "width": 3}, "value": 25},
                },
            ))
            fig_gauge.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                margin=dict(t=40, b=10, l=20, r=20), height=220,
                font=dict(family="Poppins"),
            )
            st.plotly_chart(fig_gauge, use_container_width=True, config={"displayModeBar": False})

            # Power stored day chart
            st.markdown("##### ☀️ Energi Tersimpan Siang Hari (Minggu Ini)")
            fig_bar = go.Figure(go.Bar(
                x=days, y=day_stored,
                marker=dict(
                    color=day_stored,
                    colorscale=[[0, "#FFF176"], [0.5, "#AED581"], [1, "#14543f"]],
                    showscale=False,
                ),
                text=[f"{v}%" for v in day_stored],
                textposition="outside",
                textfont=dict(size=11),
            ))
            fig_bar.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                margin=dict(t=20, b=20, l=10, r=10), height=200,
                yaxis=dict(range=[0, 110], gridcolor="rgba(0,0,0,0.05)", ticksuffix="%", tickfont=dict(size=10)),
                xaxis=dict(tickfont=dict(size=10)),
                font=dict(family="Poppins"),
            )
            st.plotly_chart(fig_bar, use_container_width=True, config={"displayModeBar": False})

            # Overnight consumption
            st.markdown("##### 🌙 Pengurangan Daya Semalaman (Wh)")
            fig_night = go.Figure(go.Bar(
                x=days, y=night_consumption,
                marker_color="#7986CB",
                text=night_consumption,
                textposition="outside",
                textfont=dict(size=11),
            ))
            fig_night.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                margin=dict(t=20, b=20, l=10, r=10), height=180,
                yaxis=dict(gridcolor="rgba(0,0,0,0.05)", ticksuffix=" Wh", tickfont=dict(size=10)),
                xaxis=dict(tickfont=dict(size=10)),
                font=dict(family="Poppins"),
            )
            st.plotly_chart(fig_night, use_container_width=True, config={"displayModeBar": False})

            st.markdown(f"""
            <div class="power-card">
                <div class="power-title">⚡ Total Konsumsi Semalam</div>
                <div class="power-value">21 <span style="font-size:18px;color:#9CA3AF">Wh</span></div>
                <div class="power-sub">Rata-rata pemakaian malam hari 7 hari terakhir</div>
            </div>
            """, unsafe_allow_html=True)

    # --- Beranda Utama ---
    else:
        header_col1, header_col2, header_col3 = st.columns([5, 1.2, 1.2])

        with header_col1:
            st.markdown("""
            <div class="big-title">MONITORING UDARA</div>
            <div class="sub-title">PT MoraZee Industrial Indonesia (MII)</div>
            <div class="description">
                Pantau kualitas udara secara real-time di seluruh area industri
                untuk lingkungan kerja yang lebih sehat dan aman.
            </div>
            """, unsafe_allow_html=True)

        with header_col2:
            st.markdown(f"""
            <div class="info-bar">
                🌤️<br><b>26°C</b><br><span style="font-size:12px">Berawan</span>
            </div>
            """, unsafe_allow_html=True)

        with header_col3:
            st.markdown(f"""
            <div class="info-bar">
                📅<br><b>{datetime.now().strftime('%d %b %Y')}</b><br>
                <span style="font-size:12px">{datetime.now().strftime('%H:%M')} WIB</span>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # Top metrics
        m1, m2, m3, m4 = st.columns(4)
        avg_aqi = int(np.mean([h["aqi"] for h in halte_data]))
        active_count = sum(st.session_state.halte_active.values())

        with m1:
            st.markdown(f"""
            <div class="card">
                <div class="metric-title"> Rata-rata AQI</div>
                <div class="metric-value" style="color:{get_aqi_color(avg_aqi)}">{avg_aqi}</div>
                <div class="metric-status">{'🟡 Sedang' if avg_aqi>50 else '🟢 Baik'}</div>
            </div>""", unsafe_allow_html=True)

        with m2:
            st.markdown(f"""
            <div class="card">
                <div class="metric-title"> Shelter Aktif</div>
                <div class="metric-value">{active_count}</div>
                <div class="metric-status">🟢 dari 8 halte</div>
            </div>""", unsafe_allow_html=True)

        with m3:
            st.markdown("""
            <div class="card">
                <div class="metric-title"> Status Energi</div>
                <div class="metric-value">92%</div>
                <div class="metric-status">🔋 Rata-rata baterai</div>
            </div>""", unsafe_allow_html=True)

        with m4:
            st.markdown(f"""
            <div class="card">
                <div class="metric-title"> Update Terakhir</div>
                <div class="metric-value">{datetime.now().strftime('%H:%M')}</div>
                <div class="metric-status">🟢 Online</div>
            </div>""", unsafe_allow_html=True)

        # Halte cards — 4 kolom, 2 baris (8 halte)
        st.markdown('<div class="section-title">🏭 MONITORING HALTE — Klik untuk detail</div>', unsafe_allow_html=True)

        for i in range(0, 8, 4):
            cols = st.columns(4, gap="small")
            for j, col in enumerate(cols):
                idx = i + j
                if idx < len(halte_data):
                    h = halte_data[idx]
                    clr = get_aqi_color(h["aqi"])
                    with col:
                        st.markdown(f"""
                        <div class="halte-card" style="border-left-color:{clr}">
                            <div class="halte-title">🏢 {h['name']}</div>
                            <div class="halte-loc">📍 {h['loc']}</div>
                            <div class="aqi-number" style="color:{clr}">{h['aqi']}</div>
                            <div class="halte-status" style="color:{clr}">{h['status']}</div>
                        </div>
                        """, unsafe_allow_html=True)
                        if st.button(f"Detail →", key=f"btn_{idx}", use_container_width=True):
                            st.session_state.selected_halte = idx
                            st.rerun()

        # AQI Legend
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("""
        <div style="background:white; border-radius:16px; padding:18px 24px;
                    box-shadow:0 4px 10px rgba(0,0,0,0.06);">
            <b style="font-size:14px; color:#374151;">📊 Skala AQI (Air Quality Index / ISPU)</b><br><br>
            <span style="display:flex; gap:20px; flex-wrap:wrap; font-size:13px;">
                <span>🟢 <b>0–50</b> — Baik</span>
                <span>🟡 <b>51–100</b> — Sedang</span>
                <span>🟠 <b>101–150</b> — Tidak Sehat (Sensitif)</span>
                <span>🔴 <b>151–200</b> — Tidak Sehat</span>
                <span>🟣 <b>200+</b> — Sangat Tidak Sehat</span>
            </span>
        </div>
        """, unsafe_allow_html=True)

# =========================================================
# PAGE: LAPORAN
# =========================================================

elif selected == "Laporan":

    st.markdown('<div class="page-title"> Laporan Kualitas Udara</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Analisis mingguan seluruh area industri IMIP</div>', unsafe_allow_html=True)

    # Line Chart — Weekly pollutant trend
    st.markdown("####  Tren Polutan Mingguan (7 Hari Terakhir)")
    fig_weekly = go.Figure()
    pollutant_colors = {
        "SO₂ (µg/m³)":   "#FF7043",
        "CO (mg/m³)":    "#FFA726",
        "PM₂.₅ (µg/m³)":"#AB47BC",
        "PM₁₀ (µg/m³)": "#42A5F5",
        "NOx (µg/m³)":  "#26A69A",
    }
    for col_name, clr in pollutant_colors.items():
        fig_weekly.add_trace(go.Scatter(
            x=weekly_data["Hari"], y=weekly_data[col_name],
            name=col_name, line=dict(color=clr, width=2.5),
            mode="lines+markers+text",
            marker=dict(size=7, symbol="circle"),
        ))
    fig_weekly.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=20, b=20, l=20, r=20), height=320,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        xaxis=dict(gridcolor="rgba(0,0,0,0.05)"),
        yaxis=dict(gridcolor="rgba(0,0,0,0.06)", title="Konsentrasi"),
        hovermode="x unified",
        font=dict(family="Poppins"),
    )
    st.plotly_chart(fig_weekly, use_container_width=True, config={"displayModeBar": False})

    st.markdown("<br>", unsafe_allow_html=True)

    pie_col, bar_col = st.columns([1, 1.2], gap="large")

    with pie_col:
        st.markdown("####  Distribusi Polutan Dominan (Minggu Ini)")

        so2_total  = int(weekly_data["SO₂ (µg/m³)"].mean())
        co_total   = int(weekly_data["CO (mg/m³)"].mean() * 10)
        pm25_total = int(weekly_data["PM₂.₅ (µg/m³)"].mean())
        pm10_total = int(weekly_data["PM₁₀ (µg/m³)"].mean())
        nox_total  = int(weekly_data["NOx (µg/m³)"].mean())

        fig_pie = go.Figure(go.Pie(
            labels=["SO₂", "CO×10", "PM₂.₅", "PM₁₀", "NOx"],
            values=[so2_total, co_total, pm25_total, pm10_total, nox_total],
            hole=0.45,
            marker=dict(colors=["#FF7043","#FFA726","#AB47BC","#42A5F5","#26A69A"]),
            textinfo="label+percent",
            textfont_size=13,
        ))
        fig_pie.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            margin=dict(t=10, b=10, l=10, r=10), height=300,
            legend=dict(orientation="h", yanchor="bottom", y=-0.2),
            font=dict(family="Poppins"),
        )
        st.plotly_chart(fig_pie, use_container_width=True, config={"displayModeBar": False})

        st.markdown("""
        <div style="background:#FFF3E0; border-radius:12px; padding:12px 16px; font-size:13px; color:#E65100;">
            ⚠️ <b>SO₂ dan PM₁₀</b> mendominasi polutan selama 7 hari terakhir,
            terutama di area furnace dan smelter.
        </div>
        """, unsafe_allow_html=True)

    with bar_col:
        st.markdown("####  Tegangan Tersimpan & Konsumsi Malam (Wh)")

        fig_power = go.Figure()
        fig_power.add_trace(go.Bar(
            name="Tersimpan Siang",
            x=days, y=day_stored,
            marker_color="#4CAF50", opacity=0.85,
            text=[f"{v}%" for v in day_stored], textposition="outside",
        ))
        fig_power.add_trace(go.Bar(
            name="Konsumsi Malam",
            x=days, y=night_consumption,
            marker_color="#7986CB", opacity=0.85,
            text=night_consumption, textposition="outside",
        ))
        fig_power.update_layout(
            barmode="group",
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(t=20, b=20, l=10, r=10), height=300,
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            xaxis=dict(gridcolor="rgba(0,0,0,0.04)"),
            yaxis=dict(gridcolor="rgba(0,0,0,0.06)", title="Energi (Wh / %)"),
            font=dict(family="Poppins"),
        )
        st.plotly_chart(fig_power, use_container_width=True, config={"displayModeBar": False})

        st.markdown("""
        <div style="background:#E8F5E9; border-radius:12px; padding:12px 16px; font-size:13px; color:#2E7D32;">
            ✅ Panel surya berhasil menyimpan rata-rata <b>85% kapasitas</b> per hari.
            Konsumsi malam rata-rata <b>20 Wh</b> per unit.
        </div>
        """, unsafe_allow_html=True)

# =========================================================
# PAGE: PETA HALTE
# =========================================================

elif selected == "Peta Halte":

    st.markdown('<div class="page-title"> Peta Lokasi Halte</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Distribusi halte BREATHE di kawasan PT MII MoraZee</div>', unsafe_allow_html=True)

    img = Image.open("PetaIndustri.png")

    map_col, legend_col = st.columns([2.5, 1], gap="large")

    with map_col:
        # st.markdown("""
        # <div style="background:white; border-radius:20px; padding:16px;
        #             box-shadow:0 6px 20px rgba(0,0,0,0.1); text-align:center;">
        #     <p style="color:#9CA3AF; font-size:13px; margin-bottom:10px;">
        #         📌 Unggah gambar peta kawasan di sini melalui kode (ganti placeholder).
        #         Gunakan <code>st.image("peta_imip.png")</code>
        #     </p>
        # </div>
        # """, unsafe_allow_html=True)

        # ── Placeholder peta interaktif (ganti dengan st.image setelah upload) ──
       # st.image("peta_imip.png", use_container_width=True, caption="Kawasan PT IMIP")

        fig_map = go.Figure()

        # Tambahkan gambar sebagai background
        fig_map.add_layout_image(
            dict(
                source=img,
                x=0,
                y=100,
                sizex=100,
                sizey=100,
                xref="x",
                yref="y",
                sizing="stretch",
                opacity=1,
                layer="below"
            )
        )

        # Hilangkan axis
        fig_map.update_xaxes(
            visible=False,
            range=[0, 100]
        )

        fig_map.update_yaxes(
            visible=False,
            range=[0, 100],
            scaleanchor="x"
        )

        # Layout
        fig_map.update_layout(
            width=1000,
            height=600,
            margin=dict(l=0, r=0, t=0, b=0),
            dragmode="pan",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )

        # Tampilkan
        st.plotly_chart(
            fig_map,
            use_container_width=True,
            config={
                "scrollZoom": True,
                "displayModeBar": True
            }
        )

    with legend_col:
        st.markdown("####  Daftar Halte")
        for h in halte_data:
            clr = get_aqi_color(h["aqi"])
            st.markdown(f"""
            <div style="background:white; border-radius:14px; padding:14px 16px;
                        margin-bottom:10px; box-shadow:0 3px 8px rgba(0,0,0,0.06);
                        border-left:4px solid {clr};">
                <b style="font-size:14px; color:#1F2937;">{h['name']}</b><br>
                <span style="font-size:11px; color:#9CA3AF;">{h['loc']}</span><br>
                <span style="font-size:13px; color:{clr}; font-weight:700;">AQI {h['aqi']}</span>
                <span style="font-size:12px; color:{clr}; margin-left:6px;">{h['status']}</span>
            </div>
            """, unsafe_allow_html=True)

# =========================================================
# PAGE: PENGATURAN
# =========================================================

elif selected == "Pengaturan":

    st.markdown('<div class="page-title">⚙️ Pengaturan Sistem</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Kelola konfigurasi sistem BREATHE secara terpusat</div>', unsafe_allow_html=True)

    col_a, col_b = st.columns(2, gap="large")

    with col_a:
        st.markdown("####  Kontrol Sistem Utama")

        with st.container():
            st.markdown("""<div class="setting-card">
                <div class="setting-title">🟢 Sistem Keseluruhan</div>
                <div class="setting-sub">Aktifkan atau nonaktifkan semua unit halte sekaligus</div>
            </div>""", unsafe_allow_html=True)
            st.session_state.system_active = st.toggle(
                "Aktifkan Sistem", value=st.session_state.system_active, key="sys_toggle")

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("####  Mode Kipas Filter")

        fan_mode = st.radio(
            "Pilih mode operasi kipas:",
            ["Otomatis", "Manual — Menyala", "Manual — Mati"],
            index=0 if st.session_state.fan_mode == "Otomatis" else
                  1 if st.session_state.fan_mode == "Manual — Menyala" else 2,
            horizontal=True,
        )
        st.session_state.fan_mode = fan_mode
        st.markdown(f"""
        <div style="background:#E8F5E9; border-radius:12px; padding:12px 16px; font-size:13px; color:#2E7D32; margin-top:8px;">
            {' Kipas menyesuaikan kecepatan berdasarkan AQI secara otomatis.' if fan_mode=='Otomatis'
             else ' Kipas dinyalakan secara manual pada kecepatan penuh.' if 'Menyala' in fan_mode
             else ' Kipas dimatikan secara manual.'}
        </div>
        """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("####  Interval Pengiriman Data (Menit)")
        interval = st.slider("", min_value=1, max_value=30, value=5, key="interval_slider")
        st.markdown(f"Data dikirim setiap **{interval} menit** ke dashboard.")

    with col_b:
        st.markdown("####  Kontrol Transmisi Data per Halte")

        for halte_name in st.session_state.halte_active:
            idx = int(halte_name.split(" ")[1]) - 1
            h = halte_data[idx]
            clr = get_aqi_color(h["aqi"])
            c1, c2 = st.columns([3, 1])
            with c1:
                st.markdown(f"""
                <div style="background:white; border-radius:12px; padding:12px 16px;
                            margin-bottom:4px; border-left:3px solid {clr};">
                    <b style="font-size:13px;">{halte_name}</b>
                    <span style="font-size:11px; color:#9CA3AF; margin-left:8px;">{h['loc']}</span>
                </div>
                """, unsafe_allow_html=True)
            with c2:
                is_on = st.toggle(
                    "", value=st.session_state.halte_active[halte_name],
                    key=f"toggle_{halte_name}"
                )
                st.session_state.halte_active[halte_name] = is_on

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("💾 Simpan Pengaturan"):
        st.success("✅ Pengaturan berhasil disimpan!")

# =========================================================
# PAGE: ADMIN
# =========================================================

elif selected == "Admin":

    st.markdown('<div class="page-title">👤 Profil Administrator</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-sub">Informasi akun dan akses sistem BREATHE</div>', unsafe_allow_html=True)

    _, center_col, _ = st.columns([1, 2, 1])

    with center_col:
        st.markdown("""
        <div class="admin-card">
            <div class="admin-avatar">👤</div>
            <div class="admin-name">BREATHE ZEE</div>
            <div class="admin-role">Environmental Health & Safety Officer</div>
            <div class="admin-badge">Super Admin</div>
            <hr style="margin:20px 0; border-color:#f0f0f0">
            <div style="text-align:left; font-size:13px; color:#6B7280; line-height:2;">
                📧 &nbsp; breathe.zee@mii.co.id<br>
                📱 &nbsp; +62 852-xxxx-xxxx<br>
                🏢 &nbsp; PT MoraZee Industrial Indonesia<br>
                📍 &nbsp; Sulawesi Tengah<br>
                🗓️ &nbsp; Bergabung: Mei 2026
            </div>
            <hr style="margin:20px 0; border-color:#f0f0f0">
            <div style="display:flex; justify-content:space-around; text-align:center;">
                <div>
                    <div style="font-size:22px; font-weight:800; color:#14543f">8</div>
                    <div style="font-size:11px; color:#9CA3AF">Halte Dikelola</div>
                </div>
                <div>
                    <div style="font-size:22px; font-weight:800; color:#14543f">24/7</div>
                    <div style="font-size:11px; color:#9CA3AF">Monitoring</div>
                </div>
                <div>
                    <div style="font-size:22px; font-weight:800; color:#14543f">v2.0</div>
                    <div style="font-size:11px; color:#9CA3AF">Versi Sistem</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

# =========================================================
# FOOTER
# =========================================================

st.markdown("""
<br><hr style="border:none; border-top:1px solid rgba(0,0,0,0.08); margin:10px 0">
<div style="text-align:center; color:#9CA3AF; font-size:12px; padding-bottom:10px;">
     BREATHE Dashboard v2.0 &nbsp;·&nbsp; Smart Air Quality Monitoring System
    &nbsp;·&nbsp; PT MoraZee Industrial Indonesia (MII)<br>
    © 2026 All rights reserved. Developed by BREATHE ZEE Team.
</div>
""", unsafe_allow_html=True)
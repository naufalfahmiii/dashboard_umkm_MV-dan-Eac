"""Dashboard dinamis Ensemble Clustering UMKM Jawa Timur: Majority Voting vs EAC dengan composite ranking (mean rank).
Data diunggah lalu seluruh skenario pengujian proposal dijalankan langsung.
Jalankan dengan:  streamlit run app.py"""
import streamlit as st

import tema
from utils import sidebar_status

st.set_page_config(page_title="Ensemble Clustering UMKM Jatim · MV vs EAC", page_icon=":material/hub:", layout="wide")
tema.terapkan()
st.logo(tema.jalur_static("logo_gabungan.png"), size="large")
with st.sidebar:
    tema.merek()

halaman = [
    st.Page("halaman/1_beranda.py", title="Beranda", icon=":material/home:", default=True),
    st.Page("halaman/2_data.py", url_path="data", title="Unggah & Jalankan", icon=":material/upload_file:"),
    st.Page("halaman/3_skenario1.py", url_path="skenario-1", title="Skenario 1 · Skala Data", icon=":material/tune:"),
    st.Page("halaman/4_konsensus.py", url_path="skenario-2-3", title="Skenario 2–3 · MV dan EAC", icon=":material/hub:"),
    st.Page("halaman/5_perbandingan.py", url_path="skenario-4", title="Skenario 4 · Composite Ranking", icon=":material/leaderboard:"),
    st.Page("halaman/6_profil.py", url_path="profil", title="Profil Klaster", icon=":material/groups:"),
    st.Page("halaman/7_cek.py", url_path="cek", title="Cek UMKM Baru", icon=":material/person_search:"),
]
pg = st.navigation(halaman)
sidebar_status()
pg.run()

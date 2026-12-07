from utils import chips_status
import streamlit as st

from tema import kepala, WARNA_METODE
from utils import wajib_tahap1, tampil_peringkat_k, kurva_indeks, grafik_mean_rank_k

kepala("Skenario 2–3 · Konsensus MV dan EAC", "Base partitions dari versi data terpilih digabungkan dengan dua fungsi konsensus "
       "pada setiap K = 2–10. K optimal tiap metode ditentukan dengan composite ranking: peringkat SC, DBI, dan CHI dirata-rata "
       "menjadi mean rank.", chips=chips_status())
h = wajib_tahap1()

c = st.columns(2)
c[0].metric("K optimal Majority Voting", h["K_MV"], f"mean rank {h['rank_mv'].iloc[0].Mean_Rank:.2f}", delta_color="orange",
            delta_arrow="off", delta_description="terkecil dari K = 2–10", chart_data=h["eval_mv"].sort_values("K").SC.tolist(),
            chart_type="area", icon=":material/how_to_vote:", help="Grafik: SC per K.")
c[1].metric("K optimal EAC", h["K_EAC"], f"mean rank {h['rank_eac'].iloc[0].Mean_Rank:.2f}", delta_color="blue",
            delta_arrow="off", delta_description="terkecil dari K = 2–10", chart_data=h["eval_eac"].sort_values("K").SC.tolist(),
            chart_type="area", icon=":material/hub:", help="Grafik: SC per K.")

st.plotly_chart(kurva_indeks({"Majority Voting": h["eval_mv"], "EAC": h["eval_eac"]},
                             {"Majority Voting": h["K_MV"], "EAC": h["K_EAC"]},
                             "SC, DBI, dan CHI per K · garis titik-titik = K optimal"), width="stretch", theme=None)

tmv, teac = st.tabs(["Skenario 2 · Majority Voting", "Skenario 3 · EAC"])
with tmv:
    st.markdown("Label ketiga base partition diselaraskan ke partisi acuan dengan **Hungarian Algorithm**, lalu label akhir "
                "ditentukan dengan **suara terbanyak** (bila ketiga suara berbeda, dipakai label partisi acuan).")
    c = st.columns([3, 2])
    with c[0]:
        tampil_peringkat_k(h["rank_mv"], h["K_MV"], "Peringkat K = 2–10 · Majority Voting")
    with c[1]:
        st.plotly_chart(grafik_mean_rank_k(h["rank_mv"], h["K_MV"], WARNA_METODE["Majority Voting"], "MV"), width="stretch", theme=None)
    with st.expander("Evaluasi per K dan partisi acuan"):
        st.dataframe(h["eval_mv"].round(4), width="stretch", hide_index=True)
        st.dataframe(h["acuan_mv"].round(4), width="stretch", hide_index=True)
        st.caption("Partisi acuan = base partition dengan ARI rata-rata tertinggi terhadap dua partisi lainnya.")
with teac:
    st.markdown("Ketiga base partition diringkas menjadi **matriks co-association** (proporsi partisi yang menempatkan dua UMKM "
                "dalam klaster yang sama), diubah menjadi jarak 1 − C, lalu dipotong menjadi K klaster dengan **AHC average linkage**.")
    c = st.columns([3, 2])
    with c[0]:
        tampil_peringkat_k(h["rank_eac"], h["K_EAC"], "Peringkat K = 2–10 · EAC")
    with c[1]:
        st.plotly_chart(grafik_mean_rank_k(h["rank_eac"], h["K_EAC"], WARNA_METODE["EAC"], "EAC"), width="stretch", theme=None)
    with st.expander("Evaluasi per K"):
        st.dataframe(h["eval_eac"].round(4), width="stretch", hide_index=True)
st.caption("SC dihitung langsung pada jarak Gower; DBI dan CHI dihitung pada proyeksi MDS 10 dimensi dari jarak Gower.")

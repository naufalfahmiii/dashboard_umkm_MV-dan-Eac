from utils import chips_status
import plotly.graph_objects as go
import streamlit as st

import pipeline as P
from tema import kepala
from utils import wajib_tahap1

kepala("Skenario 1 · Perlakuan Skala Data", "Base clustering K-Means, K-Prototypes, dan K-Medoids (Gower) dijalankan pada data "
       "dengan dan tanpa normalisasi untuk K = 2–10 (54 partisi). Versi dengan SC rata-rata tertinggi menjadi masukan Skenario 2–4.", chips=chips_status())
h = wajib_tahap1()
r = h["s1_ringkas"].set_index("Versi_Data")
WARNA = {"Dengan Normalisasi": "#2563EB", "Tanpa Normalisasi": "#94A3B8"}

c = st.columns(3)
c[0].metric("Versi data terpilih", h["versi_pemenang"])
c[1].metric("SC rata-rata · dengan normalisasi", f"{r.loc['Dengan Normalisasi', 'SC_rata_rata']:.4f}")
c[2].metric("SC rata-rata · tanpa normalisasi", f"{r.loc['Tanpa Normalisasi', 'SC_rata_rata']:.4f}")

c = st.columns(2)
with c[0]:
    t = h["sc_algo"]
    fig = go.Figure([go.Bar(name=v, x=t.Algoritma, y=t[v], marker=dict(color=WARNA[v], cornerradius=4),
                            text=[f"{x:.3f}" for x in t[v]], textposition="outside", cliponaxis=False) for v in P.VERSI])
    fig.update_layout(barmode="group", height=330, title="SC rata-rata per algoritma (K = 2–10)", yaxis_title="SC",
                      legend=dict(orientation="h", y=-0.2))
    st.plotly_chart(fig, width="stretch", theme=None)
with c[1]:
    t = h["sc_k"]
    fig = go.Figure([go.Scatter(name=v, x=t.K, y=t[v], mode="lines+markers", line=dict(color=WARNA[v], width=2),
                                marker=dict(size=8, line=dict(width=2, color="#fff"))) for v in P.VERSI])
    fig.update_layout(height=330, title="SC rata-rata per K (3 algoritma)", xaxis=dict(dtick=1, title="K"), yaxis_title="SC",
                      legend=dict(orientation="h", y=-0.2))
    st.plotly_chart(fig, width="stretch", theme=None)

st.caption("K-Medoids memakai matriks jarak Gower yang menormalisasi rentang secara internal, sehingga nilainya sama pada kedua versi. "
           "SC seluruh partisi dihitung pada jarak Gower yang sama agar sebanding.")
with st.expander("Ringkasan dan SC seluruh partisi dasar"):
    st.dataframe(h["s1_ringkas"].rename(columns={"Versi_Data": "Versi data", "SC_rata_rata": "SC rata-rata",
                                                 "SC_maksimum": "SC maksimum", "Jumlah_partisi": "Jumlah partisi"}).round(4),
                 width="stretch", hide_index=True)
    pv = h["base_sc"].pivot_table(index=["Algoritma", "K"], columns="Versi_Data", values="SC")[P.VERSI].reset_index()
    st.dataframe(pv.round(4), width="stretch", hide_index=True, height=320)

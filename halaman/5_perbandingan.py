from utils import chips_status
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import pipeline as P
from tema import kepala, kartu_pemenang, WARNA_METODE
from utils import wajib_tahap1, stabilitas, tampil_peringkat_k, jalankan_tahap2_ui

kepala("Skenario 4 · Composite Ranking MV vs EAC", "Metode konsensus terpilih ditentukan dari mean rank SC, DBI, dan CHI pada "
       "K optimal masing-masing metode (perbandingan performa puncak). Peringkat gabungan 18 hasil MV dan EAC pada K = 2–10 "
       "disajikan sebagai analisis sensitivitas, lalu stabilitas K optimal diuji dengan ARI.", chips=chips_status())
h = wajib_tahap1()
s = stabilitas()
MV, EAC = "Majority Voting", "EAC"

t_opt, t_all, t_sens, t_ari = st.tabs(["Peringkat pada K optimal", "Peringkat K = 2–10", "Analisis sensitivitas",
                                       "Uji stabilitas ARI"])

# ================================================================ K optimal masing-masing
with t_opt:
    kartu_pemenang(h["komposit"], h["pemenang"])
    k = h["komposit"].rename(columns={"K optimal": "K optimal", "R_SC": "Peringkat SC", "R_DBI": "Peringkat DBI",
                                      "R_CHI": "Peringkat CHI", "Jumlah_Peringkat": "Jumlah peringkat", "Mean_Rank": "Mean rank"})
    for c in ["Peringkat SC", "Peringkat DBI", "Peringkat CHI", "Jumlah peringkat"]:
        k[c] = k[c].astype(int)
    st.dataframe(k.style.format({"SC": "{:.4f}", "DBI": "{:.4f}", "CHI": "{:.2f}", "Mean rank": "{:.2f}"})
                 .apply(lambda r: ["background-color:#EEF2FF;font-weight:700" if r["Metode"] == h["pemenang"] else "" for _ in r], axis=1),
                 width="stretch", hide_index=True)
    if h["seri"]:
        st.info(f"Mean rank seri, sehingga dipakai prioritas SC → **{h['pemenang']}** (SC lebih tinggi).", icon=":material/balance:")
    else:
        st.success(f"**{h['pemenang']}** memiliki mean rank lebih kecil, sehingga ditetapkan sebagai metode konsensus terpilih "
                   f"dengan K = {h['K_FINAL']}.", icon=":material/emoji_events:")
    st.caption("Mean rank = (peringkat SC + peringkat DBI + peringkat CHI) / 3. Pada perbandingan dua metode, metode dengan nilai "
               "lebih baik pada satu indeks mendapat peringkat 1 dan lainnya peringkat 2; nilai sama persis mendapat peringkat sama. "
               "Bila mean rank seri, metode dengan SC lebih tinggi dipilih.")

# ================================================================ peringkat seluruh K tiap metode
with t_all:
    st.markdown("Peringkat seluruh K = 2–10 pada masing-masing metode, yang menjadi dasar penentuan K optimal.")
    c = st.columns(2)
    with c[0]:
        tampil_peringkat_k(h["rank_mv"], h["K_MV"], "Majority Voting")
    with c[1]:
        tampil_peringkat_k(h["rank_eac"], h["K_EAC"], "EAC")
    rm, re_ = h["rank_mv"].sort_values("K"), h["rank_eac"].sort_values("K")
    fig = go.Figure([go.Scatter(x=rm.K, y=rm.Mean_Rank, name=MV, mode="lines+markers", line=dict(color=WARNA_METODE[MV], width=2),
                                marker=dict(size=9, line=dict(width=2, color="#fff"))),
                     go.Scatter(x=re_.K, y=re_.Mean_Rank, name=EAC, mode="lines+markers", line=dict(color=WARNA_METODE[EAC], width=2),
                                marker=dict(size=9, line=dict(width=2, color="#fff")))])
    fig.update_layout(height=320, title="Mean rank per K dalam masing-masing metode (lebih kecil lebih baik)",
                      xaxis=dict(dtick=1, title="K"), yaxis=dict(title="Mean rank", autorange="reversed"),
                      legend=dict(orientation="h", y=-0.25))
    st.plotly_chart(fig, width="stretch", theme=None)
    st.caption("Sumbu tegak dibalik agar titik yang lebih tinggi berarti lebih baik. Mean rank di sini membandingkan K dalam satu "
               "metode, sehingga tidak dapat dibandingkan langsung antara MV dan EAC.")

# ================================================================ analisis sensitivitas
with t_sens:
    st.markdown("Seluruh **18 hasil konsensus** (MV dan EAC pada K = 2–10) diperingkat **bersama** pada SC, DBI, dan CHI, lalu "
                "jumlah peringkatnya (skor) dirata-rata menjadi **rerata peringkat**. Analisis ini menguji konsistensi keunggulan "
                "metode di berbagai tingkat resolusi klaster dan **tidak mengubah** keputusan metode terpilih.")
    gab, sens = h["gabungan"], h["sensitivitas"]
    pilih = st.multiselect("Pilih K yang ditampilkan", P.KS, default=P.KS, format_func=lambda k: f"K = {k}")
    if not pilih:
        st.info("Pilih minimal satu nilai K.", icon=":material/info:")
    else:
        t = sens[sens.K.isin(pilih)].sort_values("K")
        g = gab[gab.K.isin(pilih)]
        hit = t["Lebih baik"].value_counts()
        atas = g.iloc[0]
        c = st.columns(4)
        c[0].metric("Urutan teratas", f"{atas.Skema} · K = {int(atas.K)}", f"rerata {atas.Rerata:.2f}", delta_color="blue"
                    if atas.Skema == "EAC" else "orange", delta_arrow="off", delta_description=f"urutan {int(atas.Urutan)} dari 18")
        c[1].metric("EAC lebih baik", f"{hit.get(EAC, 0)} K")
        c[2].metric("MV lebih baik", f"{hit.get(MV, 0)} K")
        c[3].metric("Identik / seri", f"{hit.get('identik', 0) + hit.get('seri', 0)} K")
        xs = [f"K = {k}" for k in t.K]
        fig = go.Figure([go.Bar(name=MV, x=xs, y=t["Rerata MV"], marker=dict(color=WARNA_METODE[MV], cornerradius=4),
                                text=[f"{v:.2f} · #{u}" for v, u in zip(t["Rerata MV"], t["Urutan MV"])], textposition="outside",
                                textfont=dict(size=12), cliponaxis=False),
                         go.Bar(name=EAC, x=xs, y=t["Rerata EAC"], marker=dict(color=WARNA_METODE[EAC], cornerradius=4),
                                text=[f"{v:.2f} · #{u}" for v, u in zip(t["Rerata EAC"], t["Urutan EAC"])], textposition="outside",
                                textfont=dict(size=12), cliponaxis=False)])
        ymax = float(max(t["Rerata MV"].max(), t["Rerata EAC"].max())) * 1.22 + 0.5
        for k in {h["K_MV"], h["K_EAC"]} & set(pilih):
            fig.add_annotation(x=f"K = {k}", y=ymax * 0.97, text="◆ K optimal", showarrow=False, font=dict(size=11, color="#475569"))
        fig.update_layout(barmode="group", height=380, title="Rerata peringkat gabungan MV vs EAC pada setiap K (lebih kecil lebih baik; #n = urutan dari 18)",
                          yaxis=dict(title="Rerata peringkat", range=[0, ymax]), legend=dict(orientation="h", y=-0.2),
                          bargap=0.22, bargroupgap=0.06)
        st.plotly_chart(fig, width="stretch", theme=None)
        st.markdown("**Peringkat gabungan 18 hasil MV dan EAC**" + ("" if len(pilih) == len(P.KS) else " (K terpilih)"))
        tab = g.rename(columns={"Urutan": "No.", "R_SC": "Pkt. SC", "R_DBI": "Pkt. DBI", "R_CHI": "Pkt. CHI"})
        st.dataframe(tab.style.format({"SC": "{:.4f}", "DBI": "{:.4f}", "CHI": "{:.2f}", "Rerata": "{:.2f}"})
                     .apply(lambda r: ["background-color:#FFF2CC;font-weight:700" if r["No."] <= 2 else "" for _ in r], axis=1),
                     width="stretch", hide_index=True, height=min(38 * (len(tab) + 1) + 4, 720))
        with st.expander("Ringkasan per K (MV vs EAC pada K yang sama)"):
            r = t[["K", "Rerata MV", "Urutan MV", "Rerata EAC", "Urutan EAC", "ARI MV vs EAC", "Lebih baik"]]
            st.dataframe(r.style.format({"Rerata MV": "{:.2f}", "Rerata EAC": "{:.2f}", "ARI MV vs EAC": "{:.4f}"}),
                         width="stretch", hide_index=True)
        st.caption("Pkt. = peringkat di antara 18 hasil (SC dan CHI tertinggi = 1, DBI terendah = 1; nilai sama persis mendapat "
                   "peringkat sama). Skor = Pkt. SC + Pkt. DBI + Pkt. CHI; Rerata = Skor / 3; seri diurutkan dengan SC tertinggi. "
                   "No. tetap menunjukkan urutan dari 18 walaupun hanya sebagian K ditampilkan. Baris kuning = dua urutan teratas. "
                   "'identik' = partisi MV dan EAC sama persis (ARI = 1).")

# ================================================================ uji stabilitas ARI
with t_ari:
    st.markdown(f"Keseluruhan tahap base clustering hingga konsensus diulang **N = {P.N_RUN}** kali dengan seed berbeda pada K optimal "
                f"MV dan K optimal EAC. Skor stabilitas = rata-rata ARI dari **P = {P.N_RUN * (P.N_RUN - 1) // 2}** pasangan run. "
                "Uji ini bersifat konfirmatif dan tidak mengubah keputusan composite ranking.")
    if s is None:
        st.info("Tahap 2 belum dijalankan (±1,5 menit untuk 2.000 baris).", icon=":material/hourglass_empty:")
        jalankan_tahap2_ui("tahap2_s4")
    else:
        tb = s["tabel"]
        c = st.columns(2)
        for i, (_, r) in enumerate(tb.iterrows()):
            c[i].metric(f"Stabilitas {r['Metode']} (K = {int(r['K'])})", f"{r['ARI rata-rata (skor stabilitas)']:.4f}",
                        f"ARI terkecil {r['ARI terkecil']:.4f}", delta_color="orange" if r["Metode"] == MV else "blue",
                        delta_arrow="off", delta_description=f"rata-rata {int(r['Jumlah pasangan (P)'])} pasangan",
                        chart_data=s["per_seed"][f"ARI vs hasil utama · {r['Metode']}"].tolist(), chart_type="bar",
                        help="Grafik: ARI tiap run terhadap hasil utama.")
        st.dataframe(tb.round(4), width="stretch", hide_index=True)
        c = st.columns([3, 2])
        with c[0]:
            ps = s["per_seed"]
            fig = go.Figure()
            for m, geser in ((MV, -0.15), (EAC, 0.15)):
                y = ps[f"ARI vs hasil utama · {m}"]
                fig.add_trace(go.Scatter(x=ps["Run (seed)"] + geser, y=y, mode="markers", name=m,
                                         marker=dict(size=9, color=WARNA_METODE[m], line=dict(width=1.5, color="#fff")),
                                         hovertemplate=f"{m}<br>seed %{{x:.0f}}<br>ARI = %{{y:.4f}}<extra></extra>"))
                fig.add_hline(y=float(np.mean(y)), line=dict(color=WARNA_METODE[m], dash="dash", width=1.2))
            fig.update_layout(height=340, title="ARI tiap run terhadap hasil utama (seed 42)", xaxis=dict(title="Run (seed)", dtick=2),
                              yaxis=dict(title="ARI"), legend=dict(orientation="h", y=-0.25))
            st.plotly_chart(fig, width="stretch", theme=None)
        with c[1]:
            fig = go.Figure([go.Box(y=s["pasangan"][m], name=m, marker_color=WARNA_METODE[m], boxmean=True) for m in (MV, EAC)])
            fig.update_layout(height=340, title=f"ARI {P.N_RUN * (P.N_RUN - 1) // 2} pasangan run", yaxis_title="ARI", showlegend=False)
            st.plotly_chart(fig, width="stretch", theme=None)
        st.caption("ARI = 1 berarti dua partisi identik. Sumbu ARI tidak dimulai dari 0 agar perbedaan kecil terlihat.")

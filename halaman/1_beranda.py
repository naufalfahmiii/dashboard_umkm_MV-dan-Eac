import plotly.graph_objects as go
import streamlit as st

import pipeline as P
from tema import kepala, kartu_mulai, alur, legenda, feed, WARNA_METODE
from utils import hasil, stabilitas, aktif, angka, chips_status, ringkas_log, nomor, label_final, warna_klaster

h, s = hasil(), stabilitas()
MV, EAC = "Majority Voting", "EAC"

LANGKAH = [("Unggah & praproses", "Duplikat, encoding, imputasi, log1p, Min-Max"),
           ("Skenario 1", "Versi data dengan SC rata-rata tertinggi"),
           ("Skenario 2", "Majority Voting K = 2–10 → K optimal MV"),
           ("Skenario 3", "EAC K = 2–10 → K optimal EAC"),
           ("Skenario 4 · ranking", "Mean rank MV vs EAC pada K optimal"),
           ("Skenario 4 · sensitivitas", "Peringkat gabungan 18 hasil MV & EAC"),
           ("Skenario 4 · stabilitas", f"ARI {P.N_RUN} run pada K optimal"),
           ("Profil & cek UMKM baru", "Interpretasi klaster metode terpilih")]

# ================================================================ belum ada data
if h is None:
    kepala("Beranda", "Dashboard dinamis ensemble clustering UMKM Jawa Timur.", chips=chips_status())
    kartu_mulai("Segmentasi UMKM Jawa Timur dengan <span>Majority Voting</span> dan <span>Evidence Accumulation Clustering</span>",
                "Unggah data UMKM, lalu seluruh skenario pengujian proposal dijalankan langsung: perlakuan skala data, konsensus MV "
                "dan EAC pada K = 2–10, penentuan metode terpilih dengan composite ranking (mean rank SC, DBI, CHI) pada K optimal "
                "masing-masing, analisis sensitivitas, dan uji stabilitas ARI.")
    st.markdown("#### Alur pengujian")
    alur(LANGKAH)
    with st.container(border=True, key="kartu_1_1"):
        st.markdown("**Mulai di sini**")
        st.markdown("1. Buka menu **Unggah & Jalankan**, lalu unggah berkas data awal (Excel/CSV, format sama dengan data 2.000 baris).\n"
                    "2. Klik **Tahap 1** (±1–1,5 menit untuk 2.000 baris): praproses, Skenario 1–3, dan composite ranking Skenario 4.\n"
                    f"3. Klik **Tahap 2** (±1,5–2 menit): uji stabilitas ARI dengan N = {P.N_RUN} run.\n"
                    "4. Lihat hasil di menu Skenario 1–4, Profil Klaster, dan coba menu **Cek UMKM Baru**.")
        st.page_link("halaman/2_data.py", label="Buka menu Unggah & Jalankan", icon=":material/upload_file:")
    st.caption("Data tidak disimpan di server: hasil hanya ada selama aplikasi berjalan dan tidak dapat dilihat pengguna lain "
               "yang tidak mengunggah berkas yang sama.")
    st.stop()

# ================================================================ ringkasan hasil
kepala("Ringkasan Hasil Pengujian", f"{angka(h['info']['n_bersih'])} UMKM unik dari {angka(h['info']['n_awal'])} baris · versi data "
       f"{h['versi_pemenang'].lower()} · K = 2–10.", chips=chips_status())

em, ee = h["eval_mv"].sort_values("K"), h["eval_eac"].sort_values("K")
rm, re_ = h["rank_mv"].set_index("K"), h["rank_eac"].set_index("K")
kom = h["komposit"].set_index("Metode")
c = st.columns(4)
c[0].metric("K optimal MV", h["K_MV"], f"mean rank {rm.loc[h['K_MV'], 'Mean_Rank']:.2f}", delta_color="orange",
            delta_arrow="off", chart_data=em.SC.tolist(), chart_type="area", border=True, icon=":material/how_to_vote:",
            help="Grafik: SC per K (K = 2–10).")
c[1].metric("K optimal EAC", h["K_EAC"], f"mean rank {re_.loc[h['K_EAC'], 'Mean_Rank']:.2f}", delta_color="blue",
            delta_arrow="off", chart_data=ee.SC.tolist(), chart_type="area", border=True, icon=":material/hub:",
            help="Grafik: SC per K (K = 2–10).")
selisih = (h["sensitivitas"]["Rerata MV"] - h["sensitivitas"]["Rerata EAC"]).tolist()
lain = EAC if h["pemenang"] == MV else MV
c[2].metric("Metode terpilih", f"{'MV' if h['pemenang'] == MV else 'EAC'} · K = {h['K_FINAL']}",
            f"{kom.loc[h['pemenang'], 'Mean_Rank']:.2f} vs {kom.loc[lain, 'Mean_Rank']:.2f}", delta_color="green", delta_arrow="off",
            delta_description="mean rank", chart_data=selisih, chart_type="bar", border=True, icon=":material/emoji_events:",
            help="Grafik: selisih rerata peringkat gabungan MV − EAC per K (positif = EAC lebih baik).")
if s is None:
    c[3].metric("Stabilitas ARI", "belum diuji", "jalankan Tahap 2", delta_color="gray", delta_arrow="off", border=True,
                icon=":material/verified:")
else:
    tb = s["tabel"].set_index("Metode")
    c[3].metric(f"Stabilitas ARI · {'MV' if h['pemenang'] == MV else 'EAC'}", f"{tb.loc[h['pemenang'], 'ARI rata-rata (skor stabilitas)']:.4f}",
                f"{'MV' if lain == MV else 'EAC'} {tb.loc[lain, 'ARI rata-rata (skor stabilitas)']:.4f}", delta_color="green",
                delta_arrow="off", delta_description="pembanding",
                chart_data=s["per_seed"][f"ARI vs hasil utama · {h['pemenang']}"].tolist(), chart_type="bar", border=True,
                icon=":material/verified:", help="Grafik: ARI tiap run terhadap hasil utama.")

# ---------------------------------------------------------------- grafik indeks + donut klaster
kiri, kanan = st.columns([2.1, 1])
with kiri:
    with st.container(border=True, key="kartu_1_2"):
        a, b = st.columns([3, 2])
        a.markdown("**SC, DBI, dan CHI per K**")
        idx = b.segmented_control("Indeks", ["SC", "DBI", "CHI"], default="SC", label_visibility="collapsed", key="idx_beranda") or "SC"
        fig = go.Figure()
        for nama, df in ((MV, em), (EAC, ee)):
            fig.add_trace(go.Scatter(x=df.K, y=df[idx], name=nama, mode="lines+markers", line=dict(color=WARNA_METODE[nama], width=2.2),
                                     marker=dict(size=7, line=dict(width=1.5, color="#fff")), hovertemplate=f"{idx} = %{{y:.4f}}"))
        for nama, k in ((MV, h["K_MV"]), (EAC, h["K_EAC"])):
            fig.add_vline(x=k, line=dict(color=WARNA_METODE[nama], dash="dot", width=1.2))
        fig.update_layout(height=300, margin=dict(l=4, r=4, t=8, b=4), hovermode="x unified",
                          legend=dict(orientation="h", x=1, xanchor="right", y=1.12),
                          xaxis=dict(dtick=1, title=None, ticksuffix="", tickprefix="K = "),
                          yaxis=dict(title=None))
        st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})
        st.caption(f"{'Lebih tinggi' if idx != 'DBI' else 'Lebih rendah'} lebih baik · garis titik-titik = K optimal tiap metode.")
with kanan:
    with st.container(border=True, key="kartu_1_3"):
        no = nomor(label_final(h))
        uk = {k: int((no == k).sum()) for k in sorted(set(no))}
        inf = P.info_profil(h["data_bersih"], no)
        w = warna_klaster(len(uk))
        st.markdown(f"**Proporsi klaster · {'MV' if h['pemenang'] == MV else 'EAC'} K = {h['K_FINAL']}**")
        fig = go.Figure(go.Pie(labels=[f"Klaster {k} · {inf[k]['nama']}" for k in uk], values=list(uk.values()), hole=.7, sort=False,
                               marker=dict(colors=[w[str(k)] for k in uk], line=dict(color="#fff", width=2)),
                               textinfo="none", hovertemplate="%{label}<br>%{value} UMKM (%{percent})<extra></extra>"))
        fig.update_layout(height=200, margin=dict(l=0, r=0, t=4, b=4), showlegend=False,
                          annotations=[dict(text=f"<b style='font-size:22px'>{angka(len(no))}</b><br>UMKM", showarrow=False,
                                            font=dict(size=12, color="#6B7280"))])
        st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})
        legenda([(f"Klaster {k} · {inf[k]['nama']}", f"{n / len(no) * 100:.1f}%", w[str(k)]) for k, n in uk.items()])

# ---------------------------------------------------------------- sensitivitas + log proses
kiri, kanan = st.columns([2.1, 1])
with kiri:
    with st.container(border=True, key="kartu_1_4"):
        st.markdown("**Analisis sensitivitas · rerata peringkat gabungan MV vs EAC per K**")
        t = h["sensitivitas"]
        xs = [f"K = {k}" for k in t.K]
        fig = go.Figure([go.Bar(name=n, x=xs, y=t[f"Rerata {'MV' if n == MV else 'EAC'}"],
                                marker=dict(color=WARNA_METODE[n], cornerradius=4)) for n in (MV, EAC)])
        fig.update_layout(barmode="group", height=250, margin=dict(l=4, r=4, t=8, b=4), bargap=.35, bargroupgap=.1,
                          legend=dict(orientation="h", x=1, xanchor="right", y=1.15), hovermode="x unified",
                          yaxis=dict(rangemode="tozero", title=None))
        st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})
        hit = t["Lebih baik"].value_counts()
        atas = h["gabungan"].iloc[0]
        st.caption(f"Lebih kecil lebih baik · urutan teratas dari 18 hasil: {atas.Skema} K = {int(atas.K)} (rerata {atas.Rerata:.2f}) · EAC unggul pada {hit.get('EAC', 0)} K, MV pada {hit.get(MV, 0)} K, seri {hit.get('seri', 0)} K, "
                   f"partisi identik {hit.get('identik', 0)} K. Analisis ini pelengkap dan tidak mengubah keputusan.")
with kanan:
    with st.container(border=True, key="kartu_1_5"):
        st.markdown('**Log proses** <span class="live" style="float:right"><span class="dot" style="background:#16A34A"></span>'
                    'sesi ini</span>', unsafe_allow_html=True)
        log = (aktif() or {}).get("log") or []
        if log:
            feed(ringkas_log(log))
        else:
            st.caption("Log tersedia setelah analisis dijalankan pada sesi ini.")

c = st.columns(3)
c[0].page_link("halaman/5_perbandingan.py", label="Detail Skenario 4", icon=":material/leaderboard:")
c[1].page_link("halaman/6_profil.py", label="Profil klaster", icon=":material/groups:")
c[2].page_link("halaman/7_cek.py", label="Cek UMKM baru", icon=":material/person_search:")

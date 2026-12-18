from utils import chips_status
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import pipeline as P
from tema import kepala, kartu_klaster
from utils import (wajib_tahap1, nomor, warna_klaster, profil_biner, usulan_awal, nama_klaster, tampil_profil, angka, rupiah,
                   label_metode, LABEL, BINER, NUMERIK, tampil_aman, ciri_klaster)

kepala("Profil Klaster", "Karakteristik tiap klaster, nama profil, skala usaha, dan usulan pembinaan awal UMKM.", chips=chips_status())
h = wajib_tahap1()
b = h["data_bersih"]

pilihan = [h["pemenang"]] + [m for m in P.METODE if m != h["pemenang"]]
metode = st.segmented_control("Metode", pilihan, default=h["pemenang"],
                              format_func=lambda m: f"{m} · K = {h['K_MV'] if m == 'Majority Voting' else h['K_EAC']}"
                              + (" (terpilih)" if m == h["pemenang"] else ""))
metode = metode or h["pemenang"]
K = h["K_MV"] if metode == "Majority Voting" else h["K_EAC"]
no = nomor(label_metode(h, metode))
if metode != h["pemenang"] and K == h["K_FINAL"]:
    # samakan nomor klaster dengan metode terpilih (irisan anggota terbesar) agar mudah dibandingkan
    ref = nomor(label_metode(h, h["pemenang"]))
    ct = pd.crosstab(no, ref)
    no = np.array([ct.loc[m].idxmax() for m in no])
    st.caption(f"Nomor klaster {metode} diselaraskan dengan klaster {h['pemenang']} (irisan anggota terbesar).")

ukuran = pd.Series(no).value_counts().sort_index()
info = P.info_profil(b, no)
W = warna_klaster(int(no.max()))
pb = profil_biner(b, no)
kartu_klaster(ukuran, len(no), W, info, lambda k: ciri_klaster(info[k], pb.loc[k]), lambda k: usulan_awal(info[k], pb.loc[k]))
st.caption("Setiap ciri menyebut kondisi yang dialami mayoritas anggota klaster beserta jumlah UMKM-nya. Skala usaha mengikuti omset "
           "tahunan pada PP No. 7 Tahun 2021. Usulan pembinaan disusun dari ciri tersebut: belum online → pelatihan pemasaran digital; "
           "belum memiliki NIB → fasilitasi NIB; mengalami kesulitan usaha → pendampingan kendala usaha (diawali identifikasi jenis "
           "kendala karena data tidak mencatat jenisnya); sudah memiliki NIB dan sudah online → pengembangan usaha menuju skala "
           "berikutnya. Usulan bersifat acuan awal; bentuk program tetap ditetapkan dinas.")

d = b.assign(Klaster=no, SKALA=P.skala_data(b).values)
kls = list(ukuran.index)
lbl = {k: nama_klaster(info, k) for k in kls}
RUPIAH = ["OMSET", "BIAYA_PRODUKSI", "GAJI_KARYAWAN"]

tp, tv, tsk, tw, tm, ts, tl = st.tabs(["Profil ringkas", "Karakteristik variabel", "Skala usaha", "Sebaran wilayah", "Sebaran klaster",
                                       "Sektor usaha", "Anggota klaster"])
with tp:
    prof = P.profil_ringkas(b, no)
    st.dataframe(tampil_profil(prof), width="stretch", hide_index=True)
    st.caption("Numerik memakai median (tahan terhadap pencilan); YA/TIDAK memakai modus beserta proporsinya; sertifikasi "
               "ditampilkan median, rata-rata, dan proporsi UMKM yang punya minimal satu sertifikasi.")

with tv:
    v = st.selectbox("Variabel", NUMERIK + BINER, index=NUMERIK.index("OMSET"), format_func=lambda c: LABEL[c])
    if v in BINER:
        t = d.groupby("Klaster")[v + "_BIN"].mean().mul(100)
        fig = go.Figure(go.Bar(x=[lbl[k] for k in t.index], y=t.values, marker=dict(color=[W[str(k)] for k in t.index], cornerradius=4),
                               text=[f"{x:.1f}%".replace(".", ",") for x in t.values], textposition="outside",
                               hovertemplate="%{x}<br>%{y:.1f}% menjawab YA<extra></extra>"))
        fig.update_layout(height=420, title=f"{LABEL[v]}: persentase anggota menjawab YA", bargap=.45,
                          yaxis=dict(range=[0, 112], title="% anggota klaster"), xaxis=dict(title=None))
        st.plotly_chart(fig, width="stretch", theme=None)
    else:
        t = d.groupby("Klaster")[v].agg(["median", "mean", "min", "max"])
        t.index = [lbl[k] for k in t.index]
        t.columns = ["Median", "Rata-rata", "Min", "Max"]
        t = t.rename_axis("Klaster").reset_index()
        if v in RUPIAH:
            for c in ["Median", "Rata-rata", "Min", "Max"]:
                t[c] = t[c].map(rupiah)
            st.dataframe(t, width="stretch", hide_index=True)
        else:
            st.dataframe(t.round(2), width="stretch", hide_index=True)
        st.caption(f"{LABEL[v]} per klaster dalam nilai asli (sebelum transformasi). Median lebih tahan terhadap pencilan "
                   "daripada rata-rata.")

with tsk:
    skala_ada = [s for s in P.SKALA_URUT if (d.SKALA == s).any()]
    WARNA_SKALA = dict(zip(P.SKALA_URUT, ["#9CC3E6", "#2E75B6", "#1F4E79", "#0B2545"]))
    ct = pd.crosstab(d.Klaster, d.SKALA).reindex(columns=skala_ada, fill_value=0)
    pct = ct.div(ct.sum(axis=1), axis=0) * 100
    fig = go.Figure([go.Bar(name=s, y=[lbl[k] for k in pct.index], x=pct[s], orientation="h",
                            marker=dict(color=WARNA_SKALA[s], line=dict(color="#fff", width=2)),
                            text=[f"{x:.1f}%".replace(".", ",") if x >= 6 else "" for x in pct[s]], textposition="inside",
                            insidetextanchor="middle", customdata=ct[s],
                            hovertemplate=f"{s}<br>%{{x:.1f}}% (%{{customdata}} UMKM)<extra></extra>") for s in skala_ada])
    fig.update_layout(barmode="stack", height=360, title="Komposisi skala usaha per klaster",
                      xaxis=dict(title="% anggota klaster", range=[0, 100], dtick=25), yaxis=dict(autorange="reversed", title=None),
                      legend=dict(orientation="h", y=-0.22), margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig, width="stretch", theme=None)
    q = d.groupby("Klaster").OMSET.quantile([.25, .5, .75]).unstack()
    tab = pd.DataFrame({"Klaster": [f"Klaster {k}" for k in kls], "Nama profil": [info[k]["nama"] for k in kls],
                        **{s: ct[s].values for s in skala_ada},
                        "Kemurnian (%)": [round(info[k]["kemurnian"], 1) for k in kls],
                        "Q1 omset": q[.25].map(rupiah).values, "Median omset": q[.5].map(rupiah).values,
                        "Q3 omset": q[.75].map(rupiah).values})
    st.dataframe(tab, width="stretch", hide_index=True)
    kem = sum(info[k]["kemurnian"] * info[k]["n"] for k in kls) / len(d)
    st.caption(f"Kriteria hasil penjualan tahunan (PP No. 7 Tahun 2021): usaha mikro s.d. Rp2 miliar; usaha kecil > Rp2 miliar s.d. "
               f"Rp15 miliar; usaha menengah > Rp15 miliar s.d. Rp50 miliar. Kemurnian berbobot seluruh klaster: "
               f"{angka(kem, 1)}%. Skala usaha tidak dipakai dalam pembentukan klaster; skala hanya dipakai untuk memberi nama.")

with tw:
    sw = P.sebaran_wilayah(b, no)
    if sw is None:
        st.info("Berkas yang diunggah tidak memuat kolom KAB_KOTA, sehingga sebaran wilayah tidak dapat ditampilkan. "
                "Tambahkan kolom KAB_KOTA (misalnya \"[07] MALANG\") lalu jalankan ulang analisis.", icon=":material/info:")
    else:
        c = st.columns(3)
        c[0].metric("Kabupaten/kota tercakup", angka(int((sw.index != "TIDAK DIKETAHUI").sum())), border=True,
                    icon=":material/location_city:")
        c[1].metric("Wilayah terbanyak", sw.index[0].title(), f"{angka(int(sw.Total.iloc[0]))} UMKM", delta_color="gray",
                    delta_arrow="off", border=True, icon=":material/pin_drop:")
        c[2].metric("5 wilayah teratas", f"{sw.Total.iloc[:5].sum() / sw.Total.sum() * 100:.1f}%".replace(".", ","),
                    "dari seluruh UMKM", delta_color="gray", delta_arrow="off", border=True, icon=":material/donut_small:")
        n_top = st.slider("Jumlah wilayah ditampilkan", 5, len(sw), min(15, len(sw)), key="n_wilayah")
        st.caption("Panjang batang = jumlah UMKM; warna = klaster.")
        top = sw.iloc[:n_top]
        fig = go.Figure([go.Bar(name=lbl[k], y=[w.title() for w in top.index], x=top[k], orientation="h",
                                marker=dict(color=W[str(k)], line=dict(color="#fff", width=1)),
                                customdata=(top[k] / top.Total * 100).round(1),
                                hovertemplate=f"{lbl[k]}<br>%{{x}} UMKM (%{{customdata}}% dari wilayah ini)<extra></extra>")
                         for k in kls])
        fig.update_layout(barmode="stack", height=max(360, 26 * n_top + 120), title=f"{n_top} kabupaten/kota dengan UMKM terbanyak",
                          xaxis=dict(title=None), yaxis=dict(autorange="reversed", title=None),
                          legend=dict(orientation="h", y=-0.1, yanchor="top", traceorder="normal"), margin=dict(l=10, r=10, t=50, b=50))
        st.plotly_chart(fig, width="stretch", theme=None)
        rows = []
        for k in kls:
            urut = sw[k].sort_values(ascending=False, kind="mergesort")
            urut = urut[urut > 0].iloc[:3]
            rows.append({"Klaster": lbl[k], "Jumlah UMKM": int(ukuran[k]), "Jumlah wilayah": int((sw[k] > 0).sum()),
                         "3 wilayah terbanyak": " · ".join(f"{w.title()} ({n}; {n / ukuran[k] * 100:.1f}%)".replace(".", ",")
                                                          for w, n in urut.items())})
        st.markdown("**Wilayah terbanyak pada tiap klaster**")
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
        st.markdown("**Jumlah UMKM per kabupaten/kota dan klaster**")
        tab = sw.rename(columns={k: lbl[k] for k in kls}).reset_index()
        tab["Kabupaten/Kota"] = tab["Kabupaten/Kota"].str.title()
        st.dataframe(tab, width="stretch", hide_index=True, height=360)
        st.caption("Kolom KAB_KOTA hanya dipakai untuk menggambarkan sebaran wilayah anggota klaster dan tidak dipakai dalam "
                   "pembentukan klaster. Kode wilayah di depan nama (misalnya \"[07]\") dibuang agar penulisan seragam.")

with tm:
    E = h["MDS2"]
    dd = pd.DataFrame({"Dimensi 1": E[:, 0], "Dimensi 2": E[:, 1], "Klaster": [lbl[k] for k in no], "k": no}).sort_values("k")
    fig = px.scatter(dd, x="Dimensi 1", y="Dimensi 2", color="Klaster", opacity=.75,
                     color_discrete_map={lbl[k]: W[str(k)] for k in kls})
    fig.update_traces(marker=dict(size=7, line=dict(width=0.6, color="#fff")))
    fig.update_layout(height=480, title=f"Sebaran UMKM per klaster · {metode} K = {K}",
                      legend=dict(title=None, orientation="h", y=-0.15))
    st.plotly_chart(fig, width="stretch", theme=None)
    st.caption("Setiap titik adalah satu UMKM. Kemiripan antar-UMKM (jarak Gower, 9 variabel) diringkas menjadi dua dimensi "
               "dengan MDS: titik yang berdekatan memiliki profil yang mirip. Grafik ini hanya untuk gambaran; banyak titik bertumpuk "
               "karena UMKM dengan jawaban YA/TIDAK yang sama letaknya berdekatan.")

with ts:
    nm = b.JENIS_LAPANGAN_USAHA.astype(str).str.replace(r"^\[[^\]]*\]\s*", "", regex=True).str.strip()
    ct = pd.crosstab(nm, no)
    pct = (ct.div(ct.sum(axis=0), axis=1) * 100)
    top = ct.sum(axis=1).sort_values(ascending=False).index[:10]
    fig = go.Figure([go.Bar(name=lbl[k], y=top, x=pct.loc[top, k], orientation="h",
                            marker_color=W[str(k)]) for k in pct.columns])
    fig.update_layout(barmode="group", height=560, title="10 sektor terbanyak: % UMKM tiap klaster",
                      xaxis_title="% anggota klaster", yaxis=dict(autorange="reversed"), legend=dict(orientation="h", y=-0.12))
    st.plotly_chart(fig, width="stretch", theme=None)

with tl:
    k_pilih = st.selectbox("Klaster", kls, format_func=lambda k: f"{lbl[k]} ({angka(ukuran[k])} UMKM)")
    ang = d[d.Klaster == k_pilih].assign(**{"Nama profil": info[k_pilih]["nama"]}).rename(columns={"SKALA": "Skala usaha"})
    kolom = (["Klaster", "Nama profil", "ID_BINAAN"] + (["KAB_KOTA"] if "KAB_KOTA" in ang.columns else [])
             + ["JENIS_LAPANGAN_USAHA", "Skala usaha"] + NUMERIK + BINER)
    st.dataframe(tampil_aman(ang[kolom], b), width="stretch", hide_index=True, height=360)

from utils import chips_status
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

import pipeline as P

from tema import kepala
from utils import (wajib_tahap1, nomor, label_final, warna_klaster, profil_biner, usulan_awal, ciri_klaster, nama_klaster, transform_isian, tempatkan,
                   leave_one_out, rupiah, angka, LABEL, NUMERIK, tampil_aman, aktif)

h = wajib_tahap1()
K = h["K_FINAL"]
kepala("Cek UMKM Baru", f"Isi profil satu UMKM untuk melihat klaster terdekat pada model terpilih ({h['pemenang']}, K = {K}) "
       "beserta usulan pembinaan awalnya, tanpa menjalankan ulang clustering.", chips=chips_status())

b = h["data_bersih"]
F = h["DATA_DENGAN"].to_numpy(float)
no = nomor(label_final(h))
info = P.info_profil(b, no)

with st.form("form_umkm"):
    st.markdown("**Data UMKM**")
    c = st.columns(3)
    lama = c[0].number_input("Lama usaha (tahun)", 0, 150, 5)
    tk = c[1].number_input("Jumlah tenaga kerja (orang)", 0, 10_000, 2)
    sert = c[2].number_input("Jumlah sertifikasi (0–5)", 0, 5, 0)
    c = st.columns(3)
    omset = c[0].number_input("Omset tahunan (Rp)", 0, 100_000_000_000, 500_000_000, step=10_000_000)
    biaya = c[1].number_input("Biaya produksi (Rp)", 0, 100_000_000_000, 250_000_000, step=10_000_000)
    gaji = c[2].number_input("Gaji karyawan (Rp)", 0, 100_000_000_000, 50_000_000, step=1_000_000)
    c = st.columns(3)
    daring = c[0].radio("Pemasaran online", ["YA", "TIDAK"], horizontal=True)
    sulit = c[1].radio("Mengalami kesulitan usaha", ["YA", "TIDAK"], horizontal=True)
    nib = c[2].radio("Memiliki NIB", ["YA", "TIDAK"], index=1, horizontal=True)
    kirim = st.form_submit_button("Cek klaster", type="primary", icon=":material/search:")

if kirim:
    isian = {"LAMA_USAHA": lama, "JUMLAH_TENAGA_KERJA": tk, "OMSET": omset, "BIAYA_PRODUKSI": biaya, "GAJI_KARYAWAN": gaji,
             "SERTIFIKASI_JUMLAH": sert, "PEMASARAN_ONLINE": daring == "YA", "KESULITAN_USAHA": sulit == "YA",
             "NIB_STATUS": nib == "YA"}
    x, warn = transform_isian(isian, b)
    rata, d = tempatkan(x, F, no)
    k_hasil = int(rata.idxmin())
    urut = rata.sort_values()
    selisih = urut.iloc[1] - urut.iloc[0] if len(urut) > 1 else 1.0
    pb = profil_biner(b, no)

    st.divider()
    c = st.columns([2, 3])
    with c[0]:
        st.markdown(f"### Masuk **Klaster {k_hasil}**")
        st.markdown(f"#### {info[k_hasil]['nama']}")
        st.markdown(f"Ukuran klaster: {angka((no == k_hasil).sum())} UMKM ({angka((no == k_hasil).mean() * 100, 1)}% dari seluruh UMKM)")
        st.markdown(f"Skala usaha UMKM ini menurut omset tahunan (PP No. 7 Tahun 2021): **{P.skala_usaha(omset)}**")
        st.markdown("**Ciri utama anggota klaster ini:**\n" + "\n".join(
            f"- **{p}** {ket} ({angka(jml)} dari {angka((no == k_hasil).sum())} UMKM)" for p, ket, jml in ciri_klaster(info[k_hasil], pb.loc[k_hasil])))
        st.markdown("**Usulan pembinaan awal klaster ini:**\n" + "\n".join(f"- {u}" for u in usulan_awal(info[k_hasil], pb.loc[k_hasil])))
        for w in warn:
            st.warning(w, icon=":material/warning:")
        if selisih < 0.02:
            st.info(f"UMKM ini juga hampir memiliki kemiripan dengan {nama_klaster(info, int(urut.index[1]))} "
                    f"(selisih rata-rata jarak {selisih:.3f}).", icon=":material/info:")
    with c[1]:
        dd = pd.DataFrame({"Klaster": [nama_klaster(info, int(k)) for k in rata.index], "k": [str(k) for k in rata.index], "Jarak": rata.values})
        fig = px.scatter(dd, x="Jarak", y="Klaster", color="k", color_discrete_map=warna_klaster(K), text=dd.Jarak.round(3),
                         labels={"Jarak": "Rata-rata jarak Gower ke anggota klaster (lebih kecil = lebih mirip)", "Klaster": ""})
        fig.update_traces(marker=dict(size=16, line=dict(width=1, color="white")), textposition="middle right")
        fig.update_layout(height=80 + 50 * K, margin=dict(l=10, r=40, t=10, b=10), showlegend=False, yaxis=dict(autorange="reversed"),
                          xaxis=dict(range=[0, float(rata.max()) * 1.2]))
        st.plotly_chart(fig, width="stretch", theme=None)

    st.markdown("**Lima UMKM paling mirip**")
    idx = np.argsort(d)[:5]
    mirip = tampil_aman(b.iloc[idx][["ID_BINAAN", "JENIS_LAPANGAN_USAHA", "PEMASARAN_ONLINE", "KESULITAN_USAHA", "NIB_STATUS"]],
                        b)
    mirip.insert(2, "Klaster", no[idx])
    mirip.insert(3, "Kemiripan (%)", ((1 - d[idx]) * 100).round(1))
    st.dataframe(mirip, width="stretch", hide_index=True)

    med = b.assign(Klaster=no).groupby("Klaster")[NUMERIK].median()
    st.markdown("**Isian dibandingkan median klaster**")
    fmt = lambda v, x: rupiah(x) if v in ("OMSET", "BIAYA_PRODUKSI", "GAJI_KARYAWAN") else angka(x, 0 if float(x).is_integer() else 1)
    st.dataframe(pd.DataFrame({"Variabel": [LABEL[v] for v in NUMERIK], "Isian": [fmt(v, isian[v]) for v in NUMERIK],
                               f"Median Klaster {k_hasil} · {info[k_hasil]['nama']}": [fmt(v, med.loc[k_hasil, v]) for v in NUMERIK]}),
                 width="stretch", hide_index=True)

with st.expander("Seberapa dapat dipercaya aturan penempatan ini?"):
    acc, per = leave_one_out(h["D"], no)
    st.markdown(f"Uji *leave-one-out*: setiap UMKM ditempatkan memakai UMKM lainnya lalu dicocokkan dengan label aslinya. "
                f"Kesesuaian: **{acc:.2f}%**.")
    st.dataframe(per.round(1), width="stretch", hide_index=True)
    st.caption("Aturan: nilai diproses dengan perlakuan yang sama (log1p untuk omset, biaya, dan gaji, lalu Min-Max memakai rentang "
               "data unggahan), dihitung jarak Gower (bobot sama, 9 variabel) ke seluruh UMKM berlabel, lalu dipilih klaster dengan "
               "rata-rata jarak terkecil.")

from utils import chips_status
import time

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import pipeline as P
from tema import kepala
from utils import (gudang, sidik, aktif, hasil, stabilitas, angka, jalankan_tahap2_ui, excel_hasil, pelapor,
                   simpan_ke_disk, muat_dari_disk, ada_di_disk, hapus_dari_disk, tampil_aman, audit_aman,
                   berkas_hasil_bytes, muat_berkas_hasil, DI_CLOUD)
import berkas_hasil as BH
from pathlib import Path

kepala("Unggah & Jalankan", "Unggah data awal UMKM, lalu jalankan analisis secara bertahap. Tahap 1 menjalankan praproses dan "
       "Skenario 1–4 (composite ranking); Tahap 2 menjalankan uji stabilitas ARI.", chips=chips_status())


# ================================================================ unggah
with st.container(border=True, key="kartu_2_1"):
    st.markdown("**:material/upload_file: Berkas data**")
    st.caption("Excel (.xlsx) atau CSV dengan kolom yang sama seperti data awal 2.000 baris. Kolom wajib: "
               + ", ".join(P.KOLOM_WAJIB) + ". Kolom IDENTITAS_UMKM (UMKM0001 dst.) boleh disertakan; bila tidak ada, "
               "kode dibuat otomatis setelah duplikat dihapus. Kolom KAB_KOTA boleh disertakan untuk menampilkan sebaran "
               "wilayah pada Profil Klaster (tidak dipakai dalam pembentukan klaster).")
    berkas = st.file_uploader("Unggah berkas data", type=["xlsx", "csv"], label_visibility="collapsed")
    if berkas is not None:
        isi = berkas.getvalue()
        kunci = sidik(isi)
        g = gudang()
        if kunci not in g:
            tersimpan = muat_dari_disk(kunci)
            if tersimpan is not None:
                g[kunci] = tersimpan
                st.toast("Hasil tersimpan untuk berkas ini dimuat dari laptop, tidak perlu menjalankan ulang.",
                         icon=":material/history:")
            else:
                raw = P.baca_berkas(berkas, berkas.name)
                g[kunci] = {"nama": berkas.name, "raw": raw, "masalah": P.cek_format(raw), "h1": None, "h2": None}
        if st.session_state.get("kunci") != kunci:     # muat ulang halaman agar status di kepala & sidebar ikut terbarui
            st.session_state["kunci"] = kunci
            st.rerun()
    with st.expander("Punya berkas hasil (.umkm)? Muat di sini tanpa menjalankan ulang", icon=":material/history:"):
        st.caption("Berkas .umkm diperoleh dari tombol **Unduh berkas hasil** setelah analisis selesai. Memuat berkas ini "
                   "langsung menampilkan seluruh hasil Tahap 1 dan Tahap 2 tanpa perlu mengunggah data awal.")
        bh = st.file_uploader("Unggah berkas hasil", type=["umkm"], key="umkm_up", label_visibility="collapsed")
        if bh is not None:
            tanda = sidik(bh.getvalue())
            if st.session_state.get("umkm_dimuat") != tanda:
                try:
                    k_bh, obj = muat_berkas_hasil(bh.getvalue())
                except BH.BerkasTidakValid as e:
                    st.error(str(e), icon=":material/error:")
                else:
                    gudang()[k_bh] = obj
                    st.session_state["umkm_dimuat"] = tanda
                    st.session_state["kunci"] = k_bh
                    st.toast("Berkas hasil dimuat. Seluruh menu dapat langsung dibuka.", icon=":material/history:")
                    st.rerun()
    if DI_CLOUD:
        st.caption(":material/cloud: Aplikasi berjalan di server, jadi hasil **tidak disimpan di server**. Setelah analisis "
                   "selesai, unduh **berkas hasil (.umkm)** agar lain kali cukup memuat berkas tersebut.")
    else:
        st.toggle("Simpan hasil di laptop ini", key="simpan_lokal_w", value=st.session_state.get("simpan_lokal", True),
                  on_change=lambda: st.session_state.update(simpan_lokal=st.session_state["simpan_lokal_w"]),
                  help="Hasil Tahap 1 dan Tahap 2 disimpan ke folder hasil_tersimpan di dalam folder aplikasi. Saat aplikasi "
                       "dibuka lagi, cukup unggah berkas data yang sama dan hasil langsung dimuat. Jangan bagikan folder ini.")
    k_aktif = st.session_state.get("kunci")
    if k_aktif and ada_di_disk(k_aktif):
        c_ = st.columns([3, 1])
        c_[0].caption(":material/save: Hasil untuk berkas ini sudah tersimpan di laptop (folder hasil_tersimpan).")
        if c_[1].button("Hapus hasil tersimpan", icon=":material/delete:", key="hapus_simpan"):
            hapus_dari_disk(k_aktif)
            gudang().pop(k_aktif, None)
            st.session_state.pop("kunci", None)
            st.toast("Hasil tersimpan dihapus. Unggah ulang berkas untuk menjalankan analisis dari awal.", icon=":material/delete:")
            st.rerun()

a = aktif()
if a is None:
    st.info("Unggah berkas untuk memulai. Proses lengkap untuk 2.000 baris memerlukan sekitar 3–10 menit, tergantung "
            "kecepatan komputer (Tahap 1 sekitar 1,5–4 menit, Tahap 2 sekitar 2–5 menit). Bila hasil pernah disimpan, "
            "mengunggah berkas yang sama langsung memuat hasil tanpa menjalankan ulang.",
            icon=":material/info:")
    st.stop()

raw = a["raw"]
galat = [m for t, m in a["masalah"] if t == "galat"]
for t, m in a["masalah"]:
    (st.error if t == "galat" else st.warning)(m, icon=":material/error:" if t == "galat" else ":material/warning:")

# ================================================================ tombol tahap
with st.container(border=True, key="kartu_2_2"):
    st.markdown("**:material/play_circle: Jalankan analisis**")
    c = st.columns(2)
    with c[0]:
        st.markdown("**Tahap 1** · praproses, Skenario 1 (2 versi × 9 K × 3 algoritma), Skenario 2 MV, Skenario 3 EAC, "
                    "composite ranking dan analisis sensitivitas Skenario 4.")
        if a["h1"] is not None:
            st.success("Selesai" + (" · dimuat dari hasil tersimpan." if a.get("dari_disk") else "."), icon=":material/check_circle:")
        elif st.button("Jalankan Tahap 1 · Clustering & composite ranking", type="primary", icon=":material/play_arrow:",
                       disabled=bool(galat)):
            bar = st.progress(0.0, text="Memulai…")
            a["log"] = []
            try:
                h = P.jalankan_tahap1(raw, progres=pelapor(bar, a["log"], 1))
            except Exception as e:
                st.error(f"Tahap 1 gagal: {e}", icon=":material/error:")
            else:
                h["info"]["nama_berkas"] = a["nama"]
                a["h1"], a["h2"] = h, None
                a.pop("xlsx", None)
                simpan_ke_disk(st.session_state.get("kunci"), a)
                st.rerun()
    with c[1]:
        st.markdown(f"**Tahap 2** · uji stabilitas ARI: base clustering diulang {P.N_RUN} kali (seed 0–{P.N_RUN - 1}) pada K optimal MV "
                    f"dan K optimal EAC, lalu dihitung ARI {P.N_RUN * (P.N_RUN - 1) // 2} pasangan run.")
        if a["h1"] is None:
            st.caption("Tersedia setelah Tahap 1 selesai.")
        elif a["h2"] is not None:
            st.success("Selesai" + (" · dimuat dari hasil tersimpan." if a.get("dari_disk") else "."), icon=":material/check_circle:")
        else:
            jalankan_tahap2_ui("tahap2_data")
    st.caption("Jangan berpindah menu atau menutup halaman saat proses berjalan, karena proses akan terhenti dan harus diulang.")
    if a["h1"] is not None:
        if "xlsx" not in a or a.get("xlsx_h2") != (a["h2"] is not None):
            a["xlsx"] = excel_hasil(a["h1"], a["h2"])
            a["xlsx_h2"] = a["h2"] is not None
        cu = st.columns([1, 1, 2])
        cu[0].download_button("Unduh seluruh hasil (Excel)", a["xlsx"], file_name="Hasil_Dashboard_MV_EAC_Komposit.xlsx",
                              mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", icon=":material/download:")
        cu[1].download_button("Unduh berkas hasil (.umkm)", berkas_hasil_bytes(st.session_state.get("kunci"), a),
                              file_name=f"hasil_{Path(a['nama']).stem}.umkm", mime="application/zip", icon=":material/save:",
                              help="Simpan berkas ini, lalu muat kembali lewat \"Punya berkas hasil (.umkm)?\" agar tidak perlu "
                                   "menjalankan ulang. Berkas tidak memuat nama pemilik, nama usaha, dan nomor NIB, tetapi tetap "
                                   "berisi data UMKM, jadi jangan dibagikan.")
        if a["h2"] is None:
            cu[2].caption("Unduh berkas hasil setelah Tahap 2 selesai agar uji stabilitas ARI ikut tersimpan.")

# ================================================================ data dan praproses
st.markdown("#### Data dan praproses")
h = hasil()
if h is None:
    c = st.columns(3)
    c[0].metric("Baris", angka(len(raw)))
    c[1].metric("Kolom pemodelan", len(P.NUMERIK) + len(P.BINER),
                help=f"{len(P.NUMERIK)} variabel numerik + {len(P.BINER)} variabel biner yang dipakai dalam clustering.")
    c[2].metric("Duplikat persis", angka(int(raw.duplicated().sum())))
    st.dataframe(tampil_aman(raw), width="stretch", height=300, hide_index=True)
    st.caption("Nama pemilik, nama usaha, dan nomor NIB tidak ditampilkan.")
    st.stop()

inf = h["info"]
c = st.columns(4)
c[0].metric("Baris data awal", angka(inf["n_awal"]))
c[1].metric("Kolom pemodelan", len(P.NUMERIK) + len(P.BINER),
            help=f"{len(P.NUMERIK)} variabel numerik + {len(P.BINER)} variabel biner yang dipakai dalam clustering "
                 f"(data awal memiliki {inf['n_kolom']} kolom).")
c[2].metric("Duplikat dihapus", angka(inf["n_duplikat"]))
c[3].metric("UMKM unik dianalisis", angka(inf["n_bersih"]))

t1, t2, t3, t4 = st.tabs(["Data awal", "Kualitas data", "Data bersih", "Transformasi & normalisasi"])
with t1:
    st.dataframe(tampil_aman(raw), width="stretch", height=320, hide_index=True)
    st.caption("Nama pemilik, nama usaha, dan nomor NIB tidak ditampilkan.")
    with st.expander("Pemeriksaan kolom"):
        st.dataframe(audit_aman(h["audit_kolom"]), width="stretch", hide_index=True)
with t2:
    c = st.columns(2)
    with c[0]:
        st.markdown("**Missing value (setelah hapus duplikat)**")
        st.dataframe(h["missing_value"], width="stretch", hide_index=True)
    with c[1]:
        st.markdown("**Imputasi**")
        if len(h["log_imputasi"]):
            st.dataframe(h["log_imputasi"], width="stretch", hide_index=True)
        else:
            st.caption("Tidak ada nilai yang perlu diimputasi.")
        st.caption("Aturan: tahun mulai 0 dianggap missing; numerik diisi median, kategorikal diisi modus; "
                   "PEMASARAN_ONLINE '-' dianggap missing.")
    st.markdown("**Statistik variabel numerik**")
    st.dataframe(h["statistik_numerik"].round(3), width="stretch", hide_index=True)
with t3:
    b = h["data_bersih"]
    st.dataframe(tampil_aman(b, b), width="stretch", height=320, hide_index=True)
    st.caption("Identitas UMKM = kode UMKM0001 dst. (dari berkas bila tersedia, atau dibuat otomatis setelah duplikat dihapus) · LAMA_USAHA = 2026 − TAHUN_MULAI_USAHA · SERTIFIKASI_JUMLAH = jumlah item sertifikasi · "
               "NIB_STATUS: '-' atau semua angka 0 = TIDAK, selain itu YA · variabel biner dienkode YA = 1, TIDAK = 0.")
with t4:
    st.dataframe(h["perlakuan_variabel"].round(4), width="stretch", hide_index=True)
    v = st.selectbox("Lihat sebaran variabel", P.NUMERIK, format_func=lambda c: P.LABEL[c])
    fig = go.Figure()
    fig.add_trace(go.Histogram(x=h["DATA_TANPA"][v], name="Tanpa normalisasi (setelah perlakuan)", marker_color="#94A3B8", opacity=.8))
    fig.add_trace(go.Histogram(x=h["DATA_DENGAN"][v], name="Dengan normalisasi (Min-Max 0–1)", marker_color="#2563EB", opacity=.8,
                               xaxis="x2", yaxis="y2"))
    fig.update_layout(grid=dict(rows=1, columns=2, pattern="independent"), height=300, bargap=.05,
                      legend=dict(orientation="h", y=-0.25), margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig, width="stretch", theme=None)
    st.caption("Dua versi data ini menjadi masukan Skenario 1.")

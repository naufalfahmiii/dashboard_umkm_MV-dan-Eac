"""Fungsi bersama: penyimpanan hasil, pemeriksaan status, format angka, tabel peringkat, grafik, profil,
dan aturan penempatan UMKM baru."""
import hashlib
import os
import pickle
from pathlib import Path
import io
import time
from datetime import datetime

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import berkas_hasil as BH
import pipeline as P
from tema import WARNA_KLASTER, WARNA_METODE, chip

NUMERIK, BINER, LABEL = P.NUMERIK, P.BINER, P.LABEL
LOG1P = [c for c, k in P.SELECTOR.items() if k == "C"]


# ------------------------------------------------------------------ penyimpanan hasil
@st.cache_resource(show_spinner=False)
def gudang():
    """Hasil per berkas (kunci = sidik isi berkas). Tetap ada selama server berjalan, jadi memuat ulang halaman
    atau mengunggah berkas yang sama tidak menghitung ulang."""
    return {}


def sidik(isi_bytes):
    return hashlib.sha256(isi_bytes).hexdigest()[:16]


# ------------------------------------------------------------------ simpan & muat hasil
FOLDER_SIMPAN = Path(__file__).resolve().parent / "hasil_tersimpan"
VERSI_SIMPAN = "v3-komposit-gabungan"          # diganti bila struktur hasil berubah, agar berkas lama tidak dipakai
DI_CLOUD = Path(__file__).resolve().as_posix().startswith("/mount/src/")   # Streamlit Community Cloud


def _berkas_simpan(kunci):
    return FOLDER_SIMPAN / f"hasil_{kunci}.umkm"


def simpan_lokal_aktif():
    return (not DI_CLOUD) and st.session_state.get("simpan_lokal", True)


def _paket(kunci, a):
    """Isi berkas hasil: tanpa nama pemilik, nama usaha, dan nomor NIB (tidak diperlukan setelah Tahap 1)."""
    h1 = dict(a["h1"])
    h1["data_bersih"] = h1["data_bersih"].drop(columns=[c for c in KOLOM_RAHASIA if c in h1["data_bersih"].columns])
    h1["audit_kolom"] = audit_aman(h1["audit_kolom"])
    raw = a["raw"].drop(columns=[c for c in KOLOM_RAHASIA if c in a["raw"].columns])
    isi = {"nama": a["nama"], "raw": raw, "masalah": a["masalah"], "h1": h1, "h2": a.get("h2"), "log": a.get("log", [])}
    meta = {"versi": VERSI_SIMPAN, "kunci": kunci, "nama_berkas": a["nama"], "ada_tahap2": a.get("h2") is not None,
            "dibuat": datetime.now().strftime("%Y-%m-%d %H:%M")}
    return isi, meta


def berkas_hasil_bytes(kunci, a):
    """Berkas .umkm untuk diunduh (disimpan sementara agar tidak dikemas ulang setiap halaman dimuat)."""
    tanda = (a.get("h2") is not None, id(a["h1"]))
    if a.get("_umkm_tanda") != tanda:
        a["_umkm"] = BH.kemas(*_paket(kunci, a))
        a["_umkm_tanda"] = tanda
    return a["_umkm"]


def muat_berkas_hasil(isi_bytes):
    """bytes .umkm -> (kunci, data aktif). Melempar BH.BerkasTidakValid bila berkas tidak sesuai."""
    obj, meta = BH.buka(isi_bytes)
    if meta.get("versi") != VERSI_SIMPAN:
        raise BH.BerkasTidakValid("Berkas hasil dibuat oleh versi aplikasi yang berbeda; jalankan ulang analisis dari data awal.")
    obj["dari_disk"] = True
    return meta["kunci"], obj


def simpan_ke_disk(kunci, a):
    """Simpan hasil Tahap 1/2 satu berkas ke folder hasil_tersimpan (hanya bila aplikasi berjalan di komputer sendiri)."""
    if not simpan_lokal_aktif() or a.get("h1") is None:
        return
    try:
        FOLDER_SIMPAN.mkdir(exist_ok=True)
        tmp = _berkas_simpan(kunci).with_suffix(".tmp")
        tmp.write_bytes(BH.kemas(*_paket(kunci, a)))
        os.replace(tmp, _berkas_simpan(kunci))
    except Exception as e:                       # penyimpanan bersifat tambahan; analisis tetap jalan bila gagal
        st.warning(f"Hasil tidak dapat disimpan ke laptop: {e}", icon=":material/warning:")


def muat_dari_disk(kunci):
    if DI_CLOUD:
        return None
    f = _berkas_simpan(kunci)
    if f.exists():
        try:
            return muat_berkas_hasil(f.read_bytes())[1]
        except Exception:
            return None
    lama = FOLDER_SIMPAN / f"hasil_{kunci}.pkl"            # berkas dari versi v4/v5 (pickle lokal buatan sendiri)
    if lama.exists():
        try:
            with open(lama, "rb") as fh:
                isi = pickle.load(fh)
            if isi.pop("versi", None) == VERSI_SIMPAN:
                isi["dari_disk"] = True
                return isi
        except Exception:
            return None
    return None


def ada_di_disk(kunci):
    return (not DI_CLOUD) and (_berkas_simpan(kunci).exists() or (FOLDER_SIMPAN / f"hasil_{kunci}.pkl").exists())


def hapus_dari_disk(kunci):
    try:
        _berkas_simpan(kunci).unlink(missing_ok=True)
        (FOLDER_SIMPAN / f"hasil_{kunci}.pkl").unlink(missing_ok=True)
    except Exception:
        pass


def aktif():
    k = st.session_state.get("kunci")
    return gudang().get(k) if k else None


def hasil():
    a = aktif()
    return a.get("h1") if a else None


def stabilitas():
    a = aktif()
    return a.get("h2") if a else None


def wajib_tahap1():
    h = hasil()
    if h is None:
        st.info("Belum ada hasil pada sesi ini. Unggah data lalu jalankan **Tahap 1** di menu **Unggah & Jalankan**. Bila halaman "
                "baru dimuat ulang, cukup unggah ulang berkas yang sama: hasil yang sudah dihitung langsung dipakai lagi.",
                icon=":material/info:")
        st.page_link("halaman/2_data.py", label="Buka menu Unggah & Jalankan", icon=":material/upload_file:")
        st.stop()
    return h


# ------------------------------------------------------------------ identitas UMKM (nama dan nomor NIB tidak pernah ditampilkan)
KOLOM_RAHASIA = ["NAMA_PEMILIK", "NAMA_USAHA", "NIB"]
KODE = "Identitas UMKM"


def peta_kode(bersih):
    """ID_BINAAN -> kode identitas. Memakai kolom IDENTITAS_UMKM bila ada di berkas; bila tidak, dibuat UMKM0001,
    UMKM0002, ... sesuai urutan data bersih (setelah duplikat dihapus)."""
    if "IDENTITAS_UMKM" in bersih.columns:
        return dict(zip(bersih["ID_BINAAN"].values, bersih["IDENTITAS_UMKM"].values))
    return {v: f"UMKM{i + 1:04d}" for i, v in enumerate(bersih["ID_BINAAN"].values)}


def tampil_aman(df, bersih=None):
    """Buang nama pemilik, nama usaha, dan nomor NIB. Bila data bersih diberikan, tambahkan kolom Identitas UMKM
    tepat setelah ID_BINAAN (hanya untuk data setelah penghapusan duplikat)."""
    out = df.drop(columns=[c for c in KOLOM_RAHASIA if c in df.columns])
    if "IDENTITAS_UMKM" in out.columns:            # kode sudah ada di berkas yang diunggah: pakai apa adanya
        out = out.rename(columns={"IDENTITAS_UMKM": KODE})
    elif bersih is not None and "ID_BINAAN" in out.columns:
        out.insert(0, KODE, out["ID_BINAAN"].map(peta_kode(bersih)).fillna("-").values)
    if KODE in out.columns and "ID_BINAAN" in out.columns:
        out = out[["ID_BINAAN", KODE] + [c for c in out.columns if c not in (KODE, "ID_BINAAN")]]
    return out


def audit_aman(audit):
    """Contoh nilai kolom identitas pada tabel audit ikut disembunyikan."""
    a = audit.copy()
    if "Contoh nilai" in a.columns:
        a.loc[a["Kolom"].isin(KOLOM_RAHASIA), "Contoh nilai"] = "(disembunyikan)"
    return a


# ------------------------------------------------------------------ format
def angka(v, d=0):
    s = f"{v:,.{d}f}"
    return s.replace(",", "#").replace(".", ",").replace("#", ".")


def rupiah(v):
    return "Rp " + angka(v, 0)


def nomor(lab):
    """Nomor tampilan klaster 1..K = label + 1."""
    return np.asarray(lab).astype(int) + 1


def warna_klaster(n):
    return {str(i + 1): WARNA_KLASTER[i % len(WARNA_KLASTER)] for i in range(n)}


def label_final(h):
    return h["LABEL_MV"][h["K_FINAL"]] if h["pemenang"] == "Majority Voting" else h["LABEL_EAC"][h["K_FINAL"]]


def label_metode(h, metode):
    return h["LABEL_MV"][h["K_MV"]] if metode == "Majority Voting" else h["LABEL_EAC"][h["K_EAC"]]


# ------------------------------------------------------------------ tabel peringkat
KOLOM_PERINGKAT = {"R_SC": "Peringkat SC", "R_DBI": "Peringkat DBI", "R_CHI": "Peringkat CHI",
                   "Jumlah_Peringkat": "Jumlah peringkat", "Mean_Rank": "Mean rank"}


def tabel_peringkat_k(rank, k_opt):
    t = rank[["Urutan", "K", "Mean_Rank", "SC", "DBI", "CHI", "R_SC", "R_DBI", "R_CHI", "Jumlah_Peringkat"]].rename(columns=KOLOM_PERINGKAT)
    for c in ["Urutan", "K", "Peringkat SC", "Peringkat DBI", "Peringkat CHI", "Jumlah peringkat"]:
        t[c] = t[c].astype(int)

    def sorot(r):
        return ["background-color:#EEF2FF;font-weight:700" if r["K"] == k_opt else "" for _ in r]
    return t.style.apply(sorot, axis=1).format({"SC": "{:.4f}", "DBI": "{:.4f}", "CHI": "{:.2f}", "Mean rank": "{:.2f}"})


def tampil_peringkat_k(rank, k_opt, judul):
    st.markdown(f"**{judul}**")
    st.dataframe(tabel_peringkat_k(rank, k_opt), width="stretch", hide_index=True)
    st.caption(f"Baris bersorot = K optimal (K = {k_opt}): mean rank terkecil; bila seri, dipilih SC tertinggi. "
               "Peringkat 1 = SC/CHI tertinggi atau DBI terendah; nilai sama persis mendapat peringkat sama.")


# ------------------------------------------------------------------ grafik
def kurva_indeks(seri, tanda=None, judul=None):
    """seri: dict nama -> DataFrame(K, SC, DBI, CHI). tanda: dict nama -> K yang diberi garis."""
    fig = make_subplots(rows=1, cols=3, subplot_titles=("SC (↑ lebih baik)", "DBI (↓ lebih baik)", "CHI (↑ lebih baik)"))
    for nama, df in seri.items():
        w = WARNA_METODE.get(nama, "#555555")
        for i, m in enumerate(["SC", "DBI", "CHI"]):
            fig.add_trace(go.Scatter(x=df.K, y=df[m], mode="lines+markers", name=nama, legendgroup=nama, showlegend=(i == 0),
                                     line=dict(color=w, width=2), marker=dict(size=8, line=dict(width=2, color="#FFFFFF")),
                                     hovertemplate=f"{m} = %{{y:.4f}}"), row=1, col=i + 1)
    for nama, k in (tanda or {}).items():
        for i in range(3):
            fig.add_vline(x=k, line=dict(color=WARNA_METODE.get(nama, "#888"), dash="dot", width=1.5), row=1, col=i + 1)
    fig.update_xaxes(dtick=1, title_text="K")
    fig.update_layout(height=340, margin=dict(l=10, r=10, t=50, b=10), legend=dict(orientation="h", y=-0.28),
                      title=judul, hovermode="x unified")
    return fig


def grafik_mean_rank_k(rank, k_opt, warna, nama):
    t = rank.sort_values("K")
    fig = go.Figure(go.Bar(x=t.K, y=t.Mean_Rank, marker=dict(color=[warna if k == k_opt else "#CBD5E1" for k in t.K],
                                                             cornerradius=4),
                           text=[f"{v:.2f}" for v in t.Mean_Rank], textposition="outside", cliponaxis=False,
                           hovertemplate="K = %{x}<br>Mean rank = %{y:.2f}<extra></extra>"))
    fig.update_layout(height=280, margin=dict(l=10, r=10, t=40, b=10), title=f"Mean rank {nama} per K (lebih kecil lebih baik)",
                      xaxis=dict(dtick=1, title="K"), yaxis=dict(title="Mean rank", rangemode="tozero"), showlegend=False)
    return fig


# ------------------------------------------------------------------ profil
def profil_biner(bersih, no):
    t = bersih.assign(Klaster=no).groupby("Klaster")[[c + "_BIN" for c in BINER]].mean().mul(100)
    t.columns = [LABEL[c] + " (% YA)" for c in BINER]
    return t


NAIK_KELAS = {"Usaha Mikro": "kecil", "Usaha Kecil": "menengah", "Usaha Menengah": "besar"}
KOL_PB = {c: LABEL[c] + " (% YA)" for c in BINER}


def persen(p):
    """94,8% · 7,0% · 100% (desimal koma; 0% dan 100% tanpa desimal)."""
    return f"{angka(p, 0)}%" if p < 0.05 or p > 99.95 else f"{angka(p, 1)}%"


# kalimat ciri utama: selalu menyebut kondisi MAYORITAS anggota, sehingga angka tidak perlu dibaca terbalik
KALIMAT_BINER = {"NIB_STATUS": ("sudah memiliki NIB", "belum memiliki NIB"),
                 "PEMASARAN_ONLINE": ("sudah memasarkan produk secara online", "belum memasarkan produk secara online"),
                 "KESULITAN_USAHA": ("mengalami kesulitan usaha", "tidak mengalami kesulitan usaha")}


def ciri_klaster(info, pb):
    """Ciri utama klaster dalam bentuk kalimat: list (persen, keterangan, jumlah UMKM)."""
    n, out = info["n"], []
    for c in ["NIB_STATUS", "PEMASARAN_ONLINE", "KESULITAN_USAHA"]:
        p = float(pb[KOL_PB[c]])
        ya, tidak = KALIMAT_BINER[c]
        p_show, teks = (p, ya) if p >= 50 else (100 - p, tidak)
        out.append((persen(p_show), teks, int(round(p_show * n / 100))))
    batas = {"Usaha Mikro": "omset s.d. Rp2 miliar", "Usaha Kecil": "omset > Rp2 miliar s.d. Rp15 miliar",
             "Usaha Menengah": "omset > Rp15 miliar s.d. Rp50 miliar"}.get(info["skala"], "")
    out.append((persen(info["kemurnian"]), f"tergolong {info['skala'].lower()}" + (f" ({batas})" if batas else ""),
                int(round(info["kemurnian"] * n / 100))))
    return out


def usulan_awal(info, pb):
    """Usulan pembinaan awal, sama dengan skripsi (4.6.3) dan notebook. Hanya memakai ciri yang membedakan klaster:
      - mayoritas belum online (< 50%)            -> pelatihan pemasaran digital
      - mayoritas belum ber-NIB (< 50%)           -> fasilitasi pengurusan NIB
      - mayoritas mengalami kesulitan (> 50%)     -> pendampingan penanganan kendala usaha
      - mayoritas sudah ber-NIB dan sudah online  -> pengembangan usaha menuju skala berikutnya
    Sertifikasi dan lama usaha tidak dipakai karena nilainya relatif mirip antarklaster."""
    nib, online, sulit = (float(pb[KOL_PB[c]]) for c in ["NIB_STATUS", "PEMASARAN_ONLINE", "KESULITAN_USAHA"])
    u = []
    if online < 50:
        u.append("Pelatihan pemasaran digital dan pendampingan membuka toko online")
    if nib < 50:
        u.append("Fasilitasi pengurusan NIB (misalnya melalui OSS)")
    if sulit > 50:
        u.append("Pendampingan penanganan kendala usaha, diawali identifikasi jenis kendala")
    if nib >= 50 and online >= 50:
        u.append(f"Pengembangan usaha menuju skala {NAIK_KELAS.get(info['skala'], 'lebih besar')}")
    return u


def nama_klaster(info, k, pendek=False):
    """'Klaster 1 · Usaha Kecil Formal' (atau tanpa kata 'Usaha' bila pendek)."""
    n = info[k]["nama"]
    return f"Klaster {k} · " + (n.replace("Usaha ", "", 1) if pendek else n)


def tampil_profil(prof):
    t = prof.copy()
    for c in ["Omset tahunan (median)", "Biaya produksi (median)", "Gaji karyawan (median)"]:
        t[c] = t[c].map(rupiah)
    for c in ["Proporsi punya NIB", "Proporsi pemasaran online", "Proporsi mengalami kesulitan", "Proporsi punya sertifikasi"]:
        t[c] = t[c].map(lambda v: f"{v * 100:.1f}%")
    return t.style.format({"Persentase (%)": "{:.2f}", "Kemurnian skala (%)": "{:.1f}", "Sertifikasi (rata-rata)": "{:.2f}", "Tenaga kerja (median)": "{:.1f}",
                           "Lama usaha (median)": "{:.1f}", "Sertifikasi (median)": "{:.1f}"})


# ------------------------------------------------------------------ penempatan UMKM baru
def parameter_praproses(bersih):
    par = {}
    for c in NUMERIK:
        v = bersih[c].astype(float).to_numpy()
        if c in LOG1P:
            v = np.log1p(v)
        par[c] = (float(v.min()), float(v.max()))
    return par


def transform_isian(isian, bersih):
    par = parameter_praproses(bersih)
    x, warn = [], []
    for c in NUMERIK:
        v = float(isian[c])
        if c in LOG1P:
            v = np.log1p(max(v, 0.0))
        lo, hi = par[c]
        z = (v - lo) / (hi - lo) if hi > lo else 0.0
        if z < 0 or z > 1:
            warn.append(f"{LABEL[c]} berada di luar rentang data, nilainya dipotong ke batas terdekat.")
        x.append(min(max(z, 0.0), 1.0))
    x += [int(isian[c]) for c in BINER]
    return np.array(x, float), warn


def tempatkan(x, F, no):
    """Rata-rata jarak Gower (bobot sama, 9 variabel) dari UMKM baru ke anggota tiap klaster."""
    F = np.asarray(F, float)
    rng = F.max(0) - F.min(0)
    rng[rng == 0] = 1
    d = ((np.abs(F[:, :6] - x[:6]) / rng[:6]).sum(1) + (F[:, 6:] != x[6:]).sum(1)) / 9.0
    no = np.asarray(no)
    rata = pd.Series({int(k): float(d[no == k].mean()) for k in np.unique(no)}).sort_index()
    return rata, d


def leave_one_out(D, no):
    no = np.asarray(no)
    ks = np.unique(no)
    M = np.zeros((len(no), len(ks)))
    for j, k in enumerate(ks):
        msk = no == k
        n = msk.sum()
        M[:, j] = D[:, msk].sum(1) / np.where(msk, n - 1, n)
    pred = ks[M.argmin(1)]
    per = pd.DataFrame({"Klaster": ks, "Jumlah UMKM": [(no == k).sum() for k in ks],
                        "Sesuai": [(pred[no == k] == k).sum() for k in ks]})
    per["% sesuai"] = per.Sesuai / per["Jumlah UMKM"] * 100
    return float((pred == no).mean() * 100), per


# ------------------------------------------------------------------ unduhan
def excel_hasil(h, s):
    b = h["data_bersih"]
    kode = b["IDENTITAS_UMKM"].values if "IDENTITAS_UMKM" in b.columns else [f"UMKM{i + 1:04d}" for i in range(len(b))]
    lab = pd.DataFrame({"ID_BINAAN": b.ID_BINAAN.values, KODE: kode,
                        "JENIS_LAPANGAN_USAHA": b.JENIS_LAPANGAN_USAHA.values,
                        f"MV_K{h['K_MV']}": nomor(h["LABEL_MV"][h["K_MV"]]), f"EAC_K{h['K_EAC']}": nomor(h["LABEL_EAC"][h["K_EAC"]]),
                        "KLASTER_FINAL": nomor(label_final(h))})
    info = P.info_profil(b, nomor(label_final(h)))
    lab["NAMA_PROFIL"] = lab.KLASTER_FINAL.map(lambda k: info[k]["nama"])
    lab["SKALA_USAHA"] = P.skala_data(b).values
    if "KAB_KOTA" in b.columns:
        lab.insert(2, "KAB_KOTA", b.KAB_KOTA.values)
    ct = pd.crosstab(lab.KLASTER_FINAL.map(lambda k: f"Klaster {k} · {info[k]['nama']}"), lab.SKALA_USAHA, margins=True, margins_name="Total")
    skala = ct.rename_axis("Klaster final").reset_index()
    ring = pd.DataFrame({"Item": ["Berkas", "UMKM dianalisis", "Versi data (Skenario 1)", "K optimal MV (Skenario 2)",
                                  "K optimal EAC (Skenario 3)", "Mean rank MV pada K optimal", "Mean rank EAC pada K optimal",
                                  "Metode terpilih (Skenario 4)", "K final", "ARI stabilitas MV", "ARI stabilitas EAC"],
                         "Nilai": [h["info"].get("nama_berkas", "-"), h["info"]["n_bersih"], h["versi_pemenang"], h["K_MV"], h["K_EAC"],
                                   round(h["komposit"].Mean_Rank.iloc[0], 4), round(h["komposit"].Mean_Rank.iloc[1], 4),
                                   h["pemenang"], h["K_FINAL"],
                                   "-" if s is None else round(s["tabel"].iloc[0]["ARI rata-rata (skor stabilitas)"], 4),
                                   "-" if s is None else round(s["tabel"].iloc[1]["ARI rata-rata (skor stabilitas)"], 4)]})
    sheets = {"Ringkasan": ring, "Pemeriksaan kolom": audit_aman(h["audit_kolom"]), "Missing value": h["missing_value"],
              "Log imputasi": h["log_imputasi"], "Statistik numerik": h["statistik_numerik"],
              "Perlakuan variabel": h["perlakuan_variabel"],
              "S1 SC partisi dasar": h["base_sc"], "S1 SC per algoritma": h["sc_algo"], "S1 SC per K": h["sc_k"],
              "S2 Eval MV per K": h["eval_mv"], "S2 Peringkat MV": h["rank_mv"], "S2 Acuan MV": h["acuan_mv"],
              "S3 Eval EAC per K": h["eval_eac"], "S3 Peringkat EAC": h["rank_eac"],
              "S4 Mean rank K optimal": h["komposit"], "S4 Peringkat gabungan 18": h["gabungan"], "S4 Sensitivitas per K": h["sensitivitas"],
              "Profil klaster final": P.profil_ringkas(b, nomor(label_final(h))),
              "Skala usaha per klaster": skala, "Label klaster": lab}
    sw = P.sebaran_wilayah(b, nomor(label_final(h)))
    if sw is not None:
        sheets["Sebaran wilayah"] = sw.rename(columns={k: f"Klaster {k} · {info[k]['nama']}" for k in info}).reset_index()
    if s is not None:
        sheets["S4 Stabilitas ARI"] = s["tabel"]
        sheets["S4 ARI per run"] = s["per_seed"]
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        for nama, df in sheets.items():
            df.to_excel(xw, sheet_name=nama[:31], index=False)
    return buf.getvalue()


# ------------------------------------------------------------------ menjalankan tahap dari antarmuka
def jalankan_tahap2_ui(kunci_tombol):
    """Tombol + progress bar untuk uji stabilitas ARI (N = 30 run)."""
    a = aktif()
    if a is None or a.get("h1") is None:
        return
    if st.button(f"Jalankan Tahap 2 · Uji stabilitas ARI (N = {P.N_RUN} run)", type="primary", icon=":material/play_arrow:",
                 key=kunci_tombol):
        bar = st.progress(0.0, text="Memulai uji stabilitas…")
        log = a.setdefault("log", [])
        log[:] = [e for e in log if e["tahap"] == 1]
        try:
            a["h2"] = P.jalankan_tahap2(a["h1"], progres=pelapor(bar, log, 2))
        except Exception as e:
            st.error(f"Uji stabilitas gagal: {e}", icon=":material/error:")
        else:
            a.pop("dari_disk", None)
            simpan_ke_disk(st.session_state.get("kunci"), a)
            st.rerun()


def pelapor(bar, log, tahap):
    """Fungsi progres untuk pipeline: memperbarui progress bar dan mencatat log proses (waktu, langkah)."""
    def f(frac, teks):
        bar.progress(min(max(frac, 0.0), 1.0), text=teks)
        log.append({"t": time.time(), "teks": teks, "tahap": tahap})
    return f


def _tahap_log(teks):
    for awal, badge, nama in [("Praproses", "PRAPROSES", "Praproses data"), ("Menghitung matriks", "PRAPROSES", "Matriks jarak Gower"),
                              ("Skenario 1", "SKENARIO_1", "Base clustering 2 versi × 9 K × 3 algoritma"),
                              ("Proyeksi MDS", "MDS", "Proyeksi MDS untuk DBI dan CHI"),
                              ("Skenario 2", "MV", "Majority Voting K = 2–10"), ("Skenario 3", "EAC", "EAC K = 2–10"),
                              ("Skenario 4", "KOMPOSIT", "Composite ranking dan analisis sensitivitas"),
                              ("Uji stabilitas · base", "ARI", f"Base clustering {P.N_RUN} run pada K optimal"),
                              ("Menghitung ARI", "ARI", "ARI antar-pasangan run"),
                              ("Tahap 1 selesai", "SELESAI", "Tahap 1 selesai"), ("Uji stabilitas selesai", "SELESAI", "Tahap 2 selesai")]:
        if teks.startswith(awal):
            return badge, nama
    return "INFO", teks


def ringkas_log(log):
    """Gabungkan catatan progres per langkah: jam mulai, badge, nama langkah, durasi."""
    rows = []
    for e in log:
        badge, nama = _tahap_log(e["teks"])
        if rows and rows[-1]["nama"] == nama:
            continue
        rows.append({"t": e["t"], "badge": badge, "nama": nama, "tahap": e["tahap"]})
    out = []
    for i, r in enumerate(rows):
        nxt = rows[i + 1]["t"] if i + 1 < len(rows) and rows[i + 1]["tahap"] == r["tahap"] else None
        dur = "" if r["badge"] == "SELESAI" or nxt is None else f"{nxt - r['t']:.1f} dtk"
        out.append({"jam": datetime.fromtimestamp(r["t"]).strftime("%H:%M:%S"), "badge": r["badge"], "teks": r["nama"], "durasi": dur})
    return out[::-1]


def chips_status():
    a = aktif()
    if a is None:
        return [chip("○ Belum ada data", "tunggu")]
    h, s = a.get("h1"), a.get("h2")
    c = [chip(f"▤ {a['nama'][:28]}")]
    c.append(chip("✓ Tahap 1", "ok") if h is not None else chip("○ Tahap 1", "tunggu"))
    c.append(chip("✓ Tahap 2 · ARI", "ok") if s is not None else chip("○ Tahap 2 · ARI", "tunggu"))
    return c


def sidebar_status():
    with st.sidebar:
        a = aktif()
        if a is None:
            st.markdown('<div class="status"><div class="nm">Belum ada data</div>Unggah berkas di menu Unggah &amp; Jalankan.</div>',
                        unsafe_allow_html=True)
            return
        h, s = a.get("h1"), a.get("h2")
        ok, tg = '<span class="dot" style="background:#16A34A"></span>', '<span class="dot" style="background:#F59E0B"></span>'
        baris = [f'<div class="row"><span>{ok if h is not None else tg}Tahap 1</span><b>'
                 f'{"selesai" if h is not None else "belum"}</b></div>',
                 f'<div class="row"><span>{ok if s is not None else tg}Tahap 2 · ARI</span><b>'
                 f'{"selesai" if s is not None else "belum"}</b></div>']
        if h is not None:
            baris.insert(0, f'<div class="row"><span>UMKM</span><b>{angka(h["info"]["n_bersih"])}</b></div>')
            baris.append(f'<div class="row"><span>Terpilih</span><b>{h["pemenang"].replace("Majority Voting", "MV")} · K = {h["K_FINAL"]}</b></div>')
        from html import escape
        st.markdown(f'<div class="status"><div class="nm">{escape(a["nama"])}</div>{"".join(baris)}</div>', unsafe_allow_html=True)

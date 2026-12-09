"""Alur penelitian lengkap (dipindahkan dari notebook versi composite ranking), dijalankan langsung dari data unggahan.

Tahap 1  jalankan_tahap1(raw)   : praproses -> Skenario 1 (versi data) -> Skenario 2 (MV) -> Skenario 3 (EAC)
                                   -> Skenario 4 (composite ranking / mean rank pada K optimal + analisis sensitivitas peringkat gabungan 18 hasil)
Tahap 2  jalankan_tahap2(h1)    : uji stabilitas ARI (N = 30 run) pada K optimal MV dan K optimal EAC

Seluruh fungsi, parameter, dan seed sama dengan notebook, sehingga data 2.000 baris menghasilkan angka yang sama
dengan laporan dan proposal."""
import re
import time
from itertools import combinations

import numpy as np
import pandas as pd
import gower
import kmedoids
from kmodes.kprototypes import KPrototypes
from scipy.optimize import linear_sum_assignment
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.metrics import silhouette_score, davies_bouldin_score, calinski_harabasz_score, adjusted_rand_score

# ------------------------------------------------------------------ parameter (sama dengan notebook)
RANDOM_STATE = 42
K_MIN, K_MAX = 2, 10
KS = list(range(K_MIN, K_MAX + 1))
TAHUN_REFERENSI = 2026
N_RUN = 30
# A = Min-Max saja | C = log1p lalu Min-Max ("tanpa normalisasi" = perlakuan tanpa langkah Min-Max terakhir)
SELECTOR = {"LAMA_USAHA": "A", "JUMLAH_TENAGA_KERJA": "A", "OMSET": "C", "BIAYA_PRODUKSI": "C",
            "GAJI_KARYAWAN": "C", "SERTIFIKASI_JUMLAH": "A"}
NUMERIK = list(SELECTOR)
BINER = ["PEMASARAN_ONLINE", "KESULITAN_USAHA", "NIB_STATUS"]
ALGO = ["K-Means", "K-Prototypes", "K-Medoids"]
METODE = ["Majority Voting", "EAC"]
VERSI = ["Dengan Normalisasi", "Tanpa Normalisasi"]
LABEL = {"LAMA_USAHA": "Lama Usaha (tahun)", "JUMLAH_TENAGA_KERJA": "Jumlah Tenaga Kerja", "OMSET": "Omset Tahunan (Rp)",
         "BIAYA_PRODUKSI": "Biaya Produksi (Rp)", "GAJI_KARYAWAN": "Gaji Karyawan (Rp)", "SERTIFIKASI_JUMLAH": "Sertifikasi (0-5)",
         "PEMASARAN_ONLINE": "Pemasaran Online", "KESULITAN_USAHA": "Kesulitan Usaha", "NIB_STATUS": "NIB"}
KOLOM_WAJIB = ["ID_BINAAN", "TAHUN_MULAI_USAHA", "JENIS_LAPANGAN_USAHA", "SERTIFIKASI", "JUMLAH_TENAGA_KERJA",
               "OMSET", "BIAYA_PRODUKSI", "GAJI_KARYAWAN", "PEMASARAN_ONLINE", "KESULITAN_USAHA", "NIB"]
KOLOM_OPSIONAL = ["IDENTITAS_UMKM", "NAMA_USAHA", "KAB_KOTA"]          # boleh ada, boleh tidak (tidak dipakai dalam pemodelan)
KOLOM_ANGKA = ["TAHUN_MULAI_USAHA", "JUMLAH_TENAGA_KERJA", "OMSET", "BIAYA_PRODUKSI", "GAJI_KARYAWAN"]
# Skala usaha menurut PP No. 7 Tahun 2021 (kriteria hasil penjualan tahunan); OMSET diperlakukan sebagai omset tahunan
KRITERIA_SKALA = [("Usaha Mikro", 2e9), ("Usaha Kecil", 15e9), ("Usaha Menengah", 50e9)]
SKALA_URUT = [n for n, _ in KRITERIA_SKALA] + ["Usaha Besar"]
CIRI = {"Formal": "mayoritas anggota memiliki NIB (≥ 50%)",
        "Konvensional": "mayoritas anggota belum memasarkan secara online",
        "Lancar": "mayoritas anggota tidak mengalami kesulitan usaha",
        "Digital": "mayoritas memasarkan online, belum ber-NIB, dan mengalami kesulitan usaha"}
INDEKS = [("SC", False), ("DBI", True), ("CHI", False)]      # (indeks, urutan naik?) SC & CHI tinggi lebih baik, DBI rendah


# ------------------------------------------------------------------ membaca dan memeriksa berkas
def baca_berkas(file_obj, nama):
    if nama.lower().endswith(".csv"):
        raw = pd.read_csv(file_obj, dtype=object)
    else:
        raw = pd.read_excel(file_obj, dtype=object)
    raw.columns = [str(c).strip() for c in raw.columns]
    for c in raw.columns:
        raw[c] = raw[c].map(lambda v: v.strip() if isinstance(v, str) else v)
    return raw


def cek_format(raw):
    """Daftar (tingkat, pesan). tingkat 'galat' menghentikan proses, 'peringatan' hanya diberitahukan."""
    out = []
    kurang = [c for c in KOLOM_WAJIB if c not in raw.columns]
    if kurang:
        return [("galat", "Kolom wajib tidak ditemukan: " + ", ".join(kurang))]
    if "IDENTITAS_UMKM" in raw.columns:
        g = raw.groupby("ID_BINAAN")["IDENTITAS_UMKM"].nunique()
        h = raw.groupby("IDENTITAS_UMKM")["ID_BINAAN"].nunique()
        if (g > 1).any() or (h > 1).any():
            out.append(("peringatan", "IDENTITAS_UMKM tidak berpasangan satu-satu dengan ID_BINAAN; periksa kembali kode identitas."))
    for c in KOLOM_ANGKA:
        n = int((pd.to_numeric(raw[c], errors="coerce").isna() & raw[c].notna()).sum())
        if n:
            out.append(("peringatan", f"{c}: {n} nilai bukan angka, akan diperlakukan sebagai missing lalu diimputasi median."))
    bad = set(raw["KESULITAN_USAHA"].dropna().astype(str).unique()) - {"YA", "TIDAK"}
    if bad:
        out.append(("galat", f"KESULITAN_USAHA hanya boleh YA/TIDAK (ditemukan: {', '.join(sorted(bad))[:80]})"))
    bad = set(raw["PEMASARAN_ONLINE"].dropna().astype(str).unique()) - {"YA", "TIDAK", "-"}
    if bad:
        out.append(("galat", f"PEMASARAN_ONLINE hanya boleh YA/TIDAK/- (ditemukan: {', '.join(sorted(bad))[:80]})"))
    if raw.drop_duplicates().shape[0] < 100:
        out.append(("galat", "Data terlalu sedikit (kurang dari 100 UMKM unik) untuk K = 2-10 dan uji stabilitas."))
    return out


# ------------------------------------------------------------------ praproses (Bagian 1-8 notebook)
def _batas_iqr(s):
    q1, q3 = s.quantile(.25), s.quantile(.75)
    iqr = q3 - q1
    return q1 - 1.5 * iqr, q3 + 1.5 * iqr


def _n_outlier(s):
    lo, up = _batas_iqr(s)
    return int(((s < lo) | (s > up)).sum())


def skala_usaha(omset):
    """Kategori skala usaha dari omset tahunan (PP No. 7 Tahun 2021)."""
    for nama, batas in KRITERIA_SKALA:
        if omset <= batas:
            return nama
    return "Usaha Besar"


def skala_data(bersih):
    """Kolom SKALA_USAHA; dihitung ulang bila hasil tersimpan berasal dari versi sebelum v9."""
    return bersih["SKALA_USAHA"] if "SKALA_USAHA" in bersih.columns else bersih.OMSET.map(skala_usaha)


def ciri_khas(g):
    """Satu ciri khas klaster, diperiksa berurutan: Formal -> Konvensional -> Lancar -> Digital."""
    if g.NIB_STATUS_BIN.mean() >= .5:
        return "Formal"
    if g.PEMASARAN_ONLINE_BIN.mean() < .5:
        return "Konvensional"
    if g.KESULITAN_USAHA_BIN.mean() < .5:
        return "Lancar"
    return "Digital"


def nama_wilayah(v):
    """Rapikan isian KAB_KOTA: buang kode wilayah di depan ("[07] MALANG" -> "MALANG"); kosong/"-" -> "TIDAK DIKETAHUI"."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "TIDAK DIKETAHUI"
    t = " ".join(re.sub(r"^\s*\[[^\]]*\]\s*", "", str(v)).split()).upper()
    return t if t not in ("", "-", "NAN") else "TIDAK DIKETAHUI"


def sebaran_wilayah(bersih, nomor):
    """Tabulasi silang kabupaten/kota x klaster (jumlah UMKM), urut dari total terbanyak. Hanya untuk profiling."""
    if "KAB_KOTA" not in bersih.columns:
        return None
    ct = pd.crosstab(bersih["KAB_KOTA"].values, np.asarray(nomor).astype(int))
    ct.columns = [int(k) for k in ct.columns]
    ct["Total"] = ct.sum(axis=1)
    ct = ct.sort_values("Total", ascending=False, kind="mergesort")
    ct.index.name = "Kabupaten/Kota"
    return ct


def info_profil(bersih, nomor):
    """Per nomor klaster: nama profil (Usaha + skala dominan + ciri khas), skala dominan, kemurnian skala, ciri khas."""
    b = bersih.assign(_K=np.asarray(nomor).astype(int), _S=skala_data(bersih).values)
    out = {}
    for k, g in b.groupby("_K"):
        vc = g._S.value_counts()
        ciri = ciri_khas(g)
        out[int(k)] = {"nama": f"{vc.index[0]} {ciri}", "skala": vc.index[0], "kemurnian": vc.iloc[0] / len(g) * 100,
                       "ciri": ciri, "n": len(g)}
    nama = pd.Series({k: v["nama"] for k, v in out.items()})
    for k in nama[nama.duplicated(keep=False)].index:       # nama kembar diberi nomor klaster
        out[k]["nama"] = f"{out[k]['nama']} ({k})"
    return out


def praproses(raw):
    h = {}
    raw = raw.copy()
    h["audit_kolom"] = pd.DataFrame({
        "Kolom": raw.columns,
        "Contoh nilai": [", ".join(map(str, raw[c].dropna().unique()[:3]))[:60] for c in raw.columns],
        "Jumlah unik": [raw[c].nunique() for c in raw.columns],
        "Simbol '-'": [int((raw[c].astype(str) == "-").sum()) for c in raw.columns],
        "Nilai kosong": [int(raw[c].isna().sum()) for c in raw.columns],
        "Bernilai 0": [int((pd.to_numeric(raw[c], errors="coerce") == 0).sum()) for c in raw.columns]})

    # hapus duplikat persis
    n_awal = len(raw)
    n_dup = int(raw.duplicated(keep="first").sum())
    df = raw.drop_duplicates(keep="first").reset_index(drop=True)

    d = pd.DataFrame({"ID_BINAAN": pd.to_numeric(df.ID_BINAAN, errors="coerce")})
    for c in KOLOM_OPSIONAL:                      # ikut dibawa bila ada di berkas (tidak dipakai dalam pemodelan)
        if c in df.columns:
            d[c] = df[c]
    if "KAB_KOTA" in d.columns:                   # "[07] MALANG" dan "[7] MALANG" -> "MALANG"
        d["KAB_KOTA"] = d.KAB_KOTA.map(nama_wilayah)
    d["JENIS_LAPANGAN_USAHA"] = df.JENIS_LAPANGAN_USAHA
    if d.ID_BINAAN.notna().all():
        d["ID_BINAAN"] = d.ID_BINAAN.astype(int)
    for c in KOLOM_ANGKA:
        d[c] = pd.to_numeric(df[c], errors="coerce")
    d.loc[d.TAHUN_MULAI_USAHA == 0, "TAHUN_MULAI_USAHA"] = np.nan          # tahun 0 = missing

    def hitung_sertifikasi(teks):
        teks = str(teks).strip()
        return 0 if teks in ("-", "", "nan") else len([x for x in teks.split(",") if x.strip()])

    def status_nib(nib):
        nib = str(nib).strip()
        return "TIDAK" if (nib == "-" or set(nib) == {"0"}) else "YA"

    d["SERTIFIKASI_JUMLAH"] = df.SERTIFIKASI.map(hitung_sertifikasi).astype(int)
    d["NIB_STATUS"] = df.NIB.map(status_nib)
    d["PEMASARAN_ONLINE"] = df.PEMASARAN_ONLINE.replace("-", np.nan)
    d["KESULITAN_USAHA"] = df.KESULITAN_USAHA

    var_awal = ["TAHUN_MULAI_USAHA", "JUMLAH_TENAGA_KERJA", "OMSET", "BIAYA_PRODUKSI", "GAJI_KARYAWAN",
                "SERTIFIKASI_JUMLAH", "PEMASARAN_ONLINE", "KESULITAN_USAHA", "NIB_STATUS"]
    h["missing_value"] = pd.DataFrame({"Variabel": var_awal, "Jumlah missing": d[var_awal].isna().sum().values,
                                       "% missing": (d[var_awal].isna().mean() * 100).round(2).values})
    log = []
    for c in var_awal:
        n_miss = int(d[c].isna().sum())
        if n_miss == 0:
            continue
        if pd.api.types.is_numeric_dtype(d[c]):
            metode, nilai = "median", d[c].median()
        else:
            metode, nilai = "modus", d[c].mode().iloc[0]
        d[c] = d[c].fillna(nilai)
        log.append({"Variabel": c, "Metode": metode, "Nilai imputasi": str(nilai), "Jumlah diimputasi": n_miss})
    h["log_imputasi"] = pd.DataFrame(log, columns=["Variabel", "Metode", "Nilai imputasi", "Jumlah diimputasi"])

    d["LAMA_USAHA"] = TAHUN_REFERENSI - d.TAHUN_MULAI_USAHA
    for c in BINER:
        d[c + "_BIN"] = d[c].map({"YA": 1, "TIDAK": 0}).astype(int)
    d["SKALA_USAHA"] = d.OMSET.map(skala_usaha)                 # hanya untuk interpretasi, tidak dipakai dalam pemodelan
    bersih = d[["ID_BINAAN"] + [c for c in KOLOM_OPSIONAL if c in d.columns] + ["JENIS_LAPANGAN_USAHA", "TAHUN_MULAI_USAHA"] + NUMERIK + BINER +
               [c + "_BIN" for c in BINER] + ["SKALA_USAHA"]].copy()
    h["data_bersih"] = bersih

    rows = []
    for c in NUMERIK:
        s = bersih[c].astype(float)
        lo, up = _batas_iqr(s)
        rows.append({"Variabel": LABEL[c], "Min": s.min(), "Max": s.max(), "Range": s.max() - s.min(), "Mean": s.mean(),
                     "Median": s.median(), "Std": s.std(), "Skewness": s.skew(), "Q1": s.quantile(.25), "Q3": s.quantile(.75),
                     "Batas bawah": lo, "Batas atas": up, "Outlier (n)": _n_outlier(s), "Outlier (%)": _n_outlier(s) / len(s) * 100})
    h["statistik_numerik"] = pd.DataFrame(rows)

    proc, norm, par = {}, {}, []
    for c in NUMERIK:
        asli = bersih[c].astype(float)
        p = np.log1p(asli) if SELECTOR[c] == "C" else asli
        proc[c] = p
        norm[c] = (p - p.min()) / (p.max() - p.min())
        par.append({"Variabel": LABEL[c], "Kode": SELECTOR[c],
                    "Perlakuan": "Log1p + Min-Max" if SELECTOR[c] == "C" else "Min-Max saja",
                    "Min setelah perlakuan": float(p.min()), "Max setelah perlakuan": float(p.max())})
    h["perlakuan_variabel"] = pd.DataFrame(par)
    b = bersih[[c + "_BIN" for c in BINER]].astype(float)
    b.columns = BINER
    dengan = pd.concat([pd.DataFrame(norm), b], axis=1)
    tanpa = pd.concat([pd.DataFrame(proc), b], axis=1)
    dengan.index = tanpa.index = bersih.ID_BINAAN.values
    h["DATA_DENGAN"], h["DATA_TANPA"] = dengan, tanpa
    h["info"] = {"n_awal": n_awal, "n_kolom": raw.shape[1], "n_duplikat": n_dup, "n_bersih": len(bersih)}
    return h


# ------------------------------------------------------------------ jarak, base clustering, evaluasi
def matriks_gower(data):
    g = data.copy()
    for c in BINER:
        g[c] = np.where(g[c] == 1, "YA", "TIDAK").astype(object)
    D = gower.gower_matrix(g, cat_features=[False] * 6 + [True] * 3).astype(float)
    np.fill_diagonal(D, 0.0)
    return (D + D.T) / 2


def base_clustering(data, D, K, seed=RANDOM_STATE):
    Xk = data.to_numpy(float)
    Xp = np.hstack([data[NUMERIK].to_numpy(float), np.where(data[BINER].to_numpy() == 1, "YA", "TIDAK")])
    km = KMeans(K, n_init=10, random_state=seed).fit(Xk).labels_
    kp = None
    for init in ("Huang", "Cao", "random"):
        try:
            kp = KPrototypes(n_clusters=K, init=init, n_init=5, random_state=seed, verbose=0).fit_predict(Xp, categorical=[6, 7, 8])
            break
        except ValueError:
            continue
    if kp is None:
        raise ValueError(f"K-Prototypes gagal diinisialisasi untuk K = {K}")
    kd = np.asarray(kmedoids.pam(D, K, random_state=seed).labels)
    return {"K-Means": np.asarray(km).astype(int), "K-Prototypes": np.asarray(kp).astype(int), "K-Medoids": kd.astype(int)}


def classical_mds(D, n_komponen=10):
    n = D.shape[0]
    J = np.eye(n) - np.ones((n, n)) / n
    B = -0.5 * J @ (D ** 2) @ J
    nilai, vektor = np.linalg.eigh(B)
    idx = np.argsort(nilai)[::-1][:n_komponen]
    return vektor[:, idx] * np.sqrt(np.clip(nilai[idx], 0, None))


def evaluasi(D, EMB, lab):
    return {"SC": silhouette_score(D, lab, metric="precomputed"), "DBI": davies_bouldin_score(EMB, lab),
            "CHI": calinski_harabasz_score(EMB, lab)}


# ------------------------------------------------------------------ fungsi konsensus
def pilih_acuan(parts):
    """Partisi acuan MV = base partition dengan ARI rata-rata tertinggi terhadap dua lainnya."""
    skor = {a: np.mean([adjusted_rand_score(parts[a], parts[b]) for b in ALGO if b != a]) for a in ALGO}
    return max(ALGO, key=lambda a: (round(skor[a], 12), -ALGO.index(a))), skor


def selaraskan(acuan, target, K):
    """Hungarian Algorithm: petakan label target ke label acuan dengan tumpang tindih terbesar."""
    C = np.zeros((K, K), int)
    for i in range(K):
        for j in range(K):
            C[i, j] = np.sum((acuan == i) & (target == j))
    r, c = linear_sum_assignment(-C)
    peta = {cc: rr for rr, cc in zip(r, c)}
    return np.array([peta[t] for t in target])


def konsensus_mv(parts, K, nama_acuan):
    """Majority Voting tanpa bobot; bila ketiga suara berbeda dipakai label partisi acuan."""
    acuan = parts[nama_acuan]
    M = np.vstack([acuan] + [selaraskan(acuan, parts[a], K) for a in ALGO if a != nama_acuan])
    hasil = np.empty(M.shape[1], int)
    for i in range(M.shape[1]):
        cnt = np.bincount(M[:, i], minlength=K)
        hasil[i] = acuan[i] if cnt.max() == 1 else int(np.argmax(cnt))
    return hasil


def konsensus_eac(parts, K):
    """EAC: co-association (rata-rata 3 partisi) -> jarak 1 - C -> AHC average linkage -> K klaster."""
    n = len(parts[ALGO[0]])
    Cm = np.zeros((n, n), np.float32)
    for a in ALGO:
        Cm += (parts[a][:, None] == parts[a][None, :]).astype(np.float32)
    Cm /= len(ALGO)
    Dj = 1 - Cm
    np.fill_diagonal(Dj, 0.0)
    Dj = (Dj + Dj.T) / 2
    return AgglomerativeClustering(n_clusters=K, metric="precomputed", linkage="average").fit_predict(Dj), Cm


# ------------------------------------------------------------------ composite ranking (mean rank)
def tambah_peringkat(t):
    """Peringkat tiap indeks (seri -> peringkat sama/min), jumlah peringkat, dan rata-rata peringkat (mean rank)."""
    t = t.copy()
    for m, naik in INDEKS:
        t[f"R_{m}"] = t[m].rank(ascending=naik, method="min")
    t["Jumlah_Peringkat"] = t.R_SC + t.R_DBI + t.R_CHI
    t["Mean_Rank"] = t.Jumlah_Peringkat / 3
    return t


def peringkat_k(eval_per_k):
    """Peringkat K = 2-10 pada satu metode; urut mean rank terkecil, seri -> SC tertinggi."""
    t = tambah_peringkat(eval_per_k[["K", "SC", "DBI", "CHI"]])
    t = t.sort_values(["Mean_Rank", "SC"], ascending=[True, False]).reset_index(drop=True)
    t.insert(0, "Urutan", range(1, len(t) + 1))
    return t


def peringkat_gabungan(eval_mv, eval_eac):
    """Analisis sensitivitas: 18 hasil (MV dan EAC pada K = 2-10) diperingkat bersama per indeks (seri -> peringkat sama/min),
    Skor = jumlah peringkat, Rerata = Skor / 3. Urut rerata terkecil; seri -> SC tertinggi."""
    t = pd.concat([eval_mv[["K", "SC", "DBI", "CHI"]].assign(Skema="MV"),
                   eval_eac[["K", "SC", "DBI", "CHI"]].assign(Skema="EAC")], ignore_index=True)
    t = tambah_peringkat(t).rename(columns={"Jumlah_Peringkat": "Skor", "Mean_Rank": "Rerata"})
    t = t.sort_values(["Rerata", "SC"], ascending=[True, False], kind="mergesort").reset_index(drop=True)
    t.insert(0, "Urutan", range(1, len(t) + 1))
    for c in ["R_SC", "R_DBI", "R_CHI", "Skor"]:
        t[c] = t[c].astype(int)
    return t[["Urutan", "Skema", "K", "SC", "DBI", "CHI", "R_SC", "R_DBI", "R_CHI", "Skor", "Rerata"]]


def komposit_berdua(a, b):
    """MV vs EAC: peringkat 1/2 per indeks lalu mean rank."""
    t = pd.DataFrame([a[["SC", "DBI", "CHI"]], b[["SC", "DBI", "CHI"]]], index=METODE).astype(float)
    return tambah_peringkat(t)


# ------------------------------------------------------------------ TAHAP 1
def jalankan_tahap1(raw, progres=None):
    lapor = progres or (lambda f, t: None)
    t0 = time.time()
    lapor(0.01, "Praproses data: hapus duplikat, encoding, imputasi, transformasi, normalisasi")
    h = praproses(raw)
    dengan, tanpa = h["DATA_DENGAN"], h["DATA_TANPA"]
    lapor(0.04, "Menghitung matriks jarak Gower")
    D = matriks_gower(dengan)                      # Gower menormalisasi rentang -> sama untuk kedua versi

    # ---------------- Skenario 1: base clustering pada dua versi data
    hasil, partisi = [], {}
    total, i = 2 * len(KS), 0
    for versi, data in [("Dengan Normalisasi", dengan), ("Tanpa Normalisasi", tanpa)]:
        for K in KS:
            i += 1
            lapor(0.05 + 0.80 * (i - 1) / total, f"Skenario 1 · base clustering {versi.lower()}, K = {K} ({i}/{total})")
            for a, lab in base_clustering(data, D, K).items():
                partisi[(versi, a, K)] = lab
                hasil.append({"Versi_Data": versi, "Algoritma": a, "K": K, "SC": silhouette_score(D, lab, metric="precomputed")})
    base_sc = pd.DataFrame(hasil)
    sc_algo = base_sc.pivot_table(index="Algoritma", columns="Versi_Data", values="SC", aggfunc="mean")[VERSI].loc[
        ["K-Means", "K-Medoids", "K-Prototypes"]].reset_index()
    sc_k = base_sc.pivot_table(index="K", columns="Versi_Data", values="SC", aggfunc="mean")[VERSI].reset_index()
    ringkas = base_sc.groupby("Versi_Data").SC.agg(SC_rata_rata="mean", SC_maksimum="max", Jumlah_partisi="count").loc[VERSI]
    versi_pemenang = ringkas.SC_rata_rata.idxmax()
    h.update(base_sc=base_sc, sc_algo=sc_algo, sc_k=sc_k, s1_ringkas=ringkas.reset_index(), versi_pemenang=versi_pemenang)

    DATA = dengan if versi_pemenang == "Dengan Normalisasi" else tanpa
    BASE = {K: {a: partisi[(versi_pemenang, a, K)] for a in ALGO} for K in KS}
    lapor(0.86, "Proyeksi MDS (untuk DBI dan CHI)")
    EMB = classical_mds(D, 10)

    # ---------------- Skenario 2: Majority Voting
    lapor(0.89, "Skenario 2 · Majority Voting (Hungarian + voting) untuk K = 2-10")
    acuan_rows, ACUAN, LABEL_MV, rows = [], {}, {}, []
    for K in KS:
        nama, skor = pilih_acuan(BASE[K])
        ACUAN[K] = nama
        acuan_rows.append({"K": K, "Acuan terpilih": nama, **{f"ARI rata-rata {a}": skor[a] for a in ALGO}})
        lab = konsensus_mv(BASE[K], K, nama)
        LABEL_MV[K] = lab
        rows.append({"K": K, "Klaster aktif": len(np.unique(lab)), "Klaster terkecil (n)": int(np.bincount(lab).min()),
                     **evaluasi(D, EMB, lab)})
    eval_mv = pd.DataFrame(rows)
    rank_mv = peringkat_k(eval_mv)
    K_MV = int(rank_mv.iloc[0].K)

    # ---------------- Skenario 3: EAC
    lapor(0.93, "Skenario 3 · EAC (co-association + AHC average linkage) untuk K = 2-10")
    LABEL_EAC, rows, CO = {}, [], {}
    for K in KS:
        lab, Cm = konsensus_eac(BASE[K], K)
        LABEL_EAC[K] = lab
        rows.append({"K": K, "Klaster aktif": len(np.unique(lab)), "Klaster terkecil (n)": int(np.bincount(lab).min()),
                     "Pasangan selalu bersama (%)": float((Cm == 1).mean() * 100), **evaluasi(D, EMB, lab)})
    eval_eac = pd.DataFrame(rows)
    rank_eac = peringkat_k(eval_eac)
    K_EAC = int(rank_eac.iloc[0].K)

    # ---------------- Skenario 4: composite ranking pada K optimal masing-masing
    lapor(0.97, "Skenario 4 · composite ranking MV vs EAC dan analisis sensitivitas")
    mv_best = eval_mv.set_index("K").loc[K_MV]
    eac_best = eval_eac.set_index("K").loc[K_EAC]
    komposit = komposit_berdua(mv_best, eac_best)
    komposit.insert(0, "K optimal", [K_MV, K_EAC])
    r_mv, r_eac = komposit.Mean_Rank
    seri = bool(r_mv == r_eac)
    if seri:
        pemenang = "Majority Voting" if mv_best.SC >= eac_best.SC else "EAC"
    else:
        pemenang = "Majority Voting" if r_mv < r_eac else "EAC"
    K_FINAL = K_MV if pemenang == "Majority Voting" else K_EAC

    gabungan = peringkat_gabungan(eval_mv, eval_eac)
    g = gabungan.set_index(["Skema", "K"])
    sens = []
    for K in KS:
        a_, b_ = g.loc[("MV", K), "Rerata"], g.loc[("EAC", K), "Rerata"]
        identik = adjusted_rand_score(LABEL_MV[K], LABEL_EAC[K]) == 1.0
        sens.append({"K": K, "Rerata MV": a_, "Rerata EAC": b_,
                     "Urutan MV": int(g.loc[("MV", K), "Urutan"]), "Urutan EAC": int(g.loc[("EAC", K), "Urutan"]),
                     "ARI MV vs EAC": adjusted_rand_score(LABEL_MV[K], LABEL_EAC[K]),
                     "Lebih baik": "identik" if identik else "seri" if a_ == b_ else ("Majority Voting" if a_ < b_ else "EAC")})
    sensitivitas = pd.DataFrame(sens)

    E2 = classical_mds(D, 2)
    h.update(D=D, BASE=BASE, ACUAN=ACUAN, acuan_mv=pd.DataFrame(acuan_rows), LABEL_MV=LABEL_MV, LABEL_EAC=LABEL_EAC,
             eval_mv=eval_mv, eval_eac=eval_eac, rank_mv=rank_mv, rank_eac=rank_eac, K_MV=K_MV, K_EAC=K_EAC,
             komposit=komposit.reset_index().rename(columns={"index": "Metode"}), seri=seri, pemenang=pemenang,
             K_FINAL=K_FINAL, sensitivitas=sensitivitas, gabungan=gabungan, MDS2=E2, DATA=DATA)
    h["info"].update(durasi_tahap1=time.time() - t0)
    lapor(1.0, "Tahap 1 selesai")
    return h


# ------------------------------------------------------------------ TAHAP 2: uji stabilitas ARI
def jalankan_tahap2(h, progres=None):
    lapor = progres or (lambda f, t: None)
    t0 = time.time()
    DATA, D = h["DATA"], h["D"]
    target = [("Majority Voting", h["K_MV"]), ("EAC", h["K_EAC"])]
    Ks = sorted({k for _, k in target})
    cache = {K: {} for K in Ks}                     # partisi dasar per (K, seed); dipakai bersama bila K_MV = K_EAC
    total, i = len(Ks) * N_RUN, 0
    for K in Ks:
        for seed in range(N_RUN):
            i += 1
            lapor((i - 1) / total, f"Uji stabilitas · base clustering K = {K}, run {seed + 1} dari {N_RUN} ({i}/{total})")
            cache[K][seed] = base_clustering(DATA, D, K, seed=seed)
    lapor(0.98, "Menghitung ARI antar-pasangan run")
    rows, per_seed, pasangan = [], {}, {}
    for metode, K in target:
        hasil = []
        for seed in range(N_RUN):
            parts = cache[K][seed]
            if metode == "Majority Voting":
                hasil.append(konsensus_mv(parts, K, pilih_acuan(parts)[0]))
            else:
                hasil.append(konsensus_eac(parts, K)[0])
        ari = [adjusted_rand_score(hasil[a], hasil[b]) for a, b in combinations(range(N_RUN), 2)]
        utama = h["LABEL_MV"][K] if metode == "Majority Voting" else h["LABEL_EAC"][K]
        per_seed[metode] = [adjusted_rand_score(utama, x) for x in hasil]
        pasangan[metode] = ari
        rows.append({"Metode": metode, "K": K, "Jumlah run (N)": N_RUN, "Jumlah pasangan (P)": len(ari),
                     "ARI rata-rata (skor stabilitas)": float(np.mean(ari)), "ARI terkecil": float(np.min(ari)),
                     "ARI terbesar": float(np.max(ari))})
    stab = {"tabel": pd.DataFrame(rows),
            "per_seed": pd.DataFrame({"Run (seed)": list(range(N_RUN)),
                                      **{f"ARI vs hasil utama · {m}": per_seed[m] for m, _ in target}}),
            "pasangan": pasangan, "durasi": time.time() - t0}
    lapor(1.0, "Uji stabilitas selesai")
    return stab


# ------------------------------------------------------------------ profil klaster (Bagian 15.4 notebook)
def profil_ringkas(bersih, nomor):
    b = bersih.assign(KLASTER=np.asarray(nomor))
    info = info_profil(bersih, nomor)
    rows = []
    for k, g in b.groupby("KLASTER"):
        rows.append({"Klaster": int(k), "Nama profil": info[int(k)]["nama"],
                     "Jumlah UMKM": len(g), "Persentase (%)": len(g) / len(b) * 100,
                     "Skala dominan": info[int(k)]["skala"], "Kemurnian skala (%)": info[int(k)]["kemurnian"],
                     "Tenaga kerja (median)": g.JUMLAH_TENAGA_KERJA.median(),
                     "Omset tahunan (median)": g.OMSET.median(), "Biaya produksi (median)": g.BIAYA_PRODUKSI.median(),
                     "Gaji karyawan (median)": g.GAJI_KARYAWAN.median(), "Lama usaha (median)": g.LAMA_USAHA.median(),
                     "Pemasaran online (modus)": g.PEMASARAN_ONLINE.mode().iloc[0],
                     "Kesulitan usaha (modus)": g.KESULITAN_USAHA.mode().iloc[0],
                     "NIB (modus)": g.NIB_STATUS.mode().iloc[0],
                     "Proporsi punya NIB": g.NIB_STATUS_BIN.mean(),
                     "Proporsi pemasaran online": g.PEMASARAN_ONLINE_BIN.mean(),
                     "Proporsi mengalami kesulitan": g.KESULITAN_USAHA_BIN.mean(),
                     "Sertifikasi (median)": g.SERTIFIKASI_JUMLAH.median(),
                     "Sertifikasi (rata-rata)": g.SERTIFIKASI_JUMLAH.mean(),
                     "Proporsi punya sertifikasi": (g.SERTIFIKASI_JUMLAH > 0).mean(),
                     "Sektor dominan": str(g.JENIS_LAPANGAN_USAHA.mode().iloc[0])})
    return pd.DataFrame(rows)

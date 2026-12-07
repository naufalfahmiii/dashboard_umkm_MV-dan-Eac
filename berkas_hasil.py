"""Format berkas hasil (.umkm) yang aman untuk diunduh lalu dimuat kembali.

Berkas adalah ZIP berisi manifest.json (struktur data) serta tabel Parquet dan array NumPy. Pembacaannya tidak
menjalankan kode apa pun (tanpa pickle; np.load dengan allow_pickle=False), sehingga aman dimuat di server publik.
Tipe yang didukung: dict (kunci str/int), list, tuple, DataFrame, ndarray numerik, skalar Python/NumPy, dan None.
"""
import io
import json
import zipfile

import numpy as np
import pandas as pd

FORMAT = "umkm-hasil"


class BerkasTidakValid(ValueError):
    pass


def kemas(obj, meta):
    """obj -> bytes .umkm. meta: dict kecil (str) yang ikut disimpan di manifest."""
    buf = io.BytesIO()
    hitung = [0]
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        def nama(awal, ext):
            hitung[0] += 1
            return f"{awal}_{hitung[0]:04d}.{ext}"

        def enc(x):
            if x is None:
                return {"t": "n"}
            if isinstance(x, (bool, np.bool_)):
                return {"t": "b", "v": bool(x)}
            if isinstance(x, (int, np.integer)):
                return {"t": "i", "v": int(x)}
            if isinstance(x, (float, np.floating)):
                return {"t": "f", "v": float(x)}
            if isinstance(x, str):
                return {"t": "s", "v": x}
            if isinstance(x, dict):
                isi = []
                for k, v in x.items():
                    if isinstance(k, (bool, np.bool_)) or not isinstance(k, (str, int, np.integer)):
                        raise TypeError(f"kunci dict tidak didukung: {type(k).__name__}")
                    isi.append(["s" if isinstance(k, str) else "i", k if isinstance(k, str) else int(k), enc(v)])
                return {"t": "d", "v": isi}
            if isinstance(x, (list, tuple)):
                return {"t": "l" if isinstance(x, list) else "u", "v": [enc(v) for v in x]}
            if isinstance(x, pd.DataFrame):
                f = nama("tabel", "parquet")
                b = io.BytesIO()
                x.to_parquet(b, index=True)
                z.writestr(f, b.getvalue())
                return {"t": "df", "f": f}
            if isinstance(x, np.ndarray):
                if x.dtype == object:
                    raise TypeError("array bertipe object tidak didukung")
                f = nama("array", "npy")
                b = io.BytesIO()
                np.save(b, x, allow_pickle=False)
                z.writestr(f, b.getvalue())
                return {"t": "a", "f": f}
            raise TypeError(f"tipe tidak didukung: {type(x).__name__}")

        manifest = {"format": FORMAT, "meta": meta, "data": enc(obj)}
        z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False))
    return buf.getvalue()


def buka(isi_bytes):
    """bytes .umkm -> (obj, meta). Melempar BerkasTidakValid bila bukan berkas hasil aplikasi ini."""
    try:
        z = zipfile.ZipFile(io.BytesIO(isi_bytes))
        manifest = json.loads(z.read("manifest.json").decode("utf-8"))
    except Exception as e:
        raise BerkasTidakValid("Berkas bukan berkas hasil (.umkm) dari aplikasi ini.") from e
    if manifest.get("format") != FORMAT:
        raise BerkasTidakValid("Berkas bukan berkas hasil (.umkm) dari aplikasi ini.")

    def dec(n):
        t = n["t"]
        if t == "n":
            return None
        if t in ("b", "i", "f", "s"):
            return n["v"]
        if t == "d":
            return {(k if kt == "s" else int(k)): dec(v) for kt, k, v in n["v"]}
        if t == "l":
            return [dec(v) for v in n["v"]]
        if t == "u":
            return tuple(dec(v) for v in n["v"])
        if t == "df":
            return pd.read_parquet(io.BytesIO(z.read(n["f"])))
        if t == "a":
            return np.load(io.BytesIO(z.read(n["f"])), allow_pickle=False)
        raise BerkasTidakValid(f"Bagian berkas tidak dikenal: {t}")

    try:
        return dec(manifest["data"]), manifest.get("meta", {})
    except BerkasTidakValid:
        raise
    except Exception as e:
        raise BerkasTidakValid("Isi berkas hasil rusak atau tidak lengkap.") from e

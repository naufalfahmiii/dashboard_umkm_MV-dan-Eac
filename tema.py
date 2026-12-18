"""Tampilan dashboard: CSS global, template grafik Plotly, logo institusi, dan komponen HTML kecil.
Gaya: dashboard analitik bersih (sidebar biru muda lembut, konten abu sangat muda, kartu putih bergaris tipis)."""
import base64
import os
from html import escape

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

DIR = os.path.dirname(os.path.abspath(__file__))
FONT = "Jakarta, 'Plus Jakarta Sans', Inter, 'Segoe UI', sans-serif"
INK, MUTED, LINE, PRIMARY = "#111827", "#6B7280", "#E5E7EB", "#2563EB"
HIJAU, MERAH = "#16A34A", "#DC2626"
WARNA_METODE = {"Majority Voting": "#F59E0B", "EAC": "#2563EB"}
# Palet Okabe-Ito (aman untuk buta warna) untuk nomor klaster
WARNA_KLASTER = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9", "#D55E00", "#F0E442", "#000000", "#8C8C8C", "#7A3E9D"]

CSS = """
<style>
:root{--ink:#111827;--ink2:#374151;--muted:#6B7280;--line:#E5E7EB;--card:#FFFFFF;--bg:#F6F7F9;--primary:#2563EB;
--primary-50:#EFF4FF;--primary-100:#DBE7FE;--side:#E8F0FE;--ok:#16A34A;--ok-50:#ECFDF3;--warn:#F59E0B;
--shadow:0 1px 2px rgba(16,24,40,.04),0 1px 3px rgba(16,24,40,.04)}
[data-testid="stHeader"]{background:transparent}
[data-testid="stAppDeployButton"]{display:none}
.block-container,.stMainBlockContainer{padding-top:1.6rem;max-width:1280px}
h1,h2,h3,h4{letter-spacing:-.01em;color:var(--ink)}
h4{font-size:1.02rem!important;font-weight:700!important}
/* ---------- sidebar ---------- */
[data-testid="stSidebar"]{border-right:1px solid #D6E2FA}
[data-testid="stSidebarHeader"]{padding-top:1.1rem;padding-bottom:.4rem;height:auto}
[data-testid="stSidebarLogo"]{height:1.85rem!important;max-height:1.85rem!important;width:auto;object-fit:contain}
[data-testid="stSidebarNav"]{padding-top:.2rem}
[data-testid="stSidebarNavLink"]{border-radius:10px;padding:.42rem .7rem;margin:1px 0}
[data-testid="stSidebarNavLink"] p{font-size:.9rem;font-weight:500;color:#334155}
[data-testid="stSidebarNavLink"]:hover{background:rgba(255,255,255,.65)}
[data-testid="stSidebarNavLink"][aria-current="page"]{background:#FFFFFF;box-shadow:0 1px 2px rgba(30,64,175,.08),0 2px 8px rgba(30,64,175,.08)}
[data-testid="stSidebarNavLink"][aria-current="page"] p{color:#1D4ED8;font-weight:700}
[data-testid="stSidebarNavLink"][aria-current="page"] [data-testid="stIconMaterial"]{color:#1D4ED8!important}
[data-testid="stSidebarNavSeparator"]{display:none}
.brand{margin:.6rem 0 .8rem;padding:.7rem .75rem;border-radius:12px;background:rgba(255,255,255,.55);border:1px solid #D6E2FA}
.brand .t1{font-weight:700;color:var(--ink);font-size:.84rem;line-height:1.25}
.brand .t2{color:var(--muted);font-size:.72rem;margin-top:2px}
.status{padding:.75rem .8rem;border-radius:12px;background:#FFFFFF;border:1px solid #D6E2FA;font-size:.78rem;color:var(--ink2)}
.status .nm{font-weight:700;color:var(--ink);word-break:break-all;margin-bottom:6px;font-size:.8rem}
.status .row{display:flex;justify-content:space-between;gap:8px;margin:3px 0}
.status .row span:first-child{color:var(--muted)}
.dot{display:inline-block;width:7px;height:7px;border-radius:50%;margin-right:5px;vertical-align:middle}
/* ---------- kartu, metrik, tabel ---------- */
[data-testid="stVerticalBlockBorderWrapper"]{border-radius:12px!important}
[class*="st-key-kartu_"]{background:var(--card);box-shadow:var(--shadow);border-color:var(--line)!important}
[data-testid="stMetric"]{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;box-shadow:var(--shadow)}
[data-testid="stMetricLabel"] p{color:var(--ink2);font-weight:600;font-size:.84rem}
[data-testid="stMetricValue"]{color:var(--ink);font-weight:700}
[data-testid="stExpander"] details{border-radius:12px!important;background:var(--card);border-color:var(--line)!important}
[data-testid="stDataFrame"]{border-radius:10px;overflow:hidden;border:1px solid var(--line)}
[data-testid="stAlert"]{border-radius:12px}
.stButton button,.stDownloadButton button,.stFormSubmitButton button{border-radius:10px;font-weight:600}
/* tab bergaya segmen */
[role="tablist"]{gap:4px;background:#EEF2F7;padding:4px;border-radius:10px;width:fit-content;max-width:100%;flex-wrap:wrap;border:none!important;box-shadow:none!important;margin-bottom:.5rem}
[data-testid="stTab"]{border-radius:8px!important;padding:6px 14px!important;height:auto!important;background:transparent;border:none!important}
[data-testid="stTab"]:hover{background:#F8FAFC}
[data-testid="stTab"][aria-selected="true"]{background:#FFFFFF;box-shadow:0 1px 2px rgba(16,24,40,.08)}
[data-testid="stTab"] p{font-weight:600;font-size:.86rem;color:#4B5563}
[data-testid="stTab"][aria-selected="true"] p{color:var(--ink)}
.react-aria-SelectionIndicator{display:none!important}
/* ---------- kepala halaman ---------- */
.kepala{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;flex-wrap:wrap;margin:0 0 1.1rem}
.kepala .judul{font-size:1.7rem;font-weight:800;color:var(--ink);letter-spacing:-.02em;line-height:1.2;margin:0}
.kepala .sub{color:var(--muted);font-size:.93rem;max-width:820px;margin-top:4px}
.chips{display:flex;flex-wrap:wrap;gap:6px}
.chip{display:inline-flex;align-items:center;gap:6px;background:#FFFFFF;border:1px solid var(--line);border-radius:9px;padding:6px 10px;
font-size:.8rem;color:var(--ink2);font-weight:600;box-shadow:var(--shadow);white-space:nowrap}
.chip.ok{color:#166534;background:var(--ok-50);border-color:#BBF7D0}
.chip.tunggu{color:#92400E;background:#FFFBEB;border-color:#FDE68A}
/* ---------- kartu mulai ---------- */
.mulai{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:22px 24px;box-shadow:var(--shadow);margin-bottom:1rem}
.logos{display:flex;align-items:center;gap:10px}
.logos img{height:var(--h,34px);width:auto;object-fit:contain}
.mulai .judul{font-size:1.45rem;font-weight:800;color:var(--ink);margin:14px 0 6px;line-height:1.25;letter-spacing:-.01em}
.mulai .judul span{color:var(--primary)}
.mulai .sub{color:var(--muted);font-size:.93rem;max-width:860px}
/* alur langkah */
.alur{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:.2rem 0 1rem}
@media (max-width:760px){.alur{grid-template-columns:repeat(2,minmax(0,1fr))}.kepala .judul{font-size:1.4rem}}
.langkah{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:11px 12px;box-shadow:var(--shadow)}
.langkah .no{width:22px;height:22px;border-radius:7px;background:var(--primary-50);color:var(--primary);font-weight:800;font-size:.74rem;display:grid;place-items:center;margin-bottom:6px}
.langkah.selesai .no{background:var(--ok);color:#fff}
.langkah .t{font-weight:700;font-size:.85rem;color:var(--ink);line-height:1.25}
.langkah .d{color:var(--muted);font-size:.75rem;margin-top:2px;line-height:1.3}
/* ---------- kartu pemenang ---------- */
.menang{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:.2rem 0 1rem}
@media (max-width:760px){.menang{grid-template-columns:1fr}}
.mk{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 18px;box-shadow:var(--shadow);position:relative}
.mk:before{content:"";position:absolute;left:0;top:14px;bottom:14px;width:4px;border-radius:0 4px 4px 0;background:var(--c)}
.mk.juara{border-color:color-mix(in srgb,var(--c) 45%,white)}
.mk .h{display:flex;justify-content:space-between;align-items:center;gap:8px}
.mk .nama{font-weight:700;color:var(--ink);font-size:.98rem}
.mk .badge{font-size:.72rem;font-weight:700;color:#166534;background:var(--ok-50);border:1px solid #BBF7D0;padding:2px 9px;border-radius:7px}
.mk .badge.abu{color:#4B5563;background:#F3F4F6;border-color:var(--line)}
.mk .mr{font-size:2rem;font-weight:800;color:var(--ink);margin:6px 0 2px;line-height:1.1}
.mk .mr small{font-size:.8rem;color:var(--muted);font-weight:600;margin-left:6px}
.mk .rk{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px}
.mk .rk span{font-size:.76rem;background:#F3F4F6;border-radius:7px;padding:3px 8px;color:#374151;font-weight:600}
.mk .rk span.r1{background:var(--ok-50);color:#166534}
/* ---------- kartu klaster ---------- */
.klaster-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px;margin:.2rem 0 1rem}
.kk{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;box-shadow:var(--shadow)}
.kk .h{display:flex;justify-content:space-between;align-items:center}
.kk .nama{font-weight:700;color:var(--ink);display:flex;align-items:center;gap:8px}
.kk .nama i{width:10px;height:10px;border-radius:3px;background:var(--c);display:inline-block}
.kk .pct{font-size:.76rem;font-weight:700;color:var(--ink2);background:#F3F4F6;padding:2px 8px;border-radius:7px}
.kk .n{font-size:1.55rem;font-weight:800;color:var(--ink);margin:6px 0 8px}
.kk .n small{font-size:.8rem;color:var(--muted);font-weight:600;margin-left:4px}
.kk .bar{display:grid;grid-template-columns:124px 1fr 48px;gap:6px;align-items:center;font-size:.76rem;color:#4B5563;margin:4px 0}
.kk .bar i{display:block;height:6px;border-radius:99px;background:#EEF1F5;position:relative;overflow:hidden}
.kk .bar i b{position:absolute;left:0;top:0;bottom:0;background:var(--c);border-radius:99px}
.kk .bar em{font-style:normal;text-align:right;font-weight:700;color:var(--ink)}
.kk .us{margin-top:10px;font-size:.77rem;color:#4B5563;background:#F9FAFB;border:1px solid #F1F5F9;border-radius:9px;padding:7px 9px}
.kk .us b{color:var(--ink)}
.kk .us ul{margin:3px 0 0 0;padding-left:16px}.kk .us li{margin:2px 0}
.kk .pr{font-size:.76rem;color:#6B7280;margin:-6px 0 8px}
.kk .cr{margin-top:4px;font-size:.8rem;color:#374151}.kk .cr>b{color:var(--ink);font-size:.77rem}
.kk .cr ul{margin:4px 0 0 0;padding-left:16px}.kk .cr li{margin:5px 0;line-height:1.35}
.kk .cr li b{color:var(--ink);font-weight:800}
.kk .cr li small{display:block;font-size:.7rem;color:#6B7280}
.kk .pf{font-size:1.02rem;font-weight:800;color:var(--ink);margin:8px 0 0;line-height:1.25}
.kk .tg{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0 8px}
.kk .tg span{font-size:.72rem;font-weight:600;border-radius:7px;padding:2px 8px;background:#F3F4F6;color:#374151}
.kk .tg span.c{background:color-mix(in srgb,var(--c) 14%,#fff);color:var(--ink)}
/* ---------- legenda donut dan log ---------- */
.leg{display:flex;flex-direction:column;gap:9px;margin:4px 0 8px}
.leg .r{display:grid;grid-template-columns:12px 1fr auto;gap:10px;align-items:center;font-size:.86rem;color:var(--ink2)}
.leg .r i{width:12px;height:12px;border-radius:3px;background:var(--c)}
.leg .r b{color:var(--ink)}
.feed{display:flex;flex-direction:column;gap:6px;max-height:330px;overflow:auto;padding-right:2px}
.feed .e{display:grid;grid-template-columns:auto auto 1fr auto;gap:10px;align-items:center;border:1px solid var(--line);border-radius:9px;padding:7px 10px;font-size:.8rem;background:#FFFFFF}
.feed .w{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;color:var(--ink2);font-size:.76rem}
.feed .b{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.68rem;font-weight:700;padding:2px 7px;border-radius:6px;background:var(--bb);color:var(--bf);white-space:nowrap}
.feed .x{color:var(--ink2);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.feed .d{color:var(--muted);font-size:.74rem;white-space:nowrap}
.live{display:inline-flex;align-items:center;gap:6px;font-size:.78rem;color:var(--muted)}
.catatan{font-size:.8rem;color:var(--muted)}
</style>
"""


def _template():
    t = go.layout.Template()
    t.layout = go.Layout(
        font=dict(family=FONT, size=12.5, color="#4B5563"),
        title=dict(font=dict(family=FONT, size=14, color=INK), x=0, xanchor="left"),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        colorway=WARNA_KLASTER,
        xaxis=dict(gridcolor="#F1F3F6", linecolor=LINE, zeroline=False, ticks="", title_font=dict(color=MUTED)),
        yaxis=dict(gridcolor="#EEF0F4", linecolor="rgba(0,0,0,0)", zeroline=False, ticks="", title_font=dict(color=MUTED)),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=12)),
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor=LINE, font=dict(family=FONT, color=INK, size=12)),
        bargap=0.25, margin=dict(l=10, r=10, t=40, b=10))
    return t


def terapkan():
    pio.templates["umkm"] = _template()
    pio.templates.default = "plotly_white+umkm"
    st.markdown(CSS, unsafe_allow_html=True)


def jalur_static(nama):
    return os.path.join(DIR, "static", nama)


@st.cache_data(show_spinner=False)
def _b64(nama):
    with open(jalur_static(nama), "rb") as f:
        return base64.b64encode(f.read()).decode()


def logos_html(tinggi=34):
    """Tiga logo berurutan dari kiri: UTM, Fakultas Teknik, Sistem Informasi."""
    img = "".join(f'<img src="data:image/png;base64,{_b64(f)}" alt="{a}">' for f, a in
                  [("logo_utm.png", "Logo Universitas Trunojoyo Madura"), ("logo_ft.png", "Logo Fakultas Teknik"),
                   ("logo_si.png", "Logo Program Studi Sistem Informasi")])
    return f'<div class="logos" style="--h:{tinggi}px">{img}</div>'


def merek():
    st.markdown('<div class="brand"><div class="t1">Ensemble Clustering UMKM Jawa Timur</div>'
                '<div class="t2">MV vs EAC · Composite Ranking</div></div>', unsafe_allow_html=True)


def chip(teks, jenis=""):
    return f'<span class="chip {jenis}">{teks}</span>'


def kepala(judul, sub=None, chips=()):
    s = f'<div class="sub">{sub}</div>' if sub else ""
    c = f'<div class="chips">{"".join(chips)}</div>' if chips else ""
    st.markdown(f'<div class="kepala"><div><div class="judul">{escape(judul)}</div>{s}</div>{c}</div>', unsafe_allow_html=True)


def kartu_mulai(judul_html, sub):
    st.markdown(f'<div class="mulai">{logos_html(38)}<div class="judul">{judul_html}</div><div class="sub">{sub}</div></div>',
                unsafe_allow_html=True)


def alur(langkah, selesai=()):
    h = "".join(f'<div class="langkah{" selesai" if i in selesai else ""}"><div class="no">{"✓" if i in selesai else i + 1}</div>'
                f'<div class="t">{escape(t)}</div><div class="d">{escape(d)}</div></div>' for i, (t, d) in enumerate(langkah))
    st.markdown(f'<div class="alur">{h}</div>', unsafe_allow_html=True)


def kartu_pemenang(komposit, pemenang):
    """komposit: DataFrame baris MV dan EAC (Metode, K optimal, SC, DBI, CHI, R_*, Mean_Rank)."""
    out = []
    for _, r in komposit.iterrows():
        m = r["Metode"]
        juara = m == pemenang
        badge = '<span class="badge">✓ Metode terpilih</span>' if juara else '<span class="badge abu">Pembanding</span>'
        rk = "".join(f'<span class="{"r1" if int(r["R_" + i]) == 1 else ""}">{i} {f} · peringkat {int(r["R_" + i])}</span>'
                     for i, f in [("SC", f'{r["SC"]:.4f}'), ("DBI", f'{r["DBI"]:.4f}'), ("CHI", f'{r["CHI"]:.2f}')])
        out.append(f'<div class="mk{" juara" if juara else ""}" style="--c:{WARNA_METODE[m]}"><div class="h">'
                   f'<span class="nama">{escape(m)} · K = {int(r["K optimal"])}</span>{badge}</div>'
                   f'<div class="mr">{r["Mean_Rank"]:.2f}<small>mean rank · lebih kecil lebih baik</small></div>'
                   f'<div class="rk">{rk}</div></div>')
    st.markdown(f'<div class="menang">{"".join(out)}</div>', unsafe_allow_html=True)


def kartu_klaster(ukuran, total, warna, info, ciri, usulan):
    """ukuran: Series klaster->n; warna: dict str(k)->hex; info: dict klaster -> {nama, ...};
    ciri: fungsi k -> list (persen, keterangan, jumlah); usulan: fungsi k -> list teks."""
    out = []
    for k, n in ukuran.items():
        f = info[k]
        rb = lambda v: f"{v:,}".replace(",", ".")
        cr = "".join(f'<li><b>{escape(p)}</b> {escape(ket)}<small>{rb(jml)} dari {rb(n)} UMKM</small></li>' for p, ket, jml in ciri(k))
        us = "".join(f"<li>{escape(x)}</li>" for x in usulan(k))
        porsi = f"{n / total * 100:.1f}".replace(".", ",")
        out.append(f'<div class="kk" style="--c:{warna[str(k)]}"><div class="h"><span class="nama"><i></i>Klaster {k}</span></div>'
                   f'<div class="pf">{escape(f["nama"])}</div>'
                   f'<div class="n">{f"{n:,}".replace(",", ".")}<small>UMKM</small></div><div class="pr">{porsi}% dari seluruh UMKM</div>'
                   f'<div class="cr"><b>Ciri utama anggota klaster:</b><ul>{cr}</ul></div>'
                   f'<div class="us"><b>Usulan pembinaan awal:</b><ul>{us}</ul></div></div>')
    st.markdown(f'<div class="klaster-grid">{"".join(out)}</div>', unsafe_allow_html=True)


def legenda(items):
    """items: list (label, nilai_teks, warna)."""
    h = "".join(f'<div class="r" style="--c:{w}"><i></i><span>{escape(l)}</span><b>{escape(v)}</b></div>' for l, v, w in items)
    st.markdown(f'<div class="leg">{h}</div>', unsafe_allow_html=True)


BADGE = {"PRAPROSES": ("#F3F4F6", "#374151"), "SKENARIO_1": ("#EFF4FF", "#1D4ED8"), "MV": ("#FFF7E6", "#B45309"),
         "EAC": ("#E8F1FF", "#1E40AF"), "KOMPOSIT": ("#F3E8FF", "#6D28D9"), "ARI": ("#ECFDF3", "#166534"),
         "SELESAI": ("#ECFDF3", "#166534")}


def feed(baris):
    """baris: list dict {jam, badge, teks, durasi}."""
    h = []
    for r in baris:
        bb, bf = BADGE.get(r["badge"], ("#F3F4F6", "#374151"))
        h.append(f'<div class="e"><span class="w">{escape(r["jam"])}</span><span class="b" style="--bb:{bb};--bf:{bf}">'
                 f'{escape(r["badge"])}</span><span class="x" title="{escape(r["teks"])}">{escape(r["teks"])}</span>'
                 f'<span class="d">{escape(r["durasi"])}</span></div>')
    st.markdown(f'<div class="feed">{"".join(h)}</div>', unsafe_allow_html=True)

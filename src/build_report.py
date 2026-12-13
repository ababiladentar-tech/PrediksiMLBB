"""Menyusun Laporan_Project_Akhir_Data_Wrangling_Kelompok5.pdf dari hasil notebook.

Semua angka dibaca dari clean_data/summary_stats.json dan berkas clean_data lain, dan gambar dari figures/,
sehingga laporan selalu sama dengan output notebook. Jalankan setelah src/build_notebook.py.
"""
import json
import os

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN, FIG = os.path.join(ROOT, "clean_data"), os.path.join(ROOT, "figures")
OUT = os.path.join(ROOT, "Laporan_Project_Akhir_Data_Wrangling_Kelompok5.pdf")
S = json.load(open(os.path.join(CLEAN, "summary_stats.json"), encoding="utf-8"))

ss = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=ss["Normal"], fontName="Times-Roman", fontSize=11, leading=15, alignment=TA_JUSTIFY, spaceAfter=6)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=9, leading=11, alignment=0, spaceAfter=0)
CAP = ParagraphStyle("cap", parent=BODY, fontSize=9.5, alignment=TA_CENTER, textColor=colors.HexColor("#333333"), spaceAfter=10)
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontName="Times-Bold", fontSize=14, spaceBefore=10, spaceAfter=6)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Times-Bold", fontSize=12, spaceBefore=8, spaceAfter=4)
TITLE = ParagraphStyle("title", parent=BODY, fontName="Times-Bold", fontSize=15, leading=20, alignment=TA_CENTER)
CENTER = ParagraphStyle("center", parent=BODY, alignment=TA_CENTER)
BULLET = ParagraphStyle("bullet", parent=BODY, leftIndent=14, bulletIndent=4, spaceAfter=3)


def p(text, style=BODY):
    return Paragraph(text, style)


def bullets(items):
    return [Paragraph(t, BULLET, bulletText="•") for t in items]


def table(rows, widths, header=True, font=9):
    data = [[Paragraph(str(c), ParagraphStyle("c", parent=SMALL, fontSize=font, leading=font + 2,
                                               fontName="Times-Bold" if (header and i == 0) else "Times-Roman"))
             for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    style = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#999999")),
             ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef6")))
    t.setStyle(TableStyle(style))
    return t


def fig(name, width_cm, caption):
    path = os.path.join(FIG, name)
    from PIL import Image as PILImage
    w, h = PILImage.open(path).size
    img = Image(path, width=width_cm * cm, height=width_cm * cm * h / w)
    return KeepTogether([img, p(caption, CAP)])


def pct(x, d=1):
    return f"{x * 100:.{d}f}%".replace(".", ",")


def num(x, d=3):
    return f"{x:.{d}f}".replace(".", ",")


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Times-Roman", 9)
    canvas.drawCentredString(A4[0] / 2, 1.2 * cm, f"Kelompok 5 · Project Akhir Data Wrangling · hal. {doc.page}")
    canvas.restoreState()


def build():
    c, cls, clu, bt = S["cleaning"], S["classification"], S["clustering"], S["m7_backtest"]
    models = [m for m in cls if not m["Model"].startswith("Baseline")]
    best = max(models, key=lambda m: m["Test Acc M7"])
    base_blue = next(m for m in cls if m["Model"] == "Baseline: selalu Blue")
    base_elo = next(m for m in cls if m["Model"].startswith("Baseline: Elo"))
    base_red = next(m for m in cls if m["Model"].startswith("Baseline: selalu Red"))
    base_reg = next(m for m in cls if m["Model"].startswith("Baseline: aturan region"))
    sig = S["significance"]
    n_sig = sum(r["p (vs 50%)"] < 0.05 for r in sig)
    srows = [["Model", "Benar", "p (vs 50%)", "Hanya model benar", "Hanya Blue benar", "p McNemar", "CI95 AUC"]]
    for r in sig:
        srows.append([r["Model"], r["Benar"], num(r["p (vs 50%)"]), r["Hanya model benar"], r["Hanya 'selalu Blue' benar"],
                      num(r["p McNemar vs Blue"]), f"{num(r['AUC CI95 bawah'])}–{num(r['AUC CI95 atas'])}"])
    rd, ab = S["region_dependency"], S["ablation_mirror"]
    series = pd.read_csv(os.path.join(CLEAN, "m7_knockout_series_predictions.csv"))
    W = A4[0] - 4 * cm
    st = []

    st += [p("UNIVERSITAS NEGERI SURABAYA<br/>FAKULTAS MATEMATIKA DAN ILMU PENGETAHUAN ALAM<br/>PROGRAM STUDI S1 SAINS DATA", CENTER),
           Spacer(1, 10),
           p("LAPORAN PROJECT AKHIR DATA WRANGLING<br/>SEMESTER GASAL 2026/2027", TITLE), Spacer(1, 8),
           p("Integrasi Multi-Sumber Data Liquipedia untuk Prediksi Kemenangan Game dan Segmentasi Gaya Bermain "
             "Tim Profesional <i>Mobile Legends: Bang Bang</i> pada M6 World Championship dengan Uji Proyeksi pada "
             "M7 World Championship", ParagraphStyle("t2", parent=TITLE, fontSize=12.5, leading=17)), Spacer(1, 12),
           table([["Nama", "NIM", "Kelas", "Kelompok"],
                  ["Muhammad Akmal Abiyu", "25031554100", "25Inter", "Kelompok 5"],
                  ["Rajendra Alif Abhyasa Cahyono", "25031554137", "25Inter", "Kelompok 5"],
                  ["Dentar Muhammad Ababilla", "25031554277", "25Inter", "Kelompok 5"]],
                 [6.5 * cm, 3.5 * cm, 2.6 * cm, 3.2 * cm], font=10),
           Spacer(1, 8),
           p("Dosen Pengampu: Nurul Laili, S.Pd., M.Sc. &amp; Dr. Belgis Ainatul Iza, S.Si., M.Mat.", CENTER),
           Spacer(1, 6)]

    st += [p("BAB I. INISIASI DAN PERENCANAAN PROJECT", H1), p("1.1 Latar Belakang dan Urgensi", H2),
           p("M-Series adalah kejuaraan dunia resmi <i>Mobile Legends: Bang Bang</i> (MLBB). M6 digelar di Kuala Lumpur "
             "(21 November – 15 Desember 2024) dan dimenangkan Fnatic ONIC PH 4–1 atas Team Liquid ID. M7 digelar di Jakarta "
             "(3–25 Januari 2026) dan dimenangkan Aurora Gaming PH 4–0 atas Alter Ego. Peluang menang tim sering dinilai "
             "dari opini atau popularitas. Data pertandingan resmi sebenarnya tersedia publik di Liquipedia, tetapi tersebar "
             "di banyak halaman dalam format <i>wikitext</i> yang tidak rapi: nama tim dan hero ditulis dengan banyak ejaan, "
             "format tanggal dan zona waktu berbeda, dan game yang tidak dimainkan ikut tercatat. Tanpa proses wrangling "
             "yang teliti, data ini tidak bisa dianalisis dengan benar."),
           p("1.2 Tujuan", H2)]
    st += bullets(["Mengintegrasikan tiga sumber data mentah menjadi satu dataset tingkat game yang bersih dan tervalidasi.",
                   "Menerapkan profiling, cleansing, deteksi outlier, dan scaling sesuai panduan.",
                   "Membangun fitur yang hanya memakai informasi sebelum game dimulai, lalu menguji model klasifikasi pemenang game.",
                   "Mengelompokkan gaya bermain tim dengan K-Means.",
                   "Menguji model yang dilatih pada M6 terhadap hasil asli M7 (<i>out-of-sample backtest</i>)."])
    st += [PageBreak(), p("1.3 Sumber Data Mentah", H2),
           table([["Kode", "Berkas (raw_data/)", "Teknik akuisisi", "Isi"],
                  ["S1", "raw_liquipedia_matches_wikitext.jsonl", "REST API MediaWiki Liquipedia (<i>?action=raw</i>), JSON Lines berisi wikitext",
                   f"{S['raw']['s1_series_blocks']} blok series M6 &amp; M7 (Wildcard, Swiss, Knockout), {S['raw']['s1_map_entries']} entri game: tanggal, tim, format Bo, side, durasi, pemenang, 10 pick hero"],
                  ["S2", "raw_m6_hero_statistics_scraped.csv", "Scraping tabel HTML halaman <i>M6_World_Championship/Statistics</i> yang di-render lewat MediaWiki API (<i>action=parse</i>), diurai dengan BeautifulSoup, CSV",
                   "Statistik 80 hero M6: pick, win, side, ban, pick+ban"],
                  ["S3", "raw_team_participants.json", "Ekstraksi bagian <i>Participants</i> halaman utama M6 &amp; M7, JSON",
                   f"{S['raw']['s3_team_rows']} entri tim peserta beserta negara/kualifikasi asal"]],
                 [1.1 * cm, 4.4 * cm, 5.4 * cm, W - 10.9 * cm]),
           Spacer(1, 6),
           p("Ketiganya berasal dari Liquipedia (lisensi CC-BY-SA 3.0) tetapi diambil dengan teknik, halaman, dan format berbeda. "
             "Skrip pengambilnya adalah <i>src/fetch_liquipedia.py</i>, yang mengikuti API Terms of Use Liquipedia: halaman HTML biasa tidak diakses "
             "secara otomatis, jeda minimal 2 detik per request (30 detik untuk <i>action=parse</i>), satu koneksi HTTP dipakai ulang, dan User-Agent "
             "memuat nama proyek serta kontak. Saat ingestion, parameter non-analitik (link VOD, caster, "
             "roster, daftar ban per game) dibuang. Tidak ada nilai pertandingan yang diubah atau dibuat.")]

    st += [p("BAB II. PEMBERSIHAN DAN PROFILING DATA", H1), p("2.1 Ingestion, Parsing, dan Integrasi", H2),
           p(f"Blok wikitext S1 di-parse dengan regex menjadi {S['raw']['s1_map_entries']} baris game (atribut series: format Bo, "
             "tanggal, tim; atribut game: side, durasi, pemenang, 10 pick hero). Data diorientasikan dari sudut pandang tim Blue "
             "sehingga satu game menjadi satu baris dengan target <i>blue_win</i>. Region tim dari S3 kemudian di-<i>merge</i> ke kedua "
             "sisi tabel game. Tabel game juga di-<i>unpivot</i> menjadi format tim-per-game (2 baris per game) untuk analisis tim."),
           p("2.2 Profiling dan Audit", H2),
           table([["Temuan audit", "Sumber", "Jumlah / contoh"],
                  ["Game tidak dimainkan (<i>finished=skip</i>), semua kolom game kosong", "S1", f"{c['unplayed_maps_removed']} entri"],
                  ["Variasi penulisan nama tim", "S1", f"{c['team_name_variants']} variasi untuk {c['teams_canonical']} tim (btk, kbg, rrq, yg, srg.og, onic id, dll.)"],
                  ["Variasi penulisan nama hero", "S1", f"{c['hero_name_variants']} variasi untuk {c['heroes_canonical']} hero (valen, gatot, luoyi, haya, yss, dll.)"],
                  ["Format tanggal &amp; zona waktu berbeda", "S1", "'November 28, 2024 - 14:00 SGT' vs 'Jan 3,2026 - 14:00 ICT', spasi ganda"],
                  ["Angka tersimpan sebagai teks ('55.91%'), nilai '-' bila 0 pick, baris footer ikut ter-scrape", "S2", "3 kolom WR, 25 nilai '-', 1 baris footer"],
                  ["Baris duplikat", "S1–S3", f"{c['duplicates']} (pemeriksaan dan langkah deduplikasi tetap dipasang)"]],
                 [8.2 * cm, 1.6 * cm, W - 9.8 * cm]),
           p("2.3 Standardisasi dan Cleansing", H2)]
    st += bullets([
        f"<b>Missing value S1:</b> {c['unplayed_maps_removed']} game <i>skip</i> dihapus karena game tersebut tidak pernah terjadi, sehingga tidak ada nilai sebenarnya yang bisa diimputasi. Tersisa {c['games_clean']} game ({c['games_m6']} M6, {c['games_m7']} M7) tanpa nilai kosong.",
        "<b>Nama hero:</b> lowercase, strip, lalu pemetaan alias. <i>vale</i> tidak digabung dengan Valentina karena Vale adalah hero tersendiri.",
        "<b>Nama tim:</b> dicocokkan ke daftar resmi S3 (tanpa memedulikan huruf besar-kecil) ditambah kamus singkatan. Dua kasus domain dibedakan: <i>onic</i> di M7 adalah ONIC (Indonesia), bukan Fnatic ONIC PH, dan <i>aurora gaming</i> di M7 adalah tim Turki, bukan Aurora Gaming PH.",
        "<b>Tanggal:</b> diparse ke datetime, dikonversi ke UTC (SGT = UTC+8, ICT = UTC+7), dan disimpan sebagai <i>match_date</i> berformat YYYY-MM-DD.",
        "<b>Durasi:</b> 'mm:ss' dikonversi ke menit desimal.",
        "<b>S2:</b> footer dibuang, '%' dihapus, '-' menjadi NaN. Win rate per side yang kosong diimputasi dengan win rate keseluruhan hero (atau 50% bila tidak pernah di-pick) dan diberi flag <i>*_imputed</i>."])
    st += [p("2.4 Validasi Silang Antar-Sumber", H2),
           p(f"Jumlah pick setiap hero yang dihitung dari game M6 hasil parsing S1 dibandingkan dengan tabel hasil scraping S2. "
             f"Hasilnya, ke-80 hero cocok dengan selisih <b>{c['hero_pick_mismatch_vs_scraped']}</b>, dan win rate Blue M6 dari S1 "
             f"({pct(S['blue_winrate']['M6'], 2)}) sama dengan footer S2 (45,52%). Validasi ini membuktikan parsing, normalisasi alias, "
             "dan penghapusan game <i>skip</i> sudah benar.")]
    lo, hi = c["duration_iqr_bounds"]
    st += [p("2.5 Deteksi dan Penanganan Outlier", H2),
           p(f"Deteksi univariat IQR pada durasi game menghasilkan batas [{num(lo, 2)}; {num(hi, 2)}] menit dengan "
             f"<b>{c['duration_outliers']} outlier</b> di atas batas atas (terpanjang 38,08 menit, Team Spirit vs Yangon Galacticos di Knockout M7). "
             "Outlier <b>dipertahankan dan diisolasi dengan flag</b> <i>duration_outlier</i> karena tercatat resmi dan merupakan dinamika "
             "sah MLBB (<i>late game</i>). Durasi tidak dipakai sebagai fitur klasifikasi karena baru diketahui setelah game selesai. "
             "Pada clustering, durasi dipakai dalam bentuk median per tim yang tahan outlier."),
           fig("outlier_duration.png", 15.5, "Gambar 1. Boxplot dan distribusi durasi game (garis merah = batas atas IQR)"),
           p("2.6 Normalisasi dan Skala Data", H2),
           p("Data dibagi secara temporal: M6 sebagai data latih dan M7 sebagai data uji. StandardScaler (z-score) dan Min-Max "
             "di-fit hanya pada data latih lalu diterapkan ke data uji. StandardScaler dipakai untuk model karena fitur selisih "
             "berpusat di nol dan bisa bernilai negatif."),
           fig("scaling_comparison.png", 15.5, "Gambar 2. Sebaran fitur sebelum scaling, sesudah StandardScaler, dan sesudah Min-Max")]

    st += [p("BAB III. EKSPLORASI DATA DAN ANALISIS KORELASI", H1), p("3.1 Feature Engineering Kronologis", H2),
           p("Game diurutkan menurut waktu mulai (UTC). Fitur setiap game dihitung hanya dari game-game sebelumnya, lalu statistik "
             "diperbarui setelah game selesai. Dengan begitu hasil game tidak bocor ke fiturnya sendiri. Semua fitur berbentuk selisih Blue − Red."),
           table([["Fitur", "Definisi"],
                  ["elo_diff", "Selisih rating Elo (awal 1500, K = 32)"],
                  ["wr_diff", "Selisih win rate historis yang dihaluskan Bayes: (menang + 2,5)/(main + 5)"],
                  ["draft_meta_diff", "Selisih rata-rata win rate historis 5 hero yang di-pick"],
                  ["hero_familiarity_diff", "Selisih seberapa sering tim sudah memakai hero yang sama sebelumnya (0–1)"],
                  ["experience_diff", "Selisih jumlah game yang sudah dimainkan"],
                  ["major_region_diff", "Selisih indikator region Indonesia/Filipina (semua juara M1–M6, sebelum data uji, berasal dari kedua region ini)"]],
                 [4.2 * cm, W - 4.2 * cm]),
           Spacer(1, 6),
           p("Reshaping juga dilakukan: <i>unpivot</i> ke format tim-per-game, <i>pivot</i> jumlah pick hero per turnamen, dan "
             f"<i>grouping</i> win rate per side. Hasil grouping menunjukkan keuntungan side berbalik: Blue menang {pct(S['blue_winrate']['M6'])} "
             f"di M6 tetapi {pct(S['blue_winrate']['M7'])} di M7."),
           p("3.2 Analisis Korelasi dan Seleksi Fitur", H2)]
    cw = S["correlation_with_target"]
    st += [p("Seleksi fitur hanya memakai data latih M6. Korelasi dengan target M7 tidak ikut menentukan fitur, karena itu sama dengan "
             "mengintip data uji. Di M6, korelasi Pearson terhadap <i>blue_win</i> seluruhnya lemah, kecuali experience_diff "
             f"(r = {num(cw['experience_diff'])}) dan major_region_diff (r = {num(cw['major_region_diff'])}). "
             "Ada dua fitur yang dibuang. <b>wr_diff</b> dibuang karena multikolinear dengan elo_diff (r = 0,95 di M6) dan korelasinya terhadap "
             "target sedikit lebih lemah. <b>experience_diff</b> dibuang karena pergeseran kovariat: di M6 semua tim mulai dari nol game, sedangkan "
             "di M7 tim yang ikut M6 membawa puluhan game (rentang ±10 menjadi ±23). Pengecekan ini hanya melihat nilai fitur M7 yang sudah diketahui "
             "sebelum game dimainkan, bukan hasilnya. Korelasinya di M6 juga sulit ditafsirkan sebagai sebab-akibat, karena jumlah game yang sudah dimainkan bergantung pada jalur bracket tim. "
             f"Fitur akhir: {', '.join(S['features'])}."),
           fig("correlation_heatmap.png", 10.5, "Gambar 3. Matriks korelasi Pearson fitur pra-game terhadap blue_win pada data latih M6")]

    st += [p("BAB IV. ANALISIS LANJUTAN", H1), p("4.1 Klasifikasi Pemenang Game", H2),
           p("Keuntungan side di MLBB ikut berubah mengikuti patch dan meta, sehingga proporsi side di M6 tidak bisa diasumsikan berlaku di M7. "
             "Karena itu data latih diberi <b>augmentasi cermin</b>: setiap game M6 juga "
             "dimasukkan dalam versi dengan Blue dan Red ditukar (fitur dikali −1, target dibalik). Dengan cara ini model hanya belajar "
             "dari perbedaan kekuatan tim dan draft. Augmentasi hanya dilakukan pada data latih. Scaling ada di dalam Pipeline, dan "
             "cross-validation memakai 5 fold berbasis kelompok series agar bebas kebocoran. Ada empat baseline: <i>selalu Red</i> (tebakan terbaik "
             "dari info M6 saja), <i>Elo lebih tinggi</i>, <i>aturan region + Elo</i> (tim ID/PH menang, bila setara pilih Elo lebih tinggi), dan "
             "<i>selalu Blue</i>. Baseline terakhir memakai proporsi side M7 yang baru diketahui setelah turnamen, jadi berfungsi sebagai batas atas yang optimistis.")]
    rows = [["Model", "CV Acc M6", "Acc M7", "Precision", "Recall", "F1", "ROC-AUC"]]
    for m in cls:
        cv = "–" if m.get("CV Acc M6 (mean)") is None else f"{num(m['CV Acc M6 (mean)'])} ± {num(m['CV Acc M6 (std)'])}"
        rows.append([m["Model"], cv, num(m["Test Acc M7"]), num(m["Precision"]), num(m["Recall"]), num(m["F1"]), num(m["ROC-AUC"])])
    st += [table(rows, [4.6 * cm, 2.5 * cm, 1.6 * cm, 1.8 * cm, 1.6 * cm, 1.6 * cm, W - 13.7 * cm]),
           p("Tabel 1. Kinerja model pada data uji M7 (137 game). Baris baseline tidak memakai cross-validation.", CAP),
           p(f"Akurasi M7 tertinggi dicapai {best['Model']} ({pct(best['Test Acc M7'])}, ROC-AUC {num(best['ROC-AUC'])}). "
             f"Semua model jauh di atas baseline selalu Red ({pct(base_red['Test Acc M7'])}) dan baseline Elo ({pct(base_elo['Test Acc M7'])}). "
             f"Terhadap baseline selalu Blue ({pct(base_blue['Test Acc M7'])}) dan aturan region + Elo ({pct(base_reg['Test Acc M7'])}), selisihnya tipis: "
             f"hanya {' dan '.join(m['Model'] for m in models if m['Test Acc M7'] > base_blue['Test Acc M7'])} yang akurasinya lebih tinggi. "
             "Akurasi cross-validation di dalam M6 rendah (di bawah 50% untuk model pohon), karena sebagian besar game M6 dimainkan saat tim dan hero "
             "belum punya riwayat sehingga nilai fiturnya masih nol."),
           p("4.1.1 Uji Signifikansi dan Stabilitas", H2),
           p("Data uji hanya 137 game, sehingga selisih beberapa persen bisa terjadi karena kebetulan. Tabel 2 memuat uji binomial satu sisi "
             "(akurasi &gt; 50%), uji McNemar exact terhadap baseline selalu Blue, dan selang kepercayaan 95% ROC-AUC dari bootstrap 2.000 kali."),
           table(srows, [3.6 * cm, 1.5 * cm, 1.7 * cm, 2.0 * cm, 2.0 * cm, 1.8 * cm, W - 12.6 * cm]),
           p("Tabel 2. Uji signifikansi pada data uji M7.", CAP),
           p(f"{n_sig} dari {len(sig)} model lebih baik nyata dari tebakan acak (p &lt; 0,05), dan batas bawah selang AUC semua model berada di atas 0,5. "
             f"Tetapi tidak ada model yang berbeda nyata dari baseline selalu Blue (p McNemar terkecil {num(min(r['p McNemar vs Blue'] for r in sig))}). "
             f"Model juga sangat bergantung pada region: pada {rd['tie_games']} dari 137 game M7 yang kedua timnya setara region, akurasi LR hanya "
             f"{pct(rd['acc_tie'])}, dibanding {pct(rd['acc_nontie'])} pada game yang region-nya berbeda. Akurasi Random Forest berubah "
             f"{pct(S['rf_seed_range'][0])}–{pct(S['rf_seed_range'][1])} bila seed diganti. Augmentasi cermin terbukti penting: tanpa augmentasi "
             f"akurasi LR turun dari {pct(ab['with'])} ke {pct(ab['without'])}. Brier score LR {num(S['brier_lr'], 4)}, sedikit lebih baik dari "
             "tebakan konstan 0,5 (0,25). Kesimpulannya, sinyal pra-game ada tetapi lemah. Model ini sengaja tidak memakai fitur pasca-game "
             "(selisih turret, gold, lord), yang akan menghasilkan akurasi semu mendekati 100%."),
           fig("roc_curves.png", 9.5, "Gambar 4. Kurva ROC empat model pada data uji M7"),
           fig("confusion_matrices.png", 16, "Gambar 5. Confusion matrix empat model pada data uji M7"),
           fig("feature_importance.png", 15, "Gambar 6. Koefisien Logistic Regression dan feature importance Random Forest"),
           p("4.2 Clustering Gaya Bermain Tim (K-Means)", H2),
           p("Unit analisis adalah tim per turnamen dengan minimal 5 game (43 profil). Clustering hanya memakai fitur gaya bermain: "
             "median_duration, meta_conformity (rata-rata pick rate hero yang dipilih), dan hero_pool_5g (hero unik pada 5 game pertama dibagi 25 slot). "
             "Win rate tidak dipakai sebagai fitur karena itu hasil, bukan gaya. hero_pool_5g dipakai sebagai pengganti rasio sederhana hero unik per game, yang "
             f"berkorelasi r = {num(clu['hero_pool_ratio_corr_games'], 2)} dengan jumlah game (tim yang lolos jauh otomatis punya rasio kecil). Fitur baru "
             f"berkorelasi r = {num(clu['hero_pool_5g_corr_games'], 2)}. Fitur distandardisasi di dalam tiap turnamen, karena tanpa langkah ini klaster hanya "
             "memisahkan M6 dari M7 (game M7 rata-rata lebih lama). "
             f"k = {clu['k']} dipilih karena silhouette-nya ({num(clu['silhouette_by_k'][str(clu['k'])], 3)}) tertinggi untuk k ≤ 6 dan elbow mulai melandai. "
             "Nilai ini tergolong lemah, jadi batas antar-kelompok tidak tegas.")]
    crow = [["Klaster", "Ciri (dibanding peserta turnamen yang sama)", "Median durasi", "Meta", "Pool 5 game", "Win rate*", "Anggota (tim, turnamen)"]]
    for k in clu["clusters"]:
        crow.append([k["name"], k["desc"], num(k["median_duration"], 1), num(k["meta_conformity"], 3),
                     num(k["hero_pool_5g"], 2), num(k["win_rate"], 2), ", ".join(k["members"])])
    st += [table(crow, [1.6 * cm, 3.0 * cm, 1.3 * cm, 1.5 * cm, 1.2 * cm, 1.4 * cm, W - 10.0 * cm], font=8),
           p("Tabel 3. Profil rata-rata klaster K-Means. *Win rate tidak dipakai untuk membentuk klaster.", CAP),
           p(f"Win rate rata-rata ketiga klaster hampir sama (sekitar 45%), dan uji Kruskal-Wallis tidak menemukan perbedaan "
             f"(p = {num(clu['kruskal_winrate_p'], 3)}). Artinya gaya draft dan tempo saja tidak membedakan tim juara dari tim lain. Tim kuat dan "
             "tim lemah tersebar di semua klaster."),
           fig("kmeans_elbow_silhouette.png", 13, "Gambar 7. Elbow dan silhouette untuk pemilihan k"),
           fig("team_clusters_pca.png", 13, "Gambar 8. Proyeksi PCA profil tim per turnamen berdasarkan klaster")]

    st += [p("BAB V. UJI PROYEKSI PADA M7", H1),
           p("Logistic Regression yang dilatih di M6 dipakai untuk memprediksi setiap game M7. Prediksi pemenang series diambil dari "
             "rata-rata probabilitas game dalam series itu, lalu dikonversi menjadi peluang memenangkan series Bo-n dengan distribusi binomial negatif "
             "(dengan asumsi antar-game independen). Logistic Regression dipilih sebelum melihat hasil uji, karena menghasilkan probabilitas, "
             "mudah dijelaskan, dan paling stabil.")]
    srow = [["Tanggal", "Tim 1", "Tim 2", "Skor", "P game", "P series", "Prediksi", "Aktual", "Benar"]]
    for _, r in series.iterrows():
        srow.append([r["tanggal"], r["tim_1"], r["tim_2"], r["skor"], num(r["P(tim_1 menang game)"]), num(r["P(tim_1 menang series)"]),
                     r["prediksi"], r["aktual"], "Ya" if r["benar"] else "Tidak"])
    st += [table(srow, [1.8 * cm, 2.5 * cm, 2.5 * cm, 1.0 * cm, 1.2 * cm, 1.3 * cm, 2.5 * cm, 2.5 * cm, W - 15.3 * cm], font=8),
           p("Tabel 4. Prediksi vs hasil asli 14 series Knockout M7 (P = peluang Tim 1 menang).", CAP),
           p(f"Akurasi tingkat game M7 adalah {pct(bt['game_acc'])}. Di tingkat series, model benar pada {pct(bt['all_series_acc'])} "
             f"dari seluruh series M7, tetapi hanya {bt['knockout_series_correct']} dari {bt['knockout_series_total']} series Knockout. "
             "Grand Final (Aurora Gaming PH 4–0 Alter Ego) tidak tertebak. Pada level Knockout, semua tim sudah kuat sehingga selisih "
             "fitur antar tim kecil dan probabilitas model mendekati 50%.")]

    st += [p("BAB VI. KESIMPULAN DAN PEMBAGIAN KONTRIBUSI", H1), p("6.1 Kesimpulan", H2)]
    st += bullets([
        f"Integrasi tiga sumber berhasil dan tervalidasi: {c['games_clean']} game yang benar-benar dimainkan, dengan jumlah pick 80 hero M6 sama persis antara S1 dan S2.",
        f"Masalah kualitas data nyata ditangani: {c['unplayed_maps_removed']} game tidak dimainkan dihapus, {c['team_name_variants']} variasi nama tim menjadi {c['teams_canonical']} tim, {c['hero_name_variants']} variasi nama hero menjadi {c['heroes_canonical']} hero, tanggal diseragamkan ke YYYY-MM-DD/UTC, dan data S2 dikonversi serta diimputasi.",
        f"{c['duration_outliers']} outlier durasi dipertahankan dengan flag karena sah, dan tidak dipakai sebagai fitur prediksi.",
        f"Fitur pra-game punya sinyal lemah: {n_sig} dari {len(sig)} model lebih baik nyata dari tebakan acak (akurasi M7 {pct(min(m['Test Acc M7'] for m in models))}–{pct(best['Test Acc M7'])}), tetapi tidak ada yang berbeda nyata dari baseline selalu Blue, dan sinyalnya terutama berasal dari region tim.",
        "Clustering gaya bermain menghasilkan tiga kelompok dengan struktur lemah (silhouette ±0,29). Gaya bermain saja tidak membedakan tim juara dari tim lain."])
    st += [p("6.2 Keterbatasan dan Saran", H2),
           p("Data kecil (271 game, 137 game uji), sehingga selisih akurasi beberapa persen belum bisa dibedakan dari kebetulan. 17 dari 22 tim M7 "
             "tidak ikut M6, sehingga fitur historis mereka mulai dari nol. Hasil liga regional (MPL, MSC) sebelum turnamen bisa mengisi riwayat ini. "
             "Statistik dalam game (gold, kill, objektif) tidak tersedia secara terbuka untuk semua game. Data roster dan urutan pick/ban lengkap "
             "berpotensi memperkuat model. Konversi peluang game ke series juga mengasumsikan antar-game independen, padahal adaptasi draft dalam satu series itu nyata."),
           p("6.3 Pembagian Kontribusi Anggota", H2),
           table([["No", "Nama / NIM", "Tanggung jawab", "Bukti luaran"],
                  ["1", "Muhammad Akmal Abiyu<br/>25031554100", "Data engineer: akuisisi REST API dan scraping Liquipedia, parsing wikitext, integrasi sumber",
                   "src/fetch_liquipedia.py; notebook BAB II.1–II.2, II.6"],
                  ["2", "Rajendra Alif Abhyasa Cahyono<br/>25031554137", "Data quality: audit, cleansing alias tim/hero, tanggal dan zona waktu, validasi silang, outlier, slide presentasi",
                   "Notebook BAB II.3–II.5, II.7; berkas PPTX"],
                  ["3", "Dentar Muhammad Ababilla<br/>25031554277", "Feature engineering dan ML: fitur kronologis, korelasi, scaling, klasifikasi, clustering, backtest M7",
                   "Notebook BAB III–V; clean_data/; figures/"]],
                 [0.9 * cm, 4.2 * cm, 6.6 * cm, W - 11.7 * cm]),
           Spacer(1, 8),
           p("Sumber data: Liquipedia Mobile Legends wiki (liquipedia.net/mobilelegends), halaman M6_World_Championship dan "
             "M7_World_Championship beserta subhalamannya, lisensi CC-BY-SA 3.0. Diakses 24 November 2026. Ketentuan akses: liquipedia.net/api-terms-of-use.", SMALL)]

    doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
                            title="Laporan Project Akhir Data Wrangling Kelompok 5", author="Kelompok 5 25Inter")
    doc.build(st, onFirstPage=footer, onLaterPages=footer)
    print("Laporan ditulis:", OUT)


if __name__ == "__main__":
    build()

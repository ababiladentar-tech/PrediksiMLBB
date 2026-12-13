# %% [markdown]
# # LAPORAN PROJECT AKHIR DATA WRANGLING
# ## Semester Gasal 2026/2027 — Program Studi S1 Sains Data, FMIPA Universitas Negeri Surabaya
#
# **Judul:** Integrasi Multi-Sumber Data Liquipedia untuk Prediksi Kemenangan Game dan Segmentasi Gaya Bermain Tim Profesional *Mobile Legends: Bang Bang* pada M6 World Championship dengan Uji Proyeksi pada M7 World Championship
#
# | Keterangan | Isi |
# |---|---|
# | Mata Kuliah | Data Wrangling |
# | Kelompok / Kelas | Kelompok 5 / 25Inter |
# | Anggota | Muhammad Akmal Abiyu (25031554100) · Rajendra Alif Abhyasa Cahyono (25031554137) · Dentar Muhammad Ababilla (25031554277) |
# | Dosen Pengampu | Nurul Laili, S.Pd., M.Sc. & Dr. Belgis Ainatul Iza, S.Si., M.Mat. |
#
# Notebook ini bersifat *self-contained*: cukup **Run All** dari atas. Seluruh data bersih (`clean_data/`) dan gambar (`figures/`) dibuat ulang oleh notebook ini dari berkas di `raw_data/`.

# %% [markdown]
# ## BAB I — INISIASI DAN PERENCANAAN PROJECT
#
# ### 1.1 Latar Belakang dan Urgensi
# M-Series adalah kejuaraan dunia resmi *Mobile Legends: Bang Bang* (MLBB) yang diselenggarakan Moonton. M6 berlangsung di Kuala Lumpur pada 21 November – 15 Desember 2024 dan dimenangkan Fnatic ONIC PH (4–1 atas Team Liquid ID). M7 berlangsung di Jakarta pada 3–25 Januari 2026 dan dimenangkan Aurora Gaming PH (4–0 atas Alter Ego). Analisis peluang menang di turnamen esports sering hanya bersandar pada opini atau popularitas tim. Padahal data pertandingan resmi tersedia secara publik, hanya saja tersebar di banyak halaman, ditulis dalam format *wikitext* yang tidak rapi (alias nama tim dan hero tidak konsisten, format tanggal dan zona waktu berbeda, game yang tidak dimainkan ikut tercatat). Proyek ini membangun alur *data wrangling* *end-to-end* agar data tersebut layak dianalisis.
#
# ### 1.2 Tujuan
# 1. Mengintegrasikan tiga sumber data mentah Liquipedia menjadi satu dataset tingkat game yang bersih dan tervalidasi.
# 2. Menerapkan profiling, cleansing, deteksi outlier, dan scaling sesuai panduan.
# 3. Membangun fitur yang **hanya memakai informasi sebelum game dimulai** (tanpa kebocoran target), lalu menguji model klasifikasi pemenang game.
# 4. Mengelompokkan gaya bermain tim dengan K-Means.
# 5. Menguji kemampuan proyeksi model yang dilatih pada M6 terhadap hasil asli M7 (*out-of-sample backtest*).
#
# ### 1.3 Sumber Data Mentah
# | # | Berkas di `raw_data/` | Teknik akuisisi | Format | Isi |
# |---|---|---|---|---|
# | S1 | `raw_liquipedia_matches_wikitext.jsonl` | REST API MediaWiki Liquipedia (`?action=raw`) | JSON Lines berisi *wikitext* | 121 blok series M6 & M7 (Wildcard, Swiss, Knockout): tanggal, tim, format Bo, side, durasi, pemenang, 10 pick hero per game |
# | S2 | `raw_m6_hero_statistics_scraped.csv` | *Web scraping* tabel HTML halaman `M6_World_Championship/Statistics` | CSV | Statistik 80 hero M6: pick, win, side, ban, pick+ban |
# | S3 | `raw_team_participants.json` | Ekstraksi bagian *Participants* halaman utama M6 & M7 | JSON | 45 entri tim peserta + negara/kualifikasi asal |
#
# Ketiganya berasal dari Liquipedia (lisensi CC-BY-SA 3.0) tetapi diambil dengan teknik, halaman, dan format berbeda. Skrip pengambilnya ada di `src/fetch_liquipedia.py`. Saat ingestion, parameter non-analitik (link VOD, nama caster, roster pemain, daftar ban per game) dibuang agar berkas tetap ringkas; tidak ada nilai pertandingan yang diubah.

# %%
import os, re, json, warnings
import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.svm import SVC
from sklearn.model_selection import cross_val_score
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                             roc_auc_score, roc_curve, confusion_matrix, brier_score_loss)
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.decomposition import PCA
from scipy import stats
from math import comb

warnings.filterwarnings("ignore", category=FutureWarning)
pd.set_option("display.width", 160)
pd.set_option("display.max_columns", 30)
sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams["figure.dpi"] = 110

RAW, CLEAN, FIG = "raw_data", "clean_data", "figures"
os.makedirs(CLEAN, exist_ok=True)
os.makedirs(FIG, exist_ok=True)
SEED = 42

def savefig(name):
    plt.savefig(os.path.join(FIG, name), dpi=200, bbox_inches="tight")

print("pandas", pd.__version__, "| numpy", np.__version__)

# %% [markdown]
# ## BAB II — PEMBERSIHAN & PROFILING DATA (RAW CLEANING)
#
# ### 2.1 Data Ingestion — memuat ketiga sumber mentah

# %%
with open(os.path.join(RAW, "raw_liquipedia_matches_wikitext.jsonl"), encoding="utf-8") as f:
    s1_raw = pd.DataFrame([json.loads(line) for line in f if line.strip()])

s2_raw = pd.read_csv(os.path.join(RAW, "raw_m6_hero_statistics_scraped.csv"))

with open(os.path.join(RAW, "raw_team_participants.json"), encoding="utf-8") as f:
    s3_meta = json.load(f)
s3_raw = pd.DataFrame(s3_meta["records"])

for name, df in [("S1 match wikitext", s1_raw), ("S2 hero stats", s2_raw), ("S3 participants", s3_raw)]:
    print(f"{name:18s}: {df.shape[0]:4d} baris x {df.shape[1]:2d} kolom")
print()
print(s1_raw.groupby("source_page").size().rename("jumlah_blok_series"))
print("\nContoh satu blok wikitext mentah (S1):\n")
print(s1_raw.loc[0, "wikitext"][:600])

# %% [markdown]
# ### 2.2 Parsing *wikitext* menjadi tabel game
# Setiap blok `{{Match}}` berisi beberapa `{{Map}}` (satu Map = satu game). Regex dipakai untuk menarik atribut tingkat series (format Bo, tanggal, tim) dan tingkat game (side, durasi, pemenang, 10 pick hero).

# %%
def kv(text, key):
    m = re.search(r"\|\s*" + re.escape(key) + r"\s*=\s*([^|\n]*)", text)
    return m.group(1).strip() if m else None

game_rows = []
for r in s1_raw.itertuples():
    w = r.wikitext
    opps = re.findall(r"opponent\d=\{\{TeamOpponent\|([^}]*)\}\}", w)
    for map_no, body in re.findall(r"\|map(\d)=\{\{Map(.*?)\}\}", w, flags=re.S):
        row = dict(source_page=r.source_page, block_no=r.block_no, bestof=kv(w, "bestof"),
                   date_raw=kv(w, "date"), team1_raw=opps[0], team2_raw=opps[1], map_no=int(map_no),
                   team1side=kv(body, "team1side"), team2side=kv(body, "team2side"),
                   length_raw=kv(body, "length"), winner=kv(body, "winner"), finished=kv(body, "finished"))
        for t in (1, 2):
            for h in range(1, 6):
                row[f"t{t}h{h}"] = kv(body, f"t{t}h{h}")
        game_rows.append(row)

games_raw = pd.DataFrame(game_rows)
print("Baris game hasil parsing:", len(games_raw))
games_raw.head(3)

# %% [markdown]
# ### 2.3 Profiling & audit data
# Pemeriksaan tipe data, struktur, statistik ringkas, nilai kosong, inkonsistensi, dan duplikasi pada ketiga sumber.

# %%
print("=== Tipe data tabel game (S1 setelah parsing) ===")
print(games_raw.dtypes.value_counts().to_string())
print("\n=== Missing values per kolom (S1) ===")
mv = games_raw.isna().sum()
print(mv[mv > 0].to_string())
print("\nNilai kolom 'finished':", games_raw["finished"].value_counts(dropna=False).to_dict())
print("Baris yang hero-nya kosong semua juga bertanda finished=skip:",
      bool((games_raw[games_raw["t1h1"].isna()]["finished"] == "skip").all()))

# %%
print("=== Profil S2 (statistik hero hasil scraping) ===")
s2_raw.info()
print("\nBaris terakhir (footer tabel HTML ikut ter-scrape):")
print(s2_raw.tail(2).to_string())
print("\nNilai '-' (tidak terdefinisi karena 0 pick) per kolom:")
print((s2_raw == "-").sum()[lambda s: s > 0].to_string())

# %%
print("=== Profil S3 (peserta) ===")
print(s3_raw.isna().sum().to_string())
print(s3_raw.groupby("tournament").size().to_string())

# %% [markdown]
# **Inkonsistensi string.** Nama tim dan hero ditulis bebas oleh editor wiki sehingga satu entitas punya banyak ejaan. Format tanggal dan zona waktu juga berbeda antara M6 (SGT, UTC+8) dan M7 (ICT, UTC+7).

# %%
raw_team_names = sorted(set(games_raw["team1_raw"]) | set(games_raw["team2_raw"]))
print(f"Variasi nama tim mentah: {len(raw_team_names)}")
print(raw_team_names)

hero_cols = [f"t{t}h{h}" for t in (1, 2) for h in range(1, 6)]
raw_heroes = sorted(set(pd.Series(games_raw[hero_cols].values.ravel()).dropna().str.strip()))
print(f"\nVariasi nama hero mentah: {len(raw_heroes)}")
print(raw_heroes)

print("\nPola format tanggal mentah (angka diganti #):")
print(games_raw["date_raw"].str.replace(r"\d", "#", regex=True).value_counts().to_string())

# %%
key_cols = ["source_page", "block_no", "map_no"]
print("Duplikat baris identik:", games_raw.duplicated().sum())
print("Duplikat kunci game (halaman, blok, map):", games_raw.duplicated(key_cols).sum())
dup_series = s1_raw.duplicated("wikitext").sum()
print("Duplikat blok series identik di S1:", dup_series)

# %% [markdown]
# **Ringkasan audit**
# - S1: 32 entri `{{Map|finished=skip}}`, yaitu game yang tidak dimainkan karena series sudah ditentukan. Semua kolom game-nya kosong (*missing* struktural).
# - S1: puluhan variasi nama tim (huruf kecil/besar, singkatan `btk`, `kbg`, `rrq`, `yg`, `srg.og`, tambahan `(vietnamese team)`) dan alias hero (`valen`, `gatot`, `luoyi`, `haya`, `yss`, dst.).
# - S1: tanggal bertipe teks dengan dua gaya penulisan (`November 28, 2024 - 14:00` dan `Jan 3,2026 - 14:00`), spasi ganda, serta dua zona waktu.
# - S2: kolom angka tersimpan sebagai teks berakhiran `%`, nilai `-` untuk rasio yang tidak terdefinisi, dan satu baris footer bukan data.
# - Tidak ada baris duplikat. Pemeriksaan tetap dijalankan dan langkah deduplikasi tetap dipasang sebagai pengaman bila data diambil ulang.

# %% [markdown]
# ### 2.4 Standardisasi & Cleansing
#
# **a. Penanganan missing value S1.** Game `finished=skip` tidak pernah dimainkan sehingga tidak ada nilai sebenarnya yang bisa diimputasi. Baris ini **dihapus**.

# %%
games = games_raw[games_raw["finished"].ne("skip")].drop(columns="finished").copy()
print(f"Dihapus {len(games_raw) - len(games)} game tidak dimainkan -> tersisa {len(games)} game")
print("Missing setelah penghapusan:", int(games.isna().sum().sum()))
games = games.drop_duplicates(subset=key_cols).reset_index(drop=True)

# %% [markdown]
# **b. Normalisasi nama hero.** Semua nama di-*lowercase* dan di-*strip*, lalu alias dipetakan ke nama resmi. `vale` tidak dipetakan ke Valentina karena Vale adalah hero tersendiri (S2 juga mencatat Vale terpisah).

# %%
HERO_ALIAS = {"arlot": "arlott", "bea": "beatrix", "bene": "benedetta", "ceci": "cecilion",
              "esme": "esmeralda", "fara": "faramis", "fred": "fredrinn", "gatot": "gatotkaca",
              "guin": "guinevere", "haya": "hayabusa", "hel": "helcurt", "iri": "irithel",
              "jaw": "jawhead", "luo": "luo yi", "luoyi": "luo yi", "mat": "mathilda",
              "mathil": "mathilda", "phove": "phoveus", "valen": "valentina", "wan": "wanwan",
              "yss": "yi sun-shin", "yuzhong": "yu zhong"}
for c in hero_cols:
    games[c] = games[c].str.strip().str.lower().replace(HERO_ALIAS)
clean_heroes = sorted(set(games[hero_cols].values.ravel()))
print(f"Hero unik: {len(raw_heroes)} variasi mentah -> {len(clean_heroes)} hero")

# %% [markdown]
# **c. Normalisasi entitas tim.** Nama dicocokkan ke daftar peserta resmi (S3) tanpa memedulikan huruf besar-kecil, lalu singkatan dipetakan manual. Dua kasus perlu ketelitian domain:
# - `onic` / `onic id` di M7 adalah **ONIC dari Indonesia**, bukan Fnatic ONIC PH (juara M6).
# - `aurora gaming` di M7 adalah tim **Aurora Gaming asal Turki** (lolos via MTC Turkiye), berbeda dari Aurora Gaming PH.

# %%
TEAM_ALIAS = {"btk": "BloodThirstyKings", "kbg": "KeepBest Gaming", "rrq": "RRQ Hoshi",
              "dfyg": "DianFengYaoGuai", "yg": "Yangon Galacticos", "srg.og": "Selangor Red Giants",
              "onic": "ONIC (ID)", "onic id": "ONIC (ID)", "aurora gaming": "Aurora Gaming (TR)",
              "guangzhou gaming": "GZG", "legion esports (vietnamese team)": "Legion Esports"}
official = {t.lower(): t for t in s3_raw["team"]}
official.update({"dfyg": "DianFengYaoGuai"})

def canon_team(name):
    key = re.sub(r"\s+", " ", str(name)).strip().lower()
    return TEAM_ALIAS.get(key, official.get(key, str(name).strip()))

for c in ["team1", "team2"]:
    games[c] = games[c + "_raw"].map(canon_team)
teams_in_games = sorted(set(games["team1"]) | set(games["team2"]))
print(f"Nama tim: {len(raw_team_names)} variasi mentah -> {len(teams_in_games)} tim kanonik")
print("Tim di game yang tidak ada di daftar peserta:", sorted(set(teams_in_games) - set(s3_raw["team"].map(canon_team))))

# %% [markdown]
# **d. Penyeragaman tanggal ke `YYYY-MM-DD` dan waktu ke UTC.** Zona `SGT`=UTC+8 dan `ICT`=UTC+7. Tanggal lokal venue (Kuala Lumpur UTC+8, Jakarta UTC+7) disimpan sebagai `match_date`.

# %%
TZ_OFFSET = {"SGT": 8, "ICT": 7}
DATE_RE = re.compile(r"([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})\s*-\s*(\d{1,2}):(\d{2})\s*\{\{[Aa]bbr/(\w+)")

def parse_date(s):
    m = DATE_RE.match(str(s).strip())
    if not m:
        return pd.NaT, pd.NaT
    mon, d, y, hh, mi, tz = m.groups()
    local = pd.to_datetime(f"{mon[:3]} {d} {y} {hh}:{mi}", format="%b %d %Y %H:%M")
    return local, local - pd.Timedelta(hours=TZ_OFFSET[tz])

parsed = games["date_raw"].map(parse_date)
games["start_local"] = [p[0] for p in parsed]
games["start_utc"] = [p[1] for p in parsed]
games["match_date"] = games["start_local"].dt.strftime("%Y-%m-%d")
print("Tanggal gagal diparse:", int(games["start_utc"].isna().sum()))
print(games[["date_raw", "match_date", "start_utc"]].drop_duplicates("date_raw").sample(5, random_state=SEED).to_string(index=False))

# %% [markdown]
# **e. Parsing durasi, orientasi Blue/Red, dan target.** Durasi `mm:ss` diubah ke menit desimal. Data juga diorientasikan dari sudut pandang tim Blue sehingga satu game = satu baris dengan target `blue_win`.

# %%
def to_minutes(s):
    mm, ss = str(s).strip().split(":")
    return int(mm) + int(ss) / 60

games["duration_min"] = games["length_raw"].map(to_minutes).round(2)
games["tournament"] = games["source_page"].str.extract(r"^(M\d)")[0]
games["stage"] = games["source_page"].str.split("/").str[1]
games["bestof"] = games["bestof"].astype(int)

blue_is_t1 = games["team1side"].str.strip().eq("blue")
winner = games["winner"].astype(int)
games["blue_team"] = np.where(blue_is_t1, games["team1"], games["team2"])
games["red_team"] = np.where(blue_is_t1, games["team2"], games["team1"])
games["blue_win"] = (((winner == 1) & blue_is_t1) | ((winner == 2) & ~blue_is_t1)).astype(int)
for side, first in [("blue", True), ("red", False)]:
    src = np.where(blue_is_t1 == first, 1, 2)
    for h in range(1, 6):
        games[f"{side}_h{h}"] = [games.at[i, f"t{s}h{h}"] for i, s in zip(games.index, src)]

games["series_id"] = games["source_page"].str.replace(" World Championship/", "-", regex=False).str.replace(" ", "") + "-B" + games["block_no"].astype(str).str.zfill(2)
games["game_id"] = games["series_id"] + "-G" + games["map_no"].astype(str)
games = games.sort_values(["start_utc", "map_no"]).reset_index(drop=True)
print(games[["game_id", "match_date", "blue_team", "red_team", "duration_min", "blue_win"]].head())

# %% [markdown]
# **f. Cleansing S2 (statistik hero).** Footer dibuang, `%` dihapus dan dikonversi ke numerik, `-` menjadi NaN. Win rate per side yang kosong (hero tidak pernah dipakai di side itu) **diimputasi** dengan win rate keseluruhan hero tersebut. Bila hero juga tidak pernah di-pick, diisi 50% sebagai prior netral. Kolom `*_imputed` mencatat baris yang diimputasi.

# %%
hero_stats = s2_raw[pd.to_numeric(s2_raw["rank"], errors="coerce").notna()].copy()
pct_cols = [c for c in hero_stats.columns if c.endswith("_wr") or c.endswith("_pct")]
for c in pct_cols:
    hero_stats[c] = pd.to_numeric(hero_stats[c].astype(str).str.rstrip("%").replace("-", np.nan), errors="coerce") / 100
num_cols = [c for c in hero_stats.columns if c not in pct_cols + ["hero"]]
hero_stats[num_cols] = hero_stats[num_cols].apply(pd.to_numeric).astype(int)
hero_stats["hero_key"] = hero_stats["hero"].str.strip().str.lower()

print("NaN sebelum imputasi:", hero_stats[["picks_wr", "blue_wr", "red_wr"]].isna().sum().to_dict())
for side in ["blue", "red"]:
    hero_stats[f"{side}_wr_imputed"] = hero_stats[f"{side}_wr"].isna()
    hero_stats[f"{side}_wr"] = hero_stats[f"{side}_wr"].fillna(hero_stats["picks_wr"]).fillna(0.5)
hero_stats["picks_wr_imputed"] = hero_stats["picks_wr"].isna()
hero_stats["picks_wr"] = hero_stats["picks_wr"].fillna(0.5)
print("NaN sesudah imputasi:", int(hero_stats[["picks_wr", "blue_wr", "red_wr"]].isna().sum().sum()))
hero_stats.describe().T[["mean", "std", "min", "max"]].round(3)

# %% [markdown]
# ### 2.5 Validasi silang antar-sumber (integrasi S1 ↔ S2)
# Jumlah pick tiap hero yang dihitung dari game hasil parsing S1 (M6) harus sama dengan tabel statistik hasil scraping S2. Kesamaan ini membuktikan parsing, normalisasi alias, dan penghapusan game `skip` sudah benar.

# %%
m6 = games[games["tournament"] == "M6"]
pick_cols = [f"{s}_h{h}" for s in ("blue", "red") for h in range(1, 6)]
parsed_picks = pd.Series(m6[pick_cols].values.ravel()).value_counts()
check = hero_stats.set_index("hero_key")[["picks_total"]].join(parsed_picks.rename("parsed_from_S1")).fillna(0)
mismatch = (check["picks_total"] != check["parsed_from_S1"]).sum()
print(f"Game M6 terparsing: {len(m6)} | total game menurut footer S2: 134")
print(f"Hero dicek: {len(check)} | selisih jumlah pick: {mismatch}")
print(f"Win rate Blue M6 dari S1: {m6['blue_win'].mean():.2%} | menurut footer S2: 45.52%")

# %% [markdown]
# ### 2.6 Integrasi (joining) dengan profil tim (S3)
# Region tim diturunkan dari bendera (M6) atau halaman kualifikasi (M7), lalu di-*merge* ke tabel game untuk kedua sisi.

# %%
REGION_RULES = [("Indonesia", "ID"), ("Philippines", "PH"), ("Malaysia", "MY"), ("Singapore", "SG"),
                ("Cambodia", "KH"), ("MENA", "MENA"), ("Myanmar", "MM"), ("Super League", "MM"),
                ("Continental", "EECA"), ("Turkiye", "TR"), ("LATAM", "LATAM"), ("China", "CN"),
                ("Vietnam", "VN"), ("Mekong", "MEKONG"), ("ESN", "MN"), ("Japan", "JP"), ("NACT", "NA")]

def region_of(qualifier):
    q = str(qualifier)
    for kw, code in REGION_RULES:
        if kw.lower() in q.lower():
            return code
    return "OTHER"

teams = s3_raw.assign(team=s3_raw["team"].map(canon_team), region=s3_raw["qualifier"].map(region_of))
teams = teams.drop_duplicates(["tournament", "team"])
teams["major_region"] = teams["region"].isin(["ID", "PH"]).astype(int)
print(teams.groupby("region").size().sort_values(ascending=False).to_string())

team_region = teams.drop_duplicates("team", keep="last").set_index("team")[["region", "major_region"]]
games = (games.merge(team_region.add_prefix("blue_"), left_on="blue_team", right_index=True, how="left")
              .merge(team_region.add_prefix("red_"), left_on="red_team", right_index=True, how="left"))
print("\nGame tanpa info region setelah merge:", int(games[["blue_region", "red_region"]].isna().any(axis=1).sum()))

# %% [markdown]
# ### 2.7 Deteksi outlier (univariat IQR & z-score) pada durasi game

# %%
q1, q3 = games["duration_min"].quantile([0.25, 0.75])
iqr = q3 - q1
low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
z = (games["duration_min"] - games["duration_min"].mean()) / games["duration_min"].std()
games["duration_outlier"] = ((games["duration_min"] < low) | (games["duration_min"] > high)).astype(int)
print(f"Batas IQR: [{low:.2f}, {high:.2f}] menit | outlier IQR: {games['duration_outlier'].sum()} | |z|>3: {(z.abs() > 3).sum()}")
print(games.loc[games["duration_outlier"] == 1, ["game_id", "blue_team", "red_team", "duration_min"]].to_string(index=False))

fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
sns.boxplot(x=games["duration_min"], ax=ax[0], color="#8fb3d9")
ax[0].axvline(high, color="#c0392b", ls="--", lw=1)
ax[0].set_title("Boxplot durasi game (garis merah = batas atas IQR)")
ax[0].set_xlabel("Durasi (menit)")
sns.histplot(games["duration_min"], bins=30, ax=ax[1], color="#8fb3d9")
ax[1].set_title("Distribusi durasi game")
ax[1].set_xlabel("Durasi (menit)")
plt.tight_layout(); savefig("outlier_duration.png"); plt.show()

# %% [markdown]
# **Keputusan penanganan:** outlier **dipertahankan dan diisolasi dengan flag** `duration_outlier`, tidak dihapus atau diubah. Ketujuh game itu tercatat resmi di Liquipedia (misalnya game 38 menit Team Spirit vs Yangon Galacticos di Knockout M7) dan durasi panjang adalah dinamika sah MLBB (*late game*). Durasi juga **tidak dipakai sebagai fitur klasifikasi** karena baru diketahui setelah game selesai. Pada clustering, durasi dipakai dalam bentuk **median** per tim yang tahan outlier.

# %% [markdown]
# ## BAB III — EKSPLORASI DATA & ANALISIS KORELASI
#
# ### 3.1 Feature engineering kronologis (tanpa kebocoran)
# Game diurutkan berdasarkan waktu mulai (UTC). Untuk setiap game, fitur dihitung **hanya dari game-game sebelumnya**, lalu statistik diperbarui setelah game selesai. Dengan begitu tidak ada informasi hasil game yang bocor ke fiturnya sendiri.
#
# | Fitur (Blue − Red) | Definisi |
# |---|---|
# | `elo_diff` | Selisih rating Elo (awal 1500, K=32) |
# | `wr_diff` | Selisih win rate historis yang dihaluskan Bayes: (menang+2,5)/(main+5) |
# | `draft_meta_diff` | Selisih rata-rata win rate historis 5 hero yang di-pick (dihaluskan) |
# | `hero_familiarity_diff` | Selisih seberapa sering tim sudah memakai hero yang sama sebelumnya (0–1) |
# | `experience_diff` | Selisih jumlah game yang sudah dimainkan di dataset |
# | `major_region_diff` | Selisih indikator region ID/PH (semua juara M1–M6, yaitu sebelum data uji, berasal dari ID/PH) |

# %%
def smooth(w, n, prior=0.5, m=5):
    return (w + prior * m) / (n + m)

elo, gp, gw, hp, hw, used = {}, {}, {}, {}, {}, {}
K = 32
feat_rows = []
for r in games.itertuples():
    b, rd = r.blue_team, r.red_team
    bh = [getattr(r, f"blue_h{h}") for h in range(1, 6)]
    rh = [getattr(r, f"red_h{h}") for h in range(1, 6)]
    eb, er = elo.get(b, 1500.0), elo.get(rd, 1500.0)
    fam = lambda t, hs: np.mean([min(used.get(t, {}).get(h, 0), 5) / 5 for h in hs])
    meta = lambda hs: np.mean([smooth(hw.get(h, 0), hp.get(h, 0)) for h in hs])
    feat_rows.append(dict(
        elo_diff=eb - er,
        wr_diff=smooth(gw.get(b, 0), gp.get(b, 0)) - smooth(gw.get(rd, 0), gp.get(rd, 0)),
        draft_meta_diff=meta(bh) - meta(rh),
        hero_familiarity_diff=fam(b, bh) - fam(rd, rh),
        experience_diff=gp.get(b, 0) - gp.get(rd, 0)))
    expected = 1 / (1 + 10 ** ((er - eb) / 400))
    elo[b] = eb + K * (r.blue_win - expected)
    elo[rd] = er - K * (r.blue_win - expected)
    for t, won, hs in [(b, r.blue_win, bh), (rd, 1 - r.blue_win, rh)]:
        gp[t] = gp.get(t, 0) + 1
        gw[t] = gw.get(t, 0) + won
        for h in hs:
            hp[h] = hp.get(h, 0) + 1
            hw[h] = hw.get(h, 0) + won
            used.setdefault(t, {})[h] = used.get(t, {}).get(h, 0) + 1

games = pd.concat([games, pd.DataFrame(feat_rows, index=games.index)], axis=1)
games["major_region_diff"] = games["blue_major_region"] - games["red_major_region"]
FEATURES_ALL = ["elo_diff", "wr_diff", "draft_meta_diff", "hero_familiarity_diff", "experience_diff", "major_region_diff"]
games[FEATURES_ALL + ["blue_win"]].describe().T.round(3)

# %% [markdown]
# ### 3.2 Reshaping: unpivot ke format tim-per-game, pivot hero, dan grouping

# %%
long_parts = []
for side, opp, win_val in [("blue", "red", 1), ("red", "blue", 0)]:
    part = games[["game_id", "series_id", "tournament", "stage", "match_date", "duration_min", f"{side}_team", f"{opp}_team", "blue_win"]
                 + [f"{side}_h{h}" for h in range(1, 6)]].copy()
    part.columns = ["game_id", "series_id", "tournament", "stage", "match_date", "duration_min", "team", "opponent", "blue_win"] + [f"h{h}" for h in range(1, 6)]
    part["side"] = side
    part["win"] = (part["blue_win"] == win_val).astype(int)
    long_parts.append(part.drop(columns="blue_win"))
team_games = pd.concat(long_parts, ignore_index=True)
print("Unpivot: ", games.shape, "->", team_games.shape, "(2 baris per game)")

hero_long = team_games.melt(id_vars=["tournament", "team", "win"], value_vars=[f"h{h}" for h in range(1, 6)], value_name="hero")
hero_pivot = hero_long.pivot_table(index="hero", columns="tournament", values="win", aggfunc="count", fill_value=0)
hero_pivot["total"] = hero_pivot.sum(axis=1)
print("\nPivot pick hero per turnamen (10 teratas):")
print(hero_pivot.sort_values("total", ascending=False).head(10).to_string())

side_summary = team_games.groupby(["tournament", "side"])["win"].mean().unstack().round(3)
print("\nWin rate per side per turnamen:\n", side_summary.to_string())

# %% [markdown]
# ### 3.3 Analisis korelasi & seleksi fitur
# Seleksi fitur **hanya memakai data latih M6**. Korelasi dengan target M7 tidak boleh ikut menentukan fitur, karena itu sama saja dengan mengintip data uji. Korelasi M7 ditampilkan di akhir hanya sebagai pembanding setelah fitur dikunci.

# %%
train_mask = games["tournament"] == "M6"
corr = games.loc[train_mask, FEATURES_ALL + ["blue_win"]].corr(method="pearson")
plt.figure(figsize=(7.5, 6))
mask = np.triu(np.ones_like(corr, dtype=bool), k=1)
sns.heatmap(corr, mask=mask, annot=True, fmt=".2f", cmap="RdBu_r", vmin=-1, vmax=1, square=True, cbar_kws={"shrink": 0.8})
plt.title("Matriks korelasi Pearson fitur pra-game vs blue_win (data latih M6)")
plt.tight_layout(); savefig("correlation_heatmap.png"); plt.show()

target_corr = corr["blue_win"].drop("blue_win").sort_values(key=abs, ascending=False)
print("Korelasi terhadap blue_win di M6:\n", target_corr.round(3).to_string())

pairs = [(a, b, corr.loc[a, b]) for i, a in enumerate(FEATURES_ALL) for b in FEATURES_ALL[i + 1:] if abs(corr.loc[a, b]) > 0.80]
dropped = set()
for a, b, rv in pairs:
    weaker = a if abs(target_corr[a]) < abs(target_corr[b]) else b
    dropped.add(weaker)
    print(f"Multikolinear: {a} ~ {b} (r={rv:.2f}) -> buang {weaker}")

# Pergeseran kovariat: dicek pada NILAI FITUR saja (diketahui sebelum game M7 dimainkan), tanpa label M7.
exp_shift = games.groupby("tournament")["experience_diff"].agg(["std", "min", "max"])
print("\nSebaran experience_diff per turnamen (tanpa label):\n", exp_shift.round(2).to_string())
dropped.add("experience_diff")
FEATURES = [f for f in FEATURES_ALL if f not in dropped]
print("Fitur terpilih:", FEATURES)

corr_m7 = games.loc[~train_mask, FEATURES_ALL + ["blue_win"]].corr()["blue_win"].drop("blue_win")
print("\nPembanding (tidak dipakai untuk seleksi) - korelasi di M7:\n", corr_m7.round(3).to_string())

# %% [markdown]
# **Keputusan seleksi.** `elo_diff` dan `wr_diff` sangat berkorelasi di M6 (r ≈ 0,95), jadi salah satunya dibuang. Di M6 keduanya hampir tidak berkorelasi dengan target, tetapi `wr_diff` sedikit lebih lemah, sehingga `wr_diff` yang dibuang. `experience_diff` dibuang karena pergeseran kovariat. Di M6 semua tim mulai dari nol game, sedangkan di M7 tim yang ikut M6 membawa puluhan game, sehingga rentang nilainya berubah total. Pengecekan ini hanya melihat nilai fitur M7 yang sudah diketahui sebelum game dimainkan, bukan hasil game M7. Korelasinya yang cukup kuat di M6 (r ≈ −0,30) juga sulit ditafsirkan sebagai sebab-akibat, karena jumlah game yang sudah dimainkan bergantung pada jalur bracket tim, bukan semata kekuatannya.

# %% [markdown]
# ### 3.4 Pembagian data, augmentasi cermin, dan normalisasi skala
# Data dibagi secara temporal: **M6 = data latih**, **M7 = data uji** (simulasi memproyeksikan turnamen berikutnya).
#
# **Augmentasi cermin (side-neutral).** Keuntungan side di MLBB ikut berubah mengikuti patch dan meta, sehingga proporsi side di satu turnamen (Red menang 54,5% di M6) tidak bisa diasumsikan berlaku di turnamen berikutnya. Karena itu model dibuat netral terhadap side sejak awal: setiap game latih juga dimasukkan dalam versi cerminnya. Blue dan Red ditukar, semua fitur selisih dikali −1, dan target dibalik. Hasilnya model hanya belajar dari perbedaan kekuatan tim dan draft. Augmentasi **hanya dilakukan pada data latih**. Data uji M7 tetap apa adanya. (Setelah backtest, terlihat side memang berbalik di M7: Blue menang 58,4%.)
#
# **Scaling.** Scaler **di-fit hanya pada data latih** lalu diterapkan ke data uji agar statistik data uji tidak bocor. StandardScaler (z-score) dan Min-Max dibandingkan di bawah. StandardScaler dipakai untuk model karena fitur selisih berpusat di nol dan bisa bernilai negatif.

# %%
train = games[games["tournament"] == "M6"].reset_index(drop=True)
test = games[games["tournament"] == "M7"].reset_index(drop=True)

mirror = train.copy()
mirror[FEATURES] = -mirror[FEATURES]
mirror["blue_win"] = 1 - mirror["blue_win"]
train_aug = pd.concat([train, mirror], ignore_index=True)
X_train, y_train, groups_train = train_aug[FEATURES], train_aug["blue_win"], train_aug["series_id"]
X_test, y_test = test[FEATURES], test["blue_win"]
print(f"Data latih asli {len(train)} game -> setelah augmentasi cermin {len(train_aug)} baris (proporsi target: {y_train.mean():.2f})")

std_scaler = StandardScaler().fit(X_train)
mm_scaler = MinMaxScaler().fit(X_train)
X_train_std = pd.DataFrame(std_scaler.transform(X_train), columns=FEATURES)
X_test_std = pd.DataFrame(std_scaler.transform(X_test), columns=FEATURES)
X_train_mm = pd.DataFrame(mm_scaler.transform(X_train), columns=FEATURES)

print(f"Train (M6): {len(train)} game ({len(train_aug)} baris teraugmentasi) | Test (M7): {len(test)} game")
print(pd.DataFrame({"mean_raw": X_train.mean(), "std_raw": X_train.std(),
                    "mean_z": X_train_std.mean(), "std_z": X_train_std.std(ddof=0),
                    "min_mm": X_train_mm.min(), "max_mm": X_train_mm.max()}).round(3).to_string())

fig, ax = plt.subplots(1, 3, figsize=(13, 4.2))
for a, data, title in zip(ax, [X_train, X_train_std, X_train_mm], ["Sebelum scaling", "StandardScaler (z-score)", "Min-Max [0,1]"]):
    sns.boxplot(data=data, orient="h", ax=a, color="#8fb3d9")
    a.set_title(title)
for a in ax[1:]:
    a.set_yticklabels([])
plt.tight_layout(); savefig("scaling_comparison.png"); plt.show()

# %% [markdown]
# ## BAB IV — ANALISIS LANJUTAN
#
# ### 4.1 Klasifikasi pemenang game
# Empat model dibandingkan dengan dua baseline sederhana: (1) selalu menebak Blue menang, dan (2) menebak tim dengan Elo lebih tinggi. Scaling dimasukkan ke `Pipeline` agar cross-validation juga bebas kebocoran. Cross-validation memakai 5 fold berbasis kelompok series (seperti GroupKFold, dengan pembagian fold eksplisit agar hasilnya sama di semua versi scikit-learn), sehingga game dari series yang sama (termasuk versi cerminnya) tidak terpecah ke fold latih dan validasi sekaligus. Ada empat baseline. **Selalu Red** adalah tebakan terbaik bila hanya memakai informasi M6 (Red lebih sering menang di M6). **Elo lebih tinggi** dan **aturan region** (tim ID/PH menang; bila sama-sama ID/PH atau sama-sama bukan, pilih Elo lebih tinggi) hanya memakai informasi pra-game. **Selalu Blue** memakai proporsi side M7 yang baru diketahui setelah turnamen, jadi baseline ini optimistis dan berfungsi sebagai batas atas yang sulit dikalahkan.

# %%
models = {
    "Logistic Regression": LogisticRegression(max_iter=1000, random_state=SEED),
    "Random Forest": RandomForestClassifier(n_estimators=300, max_depth=4, min_samples_leaf=5, random_state=SEED),
    "SVM (RBF)": SVC(kernel="rbf", C=1.0, random_state=SEED),
    "Gradient Boosting": GradientBoostingClassifier(n_estimators=100, max_depth=2, learning_rate=0.05, random_state=SEED),
}

def scores_of(pipe, X):
    return pipe.predict_proba(X)[:, 1] if hasattr(pipe, "predict_proba") else pipe.decision_function(X)

# Fold dibuat eksplisit (series diurutkan lalu dibagi bergilir ke 5 fold) agar hasil CV identik di semua versi scikit-learn.
series_order = {sid: i % 5 for i, sid in enumerate(sorted(groups_train.unique()))}
fold_of = groups_train.map(series_order).to_numpy()
cv = [(np.where(fold_of != k)[0], np.where(fold_of == k)[0]) for k in range(5)]
results, fitted, test_scores = [], {}, {}
for name, model in models.items():
    pipe = make_pipeline(StandardScaler(), model)
    cv_acc = cross_val_score(pipe, X_train, y_train, cv=cv, scoring="accuracy")
    pipe.fit(X_train, y_train)
    pred = pipe.predict(X_test)
    sc = scores_of(pipe, X_test)
    fitted[name], test_scores[name] = pipe, sc
    results.append({"Model": name, "CV Acc M6 (mean)": cv_acc.mean(), "CV Acc M6 (std)": cv_acc.std(),
                    "Test Acc M7": accuracy_score(y_test, pred), "Precision": precision_score(y_test, pred, zero_division=0),
                    "Recall": recall_score(y_test, pred, zero_division=0), "F1": f1_score(y_test, pred, zero_division=0),
                    "ROC-AUC": roc_auc_score(y_test, sc)})

base_blue = np.ones(len(y_test), dtype=int)
base_elo = (test["elo_diff"] > 0).astype(int)
results.append({"Model": "Baseline: selalu Blue", "Test Acc M7": accuracy_score(y_test, base_blue), "Precision": precision_score(y_test, base_blue),
                "Recall": 1.0, "F1": f1_score(y_test, base_blue), "ROC-AUC": 0.5})
results.append({"Model": "Baseline: Elo lebih tinggi", "Test Acc M7": accuracy_score(y_test, base_elo), "Precision": precision_score(y_test, base_elo),
                "Recall": recall_score(y_test, base_elo), "F1": f1_score(y_test, base_elo), "ROC-AUC": roc_auc_score(y_test, test["elo_diff"])})
base_red = np.zeros(len(y_test), dtype=int)
results.append({"Model": "Baseline: selalu Red (info M6)", "Test Acc M7": accuracy_score(y_test, base_red), "Precision": 0.0,
                "Recall": 0.0, "F1": 0.0, "ROC-AUC": 0.5})
base_region = np.where(test["major_region_diff"] > 0, 1, np.where(test["major_region_diff"] < 0, 0, base_elo)).astype(int)
results.append({"Model": "Baseline: aturan region + Elo", "Test Acc M7": accuracy_score(y_test, base_region), "Precision": precision_score(y_test, base_region),
                "Recall": recall_score(y_test, base_region), "F1": f1_score(y_test, base_region),
                "ROC-AUC": roc_auc_score(y_test, test["major_region_diff"] * 1000 + test["elo_diff"])})
perf = pd.DataFrame(results)
perf.round(3)

# %%
fig, ax = plt.subplots(figsize=(6.2, 5.2))
for name, sc in test_scores.items():
    fpr, tpr, _ = roc_curve(y_test, sc)
    ax.plot(fpr, tpr, lw=1.8, label=f"{name} (AUC={roc_auc_score(y_test, sc):.3f})")
ax.plot([0, 1], [0, 1], "k--", lw=1, label="Acak (AUC=0.5)")
ax.set_xlabel("False Positive Rate"); ax.set_ylabel("True Positive Rate")
ax.set_title("Kurva ROC pada data uji M7")
ax.legend(fontsize=8, loc="lower right")
plt.tight_layout(); savefig("roc_curves.png"); plt.show()

fig, axes = plt.subplots(1, 4, figsize=(15, 3.6))
for a, (name, pipe) in zip(axes, fitted.items()):
    cm = confusion_matrix(y_test, pipe.predict(X_test))
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", cbar=False, ax=a,
                xticklabels=["Red menang", "Blue menang"], yticklabels=["Red menang", "Blue menang"])
    a.set_title(name, fontsize=10); a.set_xlabel("Prediksi"); a.set_ylabel("Aktual")
plt.tight_layout(); savefig("confusion_matrices.png"); plt.show()

# %%
lr = fitted["Logistic Regression"].named_steps["logisticregression"]
rf = fitted["Random Forest"].named_steps["randomforestclassifier"]
imp = pd.DataFrame({"LR koefisien (terstandar)": lr.coef_[0], "RF importance": rf.feature_importances_}, index=FEATURES)
print(imp.sort_values("RF importance", ascending=False).round(3).to_string())

fig, ax = plt.subplots(1, 2, figsize=(11, 3.6))
imp["LR koefisien (terstandar)"].sort_values().plot.barh(ax=ax[0], color="#5b8cc4"); ax[0].set_title("Koefisien Logistic Regression"); ax[0].axvline(0, color="k", lw=0.8)
imp["RF importance"].sort_values().plot.barh(ax=ax[1], color="#5b8cc4"); ax[1].set_title("Feature importance Random Forest")
plt.tight_layout(); savefig("feature_importance.png"); plt.show()

# %% [markdown]
# ### 4.1b Uji signifikansi dan stabilitas
# Data uji hanya 137 game, sehingga selisih beberapa persen bisa terjadi karena kebetulan. Tiga pengujian dilakukan:
# - **Uji binomial satu sisi**: apakah akurasi lebih besar dari 50% (tebakan acak)?
# - **Uji McNemar (exact)**: apakah model berbeda nyata dari baseline "selalu Blue"? Uji ini hanya melihat game yang ditebak benar oleh salah satu pihak saja.
# - **Selang kepercayaan 95% ROC-AUC** dengan bootstrap 2.000 kali.

# %%
def mcnemar_exact(pred_a, pred_b, y):
    a, b = (pred_a == y), (pred_b == y)
    n01, n10 = int((a & ~b).sum()), int((~a & b).sum())
    return n01, n10, (stats.binomtest(min(n01, n10), n01 + n10, 0.5).pvalue if n01 + n10 else 1.0)

rng = np.random.default_rng(SEED)
boot_idx = [rng.integers(0, len(y_test), len(y_test)) for _ in range(2000)]
yv = y_test.to_numpy()
sig_rows = []
for name, pipe in fitted.items():
    pred = pipe.predict(X_test)
    k = int((pred == yv).sum())
    n01, n10, p_mc = mcnemar_exact(pred, base_blue, yv)
    sc = np.asarray(test_scores[name])
    aucs = [roc_auc_score(yv[i], sc[i]) for i in boot_idx if len(set(yv[i])) == 2]
    sig_rows.append({"Model": name, "Benar": f"{k}/{len(yv)}", "p (vs 50%)": stats.binomtest(k, len(yv), 0.5, alternative="greater").pvalue,
                     "Hanya model benar": n01, "Hanya 'selalu Blue' benar": n10, "p McNemar vs Blue": p_mc,
                     "AUC CI95 bawah": np.percentile(aucs, 2.5), "AUC CI95 atas": np.percentile(aucs, 97.5)})
significance = pd.DataFrame(sig_rows)
print(significance.round(4).to_string(index=False))
p_lr = fitted["Logistic Regression"].predict_proba(X_test)[:, 1]
print(f"\nBrier score LR: {brier_score_loss(y_test, p_lr):.4f} (tebakan konstan 0,5 = 0,2500)")

# Stabilitas terhadap seed untuk model berbasis pohon
seed_acc = {nm: [accuracy_score(y_test, make_pipeline(StandardScaler(), mk(s)).fit(X_train, y_train).predict(X_test)) for s in range(10)]
            for nm, mk in [("Random Forest", lambda s: RandomForestClassifier(n_estimators=300, max_depth=4, min_samples_leaf=5, random_state=s))]}
for nm, v in seed_acc.items():
    print(f"{nm}: akurasi M7 untuk 10 seed berbeda = {min(v):.3f}–{max(v):.3f}")

# Seberapa besar model bergantung pada fitur region?
tie = test["major_region_diff"].eq(0).to_numpy()
pred_lr = fitted["Logistic Regression"].predict(X_test)
print(f"\nGame M7 dengan region setara (major_region_diff = 0): {tie.sum()}/{len(tie)}")
print(f"Akurasi LR pada game region setara : {accuracy_score(yv[tie], pred_lr[tie]):.3f}")
print(f"Akurasi LR pada game region berbeda: {accuracy_score(yv[~tie], pred_lr[~tie]):.3f}")
region_dependency = {"tie_games": int(tie.sum()), "acc_tie": float(accuracy_score(yv[tie], pred_lr[tie])),
                     "acc_nontie": float(accuracy_score(yv[~tie], pred_lr[~tie]))}

# Ablasi augmentasi cermin (dilakukan setelah fitur dan model dikunci, hanya untuk dilaporkan)
no_mirror = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=SEED)).fit(train[FEATURES], train["blue_win"])
ablation_mirror = {"with": float(accuracy_score(y_test, pred_lr)), "without": float(accuracy_score(y_test, no_mirror.predict(X_test)))}
print(f"\nAblasi: akurasi LR dengan augmentasi cermin {ablation_mirror['with']:.3f} vs tanpa {ablation_mirror['without']:.3f}")

# %% [markdown]
# **Interpretasi.**
# - Pada data uji M7, ROC-AUC keempat model berada di kisaran 0,62–0,70. Tiga dari empat model **lebih baik nyata dari tebakan acak 50%** (uji binomial, p < 0,05). Gradient Boosting belum (p ≈ 0,09). Tetapi **tidak ada model yang berbeda nyata dari baseline "selalu Blue"** (p McNemar jauh di atas 0,05). Kesimpulan yang jujur: sinyalnya ada, tetapi lemah.
# - Selang kepercayaan AUC lebar karena data uji kecil. Batas bawahnya tetap di atas 0,5, artinya kemampuan model mengurutkan peluang menang lebih baik dari acak.
# - Model sangat bergantung pada `major_region_diff`. Pada game yang kedua timnya sama-sama ID/PH atau sama-sama non-ID/PH (mayoritas game M7), akurasinya jauh lebih rendah. Aturan sederhana "tim ID/PH menang, sisanya Elo" sudah setara dengan model.
# - Akurasi cross-validation di dalam M6 rendah, bahkan di bawah 50% untuk model pohon. Penyebabnya, sebagian besar game M6 dimainkan saat tim dan hero belum punya riwayat, sehingga nilai fiturnya masih nol. Hasil Random Forest juga berubah cukup besar bila seed diganti, tanda model terlalu fleksibel untuk data sekecil ini. Logistic Regression lebih stabil.
# - Augmentasi cermin terbukti penting: tanpa augmentasi, model mewarisi "Red diuntungkan" dari M6 dan akurasinya turun ke sekitar 50%.
# - Prediksi satu game esports dari informasi pra-game memang sulit, karena eksekusi, adaptasi draft, dan kondisi pemain tidak tercatat. Model ini sengaja tidak memakai fitur pasca-game (selisih turret, gold, lord). Fitur semacam itu baru diketahui setelah game selesai dan akan menghasilkan akurasi semu mendekati 100%.

# %% [markdown]
# ### 4.2 Clustering gaya bermain tim (K-Means)
# Unit analisis adalah **tim per turnamen** dengan minimal 5 game. Clustering hanya memakai fitur **gaya bermain**. Win rate tidak dipakai sebagai fitur, karena itu hasil, bukan gaya. Win rate baru dibandingkan antar-klaster setelah klaster terbentuk.
# - `median_duration`: median durasi game (tahan outlier)
# - `meta_conformity`: rata-rata *pick rate* turnamen dari hero yang dipilih tim (tinggi = mengikuti meta)
# - `hero_pool_5g`: jumlah hero unik pada **5 game pertama** tim dibagi 25 slot pick (tinggi = draft bervariasi)
#
# `hero_pool_5g` dipakai sebagai pengganti rasio sederhana "hero unik per game". Rasio sederhana itu berkorelasi r ≈ −0,88 dengan jumlah game, karena tim yang lolos jauh otomatis punya rasio kecil. Dengan menghitung dari 5 game pertama, semua tim dibandingkan dengan jumlah game yang sama.

# %%
pick_rate = {t: (pd.Series(d[[f"h{h}" for h in range(1, 6)]].values.ravel()).value_counts() / d["game_id"].nunique())
             for t, d in team_games.groupby("tournament")}
team_games["meta_score"] = [np.mean([pick_rate[t][getattr(r, f"h{h}")] for h in range(1, 6)])
                            for t, r in zip(team_games["tournament"], team_games.itertuples())]
profiles = team_games.groupby(["tournament", "team"]).agg(
    games=("win", "size"), win_rate=("win", "mean"), median_duration=("duration_min", "median"),
    meta_conformity=("meta_score", "mean"))
profiles["hero_pool_ratio"] = team_games.groupby(["tournament", "team"]).apply(
    lambda d: pd.unique(d[[f"h{h}" for h in range(1, 6)]].values.ravel()).size / len(d))
team_games["_order"] = team_games.sort_values(["match_date", "game_id"]).groupby(["tournament", "team"]).cumcount()
profiles["hero_pool_5g"] = team_games[team_games["_order"] < 5].groupby(["tournament", "team"]).apply(
    lambda d: pd.unique(d[[f"h{h}" for h in range(1, 6)]].values.ravel()).size / 25)
team_games = team_games.drop(columns="_order")
profiles = profiles[profiles["games"] >= 5].reset_index()
print("Korelasi dengan jumlah game: hero_pool_ratio lama r =", round(profiles["games"].corr(profiles["hero_pool_ratio"]), 2),
      "| hero_pool_5g baru r =", round(profiles["games"].corr(profiles["hero_pool_5g"]), 2))
CL_FEATS = ["median_duration", "meta_conformity", "hero_pool_5g"]
# Standardisasi DI DALAM tiap turnamen: meta dan tempo M7 berbeda dari M6 (game M7 rata-rata lebih lama),
# sehingga standardisasi global hanya akan memisahkan M6 dari M7. Gaya tim dinilai relatif terhadap peserta lain di turnamen yang sama.
Z_df = profiles.groupby("tournament")[CL_FEATS].transform(lambda x: (x - x.mean()) / x.std(ddof=0))
Z = Z_df.to_numpy()
print("Jumlah profil tim-turnamen:", len(profiles))

ks = range(2, 8)
inertia, sil = [], []
for k in ks:
    km = KMeans(n_clusters=k, random_state=SEED, n_init=20).fit(Z)
    inertia.append(km.inertia_); sil.append(silhouette_score(Z, km.labels_))
fig, ax = plt.subplots(1, 2, figsize=(10, 3.4))
ax[0].plot(list(ks), inertia, "o-"); ax[0].set_title("Elbow (inertia)"); ax[0].set_xlabel("k")
ax[1].plot(list(ks), sil, "o-", color="#c0392b"); ax[1].set_title("Silhouette score"); ax[1].set_xlabel("k")
plt.tight_layout(); savefig("kmeans_elbow_silhouette.png"); plt.show()
print(pd.DataFrame({"k": list(ks), "inertia": inertia, "silhouette": sil}).round(3).to_string(index=False))

# %% [markdown]
# Fitur distandardisasi **di dalam tiap turnamen**. Tanpa langkah ini, klaster hanya akan memisahkan M6 dari M7, karena game M7 rata-rata lebih lama dan pick rate dihitung per turnamen. **k=3** dipilih karena silhouette-nya tertinggi untuk k ≤ 6 dan elbow mulai melandai di sana. k=7 hanya sedikit lebih tinggi, tetapi menghasilkan klaster berisi 4–8 profil yang terlalu kecil untuk ditafsirkan. Silhouette sekitar 0,29 tetap tergolong lemah, jadi batas antar-kelompok tidak tegas. Ciri klaster dibaca dari rata-rata z-score: positif berarti di atas rata-rata peserta turnamen yang sama.

# %%
K_OPT = 3
km = KMeans(n_clusters=K_OPT, random_state=SEED, n_init=20).fit(Z)
profiles["cluster"] = km.labels_
centroids = profiles.groupby("cluster")[CL_FEATS + ["win_rate", "games"]].mean()
centroids_z = Z_df.groupby(profiles["cluster"]).mean()
order = centroids["win_rate"].sort_values(ascending=False).index
overall = profiles[CL_FEATS + ["win_rate"]].mean()

def describe_cluster(c):
    row = centroids_z.loc[c]
    tag = ["draft mengikuti meta" if row.meta_conformity > 0 else "draft di luar meta",
           "pool hero ramping" if row.hero_pool_5g < 0 else "pool hero lebar",
           "game lebih cepat" if row.median_duration < 0 else "game lebih lama"]
    return ", ".join(tag)

names = {c: f"Klaster {i + 1}" for i, c in enumerate(order)}
profiles["cluster_name"] = profiles["cluster"].map(names)
profiles["cluster_desc"] = profiles["cluster"].map(describe_cluster)
summary_cl = centroids.loc[order].assign(nama=[names[c] for c in order], ciri=[describe_cluster(c) for c in order],
                                         anggota=[(profiles.loc[profiles.cluster == c, "team"] + " (" + profiles.loc[profiles.cluster == c, "tournament"] + ")").tolist() for c in order])
print(summary_cl[["nama", "ciri"] + CL_FEATS + ["win_rate", "games"]].round(3).to_string(index=False))
anova_wr = stats.kruskal(*[profiles.loc[profiles.cluster == c, "win_rate"] for c in order])
print(f"\nApakah win rate berbeda antar-klaster? Kruskal-Wallis H = {anova_wr.statistic:.2f}, p = {anova_wr.pvalue:.3f}")
for _, r in summary_cl.iterrows():
    print(f"\n{r['nama']} ({len(r['anggota'])} profil tim-turnamen): {', '.join(r['anggota'])}")

pca = PCA(n_components=2, random_state=SEED).fit(Z)
P = pca.transform(Z)
plt.figure(figsize=(8.5, 5.5))
palette = dict(zip([names[c] for c in order], ["#2e86c1", "#e67e22", "#7f8c8d"]))
sns.scatterplot(x=P[:, 0], y=P[:, 1], hue=profiles["cluster_name"], hue_order=[names[c] for c in order], palette=palette, s=70, edgecolor="k", linewidth=0.4)
for (x, y), lab, tour in zip(P, profiles["team"], profiles["tournament"]):
    if lab in ("Fnatic ONIC PH", "Aurora Gaming PH", "Team Liquid ID", "Alter Ego", "Selangor Red Giants", "Team Spirit"):
        plt.annotate(f"{lab} ({tour})", (x, y), fontsize=7, xytext=(4, 3), textcoords="offset points")
plt.xlabel(f"PC1 ({pca.explained_variance_ratio_[0]:.0%})"); plt.ylabel(f"PC2 ({pca.explained_variance_ratio_[1]:.0%})")
plt.title(f"Proyeksi PCA profil gaya bermain tim per turnamen (K-Means, k={K_OPT})")
plt.legend(title="", fontsize=8)
plt.tight_layout(); savefig("team_clusters_pca.png"); plt.show()

# %% [markdown]
# **Interpretasi clustering.** Klaster dibentuk murni dari gaya draft dan tempo game. Win rate antar-klaster lalu diuji dengan Kruskal-Wallis. Bila p > 0,05, artinya **gaya bermain saja tidak menentukan sukses**: tim kuat dan tim lemah bisa punya gaya yang mirip. Win rate sengaja tidak dijadikan fitur: kalau ikut dipakai, klaster "tim kuat" akan terbentuk dengan sendirinya dan tidak lagi menggambarkan gaya bermain.

# %% [markdown]
# ## BAB V — UJI PROYEKSI PADA M7 (BACKTEST)
# Model Logistic Regression yang dilatih di M6 dipakai untuk memprediksi setiap game M7. LR dipilih **sebelum melihat hasil uji**, karena menghasilkan probabilitas yang terkalibrasi, koefisiennya mudah dijelaskan, dan paling stabil di antara keempat model. Peluang tim_1 menang satu game diambil dari rata-rata probabilitas game dalam series itu, lalu dikonversi menjadi peluang memenangkan series Bo-n dengan rumus binomial negatif:
#
# $P(\text{series}) = \sum_{k=0}^{w-1} \binom{w-1+k}{k}\, p^{w}(1-p)^{k}$, dengan $w = \lceil n/2 \rceil$ kemenangan yang dibutuhkan.
#
# Rumus ini mengasumsikan setiap game independen dengan peluang yang sama. Tabel di bawah menampilkan 14 series Knockout.

# %%
best = fitted["Logistic Regression"]
test["p_blue_win"] = best.predict_proba(X_test)[:, 1]
test["pred_winner"] = np.where(test["p_blue_win"] >= 0.5, test["blue_team"], test["red_team"])
test["actual_winner"] = np.where(test["blue_win"] == 1, test["blue_team"], test["red_team"])
test["correct"] = (test["pred_winner"] == test["actual_winner"]).astype(int)

def p_series(p, bestof):
    need = bestof // 2 + 1
    return sum(comb(need - 1 + k, k) * p ** need * (1 - p) ** k for k in range(need))

def series_view(d):
    t1, t2 = d["team1"].iloc[0], d["team2"].iloc[0]
    p_t1 = np.where(d["blue_team"] == t1, d["p_blue_win"], 1 - d["p_blue_win"]).mean()
    w_t1 = (d["actual_winner"] == t1).sum(); w_t2 = (d["actual_winner"] == t2).sum()
    return pd.Series({"tanggal": d["match_date"].iloc[0], "tim_1": t1, "tim_2": t2, "skor": f"{w_t1}-{w_t2}",
                      "P(tim_1 menang game)": round(p_t1, 3), "P(tim_1 menang series)": round(p_series(p_t1, int(d["bestof"].iloc[0])), 3),
                      "prediksi": t1 if p_t1 >= 0.5 else t2,
                      "aktual": t1 if w_t1 > w_t2 else t2})

ko = test[test["stage"] == "Knockout Stage"]
series_pred = ko.groupby("series_id").apply(series_view).reset_index()
series_pred["benar"] = (series_pred["prediksi"] == series_pred["aktual"]).astype(int)
print(series_pred.drop(columns="series_id").to_string(index=False))
all_series = test.groupby("series_id").apply(series_view)
print(f"\nAkurasi tingkat game M7 : {test['correct'].mean():.1%} ({test['correct'].sum()}/{len(test)})")
print(f"Akurasi series Knockout : {series_pred['benar'].mean():.1%} ({series_pred['benar'].sum()}/{len(series_pred)})")
print(f"Akurasi series seluruh M7: {(all_series['prediksi'] == all_series['aktual']).mean():.1%} ({(all_series['prediksi'] == all_series['aktual']).sum()}/{len(all_series)})")

# %% [markdown]
# ### 5.1 Menyimpan data bersih (clean data)

# %%
clean_games_cols = ["game_id", "series_id", "tournament", "stage", "bestof", "map_no", "match_date", "start_utc",
                    "blue_team", "red_team", "blue_region", "red_region", "duration_min", "duration_outlier", "blue_win"] + \
                   [f"{s}_h{h}" for s in ("blue", "red") for h in range(1, 6)]
games[clean_games_cols].to_csv(os.path.join(CLEAN, "clean_games.csv"), index=False)
team_games.drop(columns="meta_score").to_csv(os.path.join(CLEAN, "clean_team_games_long.csv"), index=False)
games[["game_id", "tournament", "match_date", "blue_team", "red_team"] + FEATURES_ALL + ["blue_win"]].to_csv(os.path.join(CLEAN, "clean_model_features.csv"), index=False)
pd.concat([X_train_std.assign(split="train_M6", mirrored=np.repeat([0, 1], len(train)), blue_win=y_train.values, game_id=train_aug["game_id"].values),
           X_test_std.assign(split="test_M7", mirrored=0, blue_win=y_test.values, game_id=test["game_id"].values)]).to_csv(os.path.join(CLEAN, "clean_model_features_scaled.csv"), index=False)
hero_stats.drop(columns="rank").to_csv(os.path.join(CLEAN, "clean_m6_hero_stats.csv"), index=False)
teams[["tournament", "team", "region", "major_region", "qualifier"]].to_csv(os.path.join(CLEAN, "clean_teams.csv"), index=False)
profiles.to_csv(os.path.join(CLEAN, "clean_team_profiles_clusters.csv"), index=False)
test[["game_id", "match_date", "stage", "blue_team", "red_team", "p_blue_win", "pred_winner", "actual_winner", "correct"]].to_csv(os.path.join(CLEAN, "m7_game_predictions.csv"), index=False)
series_pred.to_csv(os.path.join(CLEAN, "m7_knockout_series_predictions.csv"), index=False)

summary = {
    "raw": {"s1_series_blocks": int(len(s1_raw)), "s1_map_entries": int(len(games_raw)), "s2_hero_rows": int(len(s2_raw)), "s3_team_rows": int(len(s3_raw))},
    "cleaning": {"unplayed_maps_removed": int(len(games_raw) - len(games)), "games_clean": int(len(games)),
                 "games_m6": int(len(train)), "games_m7": int(len(test)), "team_name_variants": len(raw_team_names),
                 "teams_canonical": len(teams_in_games), "hero_name_variants": len(raw_heroes), "heroes_canonical": len(clean_heroes),
                 "hero_pick_mismatch_vs_scraped": int(mismatch), "duration_iqr_bounds": [round(low, 2), round(high, 2)],
                 "duration_outliers": int(games["duration_outlier"].sum()), "duplicates": int(games_raw.duplicated(key_cols).sum())},
    "blue_winrate": {"M6": round(float(train["blue_win"].mean()), 4), "M7": round(float(test["blue_win"].mean()), 4)},
    "correlation_with_target": {k: round(float(v), 4) for k, v in target_corr.items()},
    "dropped_features": sorted(dropped), "features": FEATURES,
    "classification": perf.round(4).replace({np.nan: None}).to_dict(orient="records"),
    "correlation_with_target_m7_reference": {k: round(float(v), 4) for k, v in corr_m7.items()},
    "significance": significance.round(4).to_dict(orient="records"),
    "brier_lr": round(float(brier_score_loss(y_test, p_lr)), 4),
    "rf_seed_range": [round(min(seed_acc["Random Forest"]), 4), round(max(seed_acc["Random Forest"]), 4)],
    "region_dependency": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in region_dependency.items()},
    "ablation_mirror": {k: round(v, 4) for k, v in ablation_mirror.items()},
    "clustering": {"k": K_OPT, "silhouette_by_k": {int(k): round(float(s), 4) for k, s in zip(ks, sil)},
                   "clusters": [{"name": r["nama"], "desc": r["ciri"], "members": r["anggota"],
                                 **{f: round(float(r[f]), 4) for f in CL_FEATS + ["win_rate", "games"]}} for _, r in summary_cl.iterrows()],
                   "features": CL_FEATS, "kruskal_winrate_p": round(float(anova_wr.pvalue), 4),
                   "hero_pool_ratio_corr_games": round(float(profiles["games"].corr(profiles["hero_pool_ratio"])), 3),
                   "hero_pool_5g_corr_games": round(float(profiles["games"].corr(profiles["hero_pool_5g"])), 3),
                   "pca_explained": [round(float(v), 4) for v in pca.explained_variance_ratio_]},
    "m7_backtest": {"game_acc": round(float(test["correct"].mean()), 4),
                    "knockout_series_acc": round(float(series_pred["benar"].mean()), 4),
                    "knockout_series_correct": int(series_pred["benar"].sum()), "knockout_series_total": int(len(series_pred)),
                    "all_series_acc": round(float((all_series["prediksi"] == all_series["aktual"]).mean()), 4)},
}
with open(os.path.join(CLEAN, "summary_stats.json"), "w", encoding="utf-8") as f:
    json.dump(summary, f, indent=2, ensure_ascii=False, default=str)
print("Berkas clean_data:", sorted(os.listdir(CLEAN)))
print("Berkas figures   :", sorted(os.listdir(FIG)))

# %% [markdown]
# ## BAB VI — KESIMPULAN & PEMBAGIAN KONTRIBUSI
#
# ### 6.1 Kesimpulan
# 1. **Integrasi tiga sumber berhasil dan tervalidasi.** Parsing *wikitext* (S1) menghasilkan 271 game yang benar-benar dimainkan (134 M6, 137 M7). Jumlah pick seluruh 80 hero M6 sama persis dengan tabel statistik S2, dan win rate Blue M6 (45,52%) cocok dengan footer S2.
# 2. **Masalah kualitas data nyata ditangani**: 32 game tidak dimainkan dihapus, puluhan variasi nama tim dan hero distandardisasi (termasuk pembedaan ONIC ID vs Fnatic ONIC PH dan Aurora Gaming PH vs Aurora Gaming TR), dua format tanggal dan dua zona waktu diseragamkan ke `YYYY-MM-DD`/UTC, kolom persentase S2 dikonversi, dan nilai kosong diimputasi.
# 3. **Outlier durasi** (7 game di atas batas IQR) dipertahankan dengan flag karena merupakan kejadian sah, dan tidak dipakai sebagai fitur prediksi.
# 4. **Prediksi game dari informasi pra-game itu sulit; sinyalnya ada tetapi lemah.** Dengan seleksi fitur yang hanya memakai M6 dan augmentasi cermin, tiga dari empat model yang dilatih pada M6 lebih baik nyata dari tebakan acak pada 137 game M7. Tetapi tidak ada model yang berbeda nyata dari baseline "selalu Blue", dan sinyalnya terutama berasal dari region tim (ID/PH vs lainnya). Di tingkat series Knockout, Grand Final (Aurora Gaming PH 4–0 Alter Ego) tidak tertebak.
# 5. **Clustering gaya bermain** (durasi, kepatuhan meta, pool hero 5 game pertama) menghasilkan tiga kelompok dengan struktur lemah (silhouette ±0,29). Gaya bermain saja tidak cukup membedakan tim juara dari tim lain.
#
# ### 6.2 Keterbatasan & saran
# - Data kecil (271 game, 137 game uji), sehingga selisih akurasi beberapa persen belum bisa dibedakan dari kebetulan.
# - 17 dari 22 tim M7 tidak ikut M6, sehingga fitur historis mereka mulai dari nol. Hasil liga regional (MPL ID/PH/MY, MSC) sebelum turnamen bisa mengisi riwayat ini.
# - Liquipedia tidak menyediakan statistik dalam game (gold, kill, objektif) untuk semua game. Data roster pemain dan urutan pick/ban lengkap berpotensi memperkuat model.
# - Konversi peluang game ke peluang series mengasumsikan game saling independen, padahal adaptasi draft antar-game dalam satu series itu nyata.
#
# ### 6.3 Pembagian kontribusi anggota
# | No | Nama / NIM | Peran | Bukti luaran |
# |---|---|---|---|
# | 1 | Muhammad Akmal Abiyu / 25031554100 | Data engineer: akuisisi API & scraping Liquipedia, parsing wikitext, integrasi sumber | `src/fetch_liquipedia.py`, BAB II.1–II.2, II.6 |
# | 2 | Rajendra Alif Abhyasa Cahyono / 25031554137 | Data quality: audit, cleansing alias tim/hero, tanggal & zona waktu, validasi silang, outlier, slide | BAB II.3–II.5, II.7, berkas PPTX |
# | 3 | Dentar Muhammad Ababilla / 25031554277 | Feature engineering & ML: fitur kronologis, korelasi, scaling, klasifikasi, clustering, backtest M7 | BAB III–V, `clean_data/`, `figures/` |

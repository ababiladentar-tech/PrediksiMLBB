// Menyusun Presentasi_Project_Akhir_Data_Wrangling_Kelompok5.pptx dari hasil notebook.
// Angka dibaca dari clean_data/summary_stats.json dan gambar dari figures/.
// Jalankan dari root proyek:  node src/build_presentation.js   (butuh: npm install pptxgenjs)
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.join(__dirname, "..");
const S = JSON.parse(fs.readFileSync(path.join(ROOT, "clean_data", "summary_stats.json"), "utf8"));
const FIG = (f) => path.join(ROOT, "figures", f);
const OUT = path.join(ROOT, "Presentasi_Project_Akhir_Data_Wrangling_Kelompok5.pptx");

const NAVY = "14213D", GOLD = "FCA311", INK = "1F2937", MUTED = "5B6472", LIGHT = "EEF1F6", WHITE = "FFFFFF";
const HEAD = "Cambria", BODY = "Calibri";
const pct = (x) => (x * 100).toFixed(1).replace(".", ",") + "%";
const dec = (x, d = 3) => x.toFixed(d).replace(".", ",");

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";
pres.author = "Kelompok 5 (25Inter)";
pres.title = "Project Akhir Data Wrangling Kelompok 5";
pres.theme = { headFontFace: HEAD, bodyFontFace: BODY };

pres.defineSlideMaster({
  title: "CONTENT", background: { color: WHITE },
  objects: [{ text: { text: "Kelompok 5 · Data Wrangling · S1 Sains Data UNESA", options: { x: 0.5, y: 5.25, w: 6, h: 0.25, fontFace: BODY, fontSize: 9, color: MUTED, isTextBox: true } } }],
  slideNumber: { x: 9.0, y: 5.25, w: 0.5, h: 0.25, fontFace: BODY, fontSize: 9, color: MUTED, align: "right" },
});
pres.defineSlideMaster({ title: "DARK", background: { color: NAVY } });

function title(slide, t) {
  slide.addText(t, { x: 0.5, y: 0.3, w: 9, h: 0.6, fontFace: HEAD, fontSize: 26, bold: true, color: NAVY, margin: 0, isTextBox: true });
}
function stat(slide, x, y, w, big, label, dark = false) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 1.15, fill: { color: dark ? "1E2F55" : LIGHT }, rectRadius: 0.08, line: { color: dark ? "1E2F55" : LIGHT } });
  slide.addText(big, { x: x + 0.15, y: y + 0.08, w: w - 0.3, h: 0.6, fontFace: HEAD, fontSize: 28, bold: true, color: dark ? GOLD : NAVY, margin: 0, isTextBox: true });
  slide.addText(label, { x: x + 0.15, y: y + 0.66, w: w - 0.3, h: 0.42, fontFace: BODY, fontSize: 11, color: dark ? "D6DCE8" : MUTED, margin: 0, valign: "top", isTextBox: true });
}
function bullets(slide, items, x, y, w, h, size = 14, color = INK) {
  slide.addText(items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1, paraSpaceAfter: 6 } })),
    { x, y, w, h, fontFace: BODY, fontSize: size, color, valign: "top", margin: 0.02, isTextBox: true });
}
function img(slide, file, x, y, w, maxH) {
  const buf = fs.readFileSync(FIG(file));
  const W = buf.readUInt32BE(16), H = buf.readUInt32BE(20);
  let ww = w, hh = (w * H) / W;
  if (hh > maxH) { hh = maxH; ww = (maxH * W) / H; }
  slide.addImage({ path: FIG(file), x: x + (w - ww) / 2, y, w: ww, h: hh });
}

const c = S.cleaning, cls = S.classification, bt = S.m7_backtest;
const models = cls.filter((m) => !m.Model.startsWith("Baseline"));
const best = models.reduce((a, b) => (b["Test Acc M7"] > a["Test Acc M7"] ? b : a));

// 1. Judul
let s = pres.addSlide({ masterName: "DARK" });
s.addText("Project Akhir Data Wrangling · Semester Gasal 2026/2027", { x: 0.6, y: 0.45, w: 8.8, h: 0.35, fontFace: BODY, fontSize: 13, color: GOLD, margin: 0, isTextBox: true });
s.addText("Prediksi Kemenangan Game dan Segmentasi Gaya Bermain Tim Pro MLBB", { x: 0.6, y: 0.9, w: 8.8, h: 1.1, fontFace: HEAD, fontSize: 30, bold: true, color: WHITE, margin: 0, isTextBox: true });
s.addText("Integrasi multi-sumber data Liquipedia M6 World Championship dengan uji proyeksi pada M7", { x: 0.6, y: 2.05, w: 8.8, h: 0.4, fontFace: BODY, fontSize: 15, color: "D6DCE8", margin: 0, isTextBox: true });
const ident = [["Nama", "NIM", "Kelas", "Kelompok"], ["Muhammad Akmal Abiyu", "25031554100", "25Inter", "Kelompok 5"],
  ["Rajendra Alif Abhyasa Cahyono", "25031554137", "25Inter", "Kelompok 5"], ["Dentar Muhammad Ababilla", "25031554277", "25Inter", "Kelompok 5"]];
s.addTable(ident.map((r, i) => r.map((v) => ({ text: v, options: { bold: i === 0, color: i === 0 ? NAVY : WHITE, fill: { color: i === 0 ? GOLD : "1E2F55" } } }))),
  { x: 0.6, y: 2.85, w: 8.8, colW: [3.6, 1.9, 1.5, 1.8], fontFace: BODY, fontSize: 12, border: { type: "solid", pt: 0.5, color: NAVY }, rowH: 0.36 });
s.addText("S1 Sains Data · FMIPA Universitas Negeri Surabaya", { x: 0.6, y: 4.75, w: 8.8, h: 0.3, fontFace: BODY, fontSize: 11, color: "D6DCE8", margin: 0, isTextBox: true });
s.addNotes("Perkenalkan anggota dan judul. Topik: memprediksi pemenang game dan mengelompokkan gaya bermain tim MLBB dari data Liquipedia, lalu menguji proyeksinya pada M7.");

// 2. Latar belakang
s = pres.addSlide({ masterName: "CONTENT" });
title(s, "Data turnamen tersedia, tetapi berantakan");
bullets(s, ["M6 (Kuala Lumpur, Nov–Des 2024): Fnatic ONIC PH juara, 4–1 atas Team Liquid ID",
  "M7 (Jakarta, Jan 2026): Aurora Gaming PH juara, 4–0 atas Alter Ego",
  "Data resmi ada di Liquipedia, tetapi tersebar di banyak halaman dalam format wikitext",
  "Tujuan: data bersih dan tervalidasi, model tanpa kebocoran, clustering gaya bermain, backtest pada M7"], 0.5, 1.15, 5.2, 3.8);
stat(s, 6.1, 1.15, 3.4, String(c.games_clean), `game dimainkan (${c.games_m6} M6 + ${c.games_m7} M7)`);
stat(s, 6.1, 2.45, 3.4, String(c.teams_canonical), "tim dari dua turnamen");
stat(s, 6.1, 3.75, 3.4, String(c.heroes_canonical), "hero yang pernah di-pick");
s.addNotes("Urgensi: analisis peluang menang sering dari opini. Datanya ada, tetapi perlu wrangling serius sebelum bisa dipakai.");

// 3. Sumber data
s = pres.addSlide({ masterName: "CONTENT" });
title(s, "Tiga sumber mentah, tiga teknik akuisisi");
const src = [["S1 · REST API", "MediaWiki ?action=raw", `${S.raw.s1_series_blocks} blok series wikitext (JSONL): tanggal, tim, side, durasi, pemenang, 10 pick hero per game`],
  ["S2 · Scraping via API", "HTML tabel Statistics M6 lewat action=parse + BeautifulSoup", "Statistik 80 hero M6 (CSV): pick, win, side, ban"],
  ["S3 · Ekstraksi", "Bagian Participants M6 & M7", `${S.raw.s3_team_rows} entri tim peserta (JSON): negara dan kualifikasi asal`]];
src.forEach(([h, sub, body], i) => {
  const x = 0.5 + i * 3.07;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.2, w: 2.87, h: 3.3, fill: { color: LIGHT }, line: { color: LIGHT }, rectRadius: 0.08 });
  s.addText(h, { x: x + 0.2, y: 1.35, w: 2.5, h: 0.45, fontFace: HEAD, fontSize: 18, bold: true, color: NAVY, margin: 0, isTextBox: true });
  s.addText(sub, { x: x + 0.2, y: 1.8, w: 2.5, h: 0.5, fontFace: BODY, fontSize: 12, italic: true, color: MUTED, margin: 0, valign: "top", isTextBox: true });
  s.addText(body, { x: x + 0.2, y: 2.4, w: 2.5, h: 1.9, fontFace: BODY, fontSize: 14, color: INK, margin: 0, valign: "top", isTextBox: true });
});
s.addText("Sumber: Liquipedia Mobile Legends wiki (CC-BY-SA 3.0), diakses 24 November 2026", { x: 0.5, y: 4.7, w: 9, h: 0.3, fontFace: BODY, fontSize: 10, color: MUTED, margin: 0, isTextBox: true });
s.addNotes("Satu penyedia, tetapi halaman, teknik, dan formatnya berbeda. Semua akses lewat API sesuai API Terms of Use Liquipedia: halaman HTML biasa tidak boleh diakses otomatis, jeda 2 detik (30 detik untuk action=parse), User-Agent berisi kontak. Skrip: src/fetch_liquipedia.py.");

// 4. Cleaning
s = pres.addSlide({ masterName: "CONTENT" });
title(s, "Masalah kualitas data yang benar-benar ditemukan");
stat(s, 0.5, 1.15, 2.1, String(c.unplayed_maps_removed), "game 'skip' (tak dimainkan) dihapus");
stat(s, 2.75, 1.15, 2.1, `${c.team_name_variants}→${c.teams_canonical}`, "ejaan nama tim distandardisasi");
stat(s, 5.0, 1.15, 2.1, `${c.hero_name_variants}→${c.heroes_canonical}`, "ejaan nama hero distandardisasi");
stat(s, 7.25, 1.15, 2.25, "SGT/ICT", "tanggal → YYYY-MM-DD & UTC");
bullets(s, ["Kasus domain: ONIC (Indonesia) ≠ Fnatic ONIC PH; Aurora Gaming (Turki) ≠ Aurora Gaming PH",
  "S2: teks '55.91%' dikonversi ke angka, nilai '-' diimputasi dengan win rate keseluruhan hero, footer dibuang",
  `Validasi silang: jumlah pick 80 hero dari S1 vs S2 berselisih ${c.hero_pick_mismatch_vs_scraped}; win rate Blue M6 45,52% di kedua sumber`,
  `Duplikat: ${c.duplicates} (pemeriksaan tetap dipasang)`], 0.5, 2.6, 9, 2.4, 14);
s.addNotes("Sorot validasi silang: bukti bahwa parsing dan normalisasi alias benar.");

// 5. Outlier & scaling
s = pres.addSlide({ masterName: "CONTENT" });
title(s, "Outlier dipertahankan, scaling di-fit hanya di M6");
img(s, "outlier_duration.png", 0.5, 1.1, 5.6, 2.3);
bullets(s, [`IQR: batas [${dec(c.duration_iqr_bounds[0], 2)}; ${dec(c.duration_iqr_bounds[1], 2)}] menit, ${c.duration_outliers} outlier`,
  "Dipertahankan + diberi flag: game panjang (hingga 38 menit) itu sah",
  "Durasi tidak dipakai untuk prediksi karena baru diketahui setelah game",
  "StandardScaler dan Min-Max di-fit pada M6 saja, lalu diterapkan ke M7"], 6.3, 1.15, 3.2, 3.9, 13);
img(s, "scaling_comparison.png", 0.5, 3.5, 5.6, 1.65);
s.addNotes("Jelaskan pertimbangan outlier: diisolasi, bukan dihapus atau diubah.");

// 6. Fitur & korelasi
s = pres.addSlide({ masterName: "CONTENT" });
title(s, "Fitur hanya dari informasi sebelum game dimulai");
img(s, "correlation_heatmap.png", 0.5, 1.05, 4.3, 4.1);
bullets(s, ["Dihitung kronologis: setiap game hanya melihat game-game sebelumnya",
  "Seleksi fitur hanya dari data latih M6, agar data uji M7 tidak diintip",
  "Fitur akhir: Elo, meta draft hero, keakraban hero, region ID/PH",
  "Dibuang: wr_diff (multikolinear dengan Elo, r = 0,95) dan experience_diff (rentang nilainya berubah total di M7)",
  `Korelasi region di M6: r = ${dec(S.correlation_with_target.major_region_diff)}. Sinyal lain lemah, dan itu wajar`], 5.1, 1.15, 4.4, 3.9, 13);
s.addNotes("Tekankan: korelasi dan seleksi fitur hanya dihitung di M6. Kalau ikut memakai M7, itu sama dengan mengintip kunci jawaban. Fitur pasca-game seperti selisih turret, gold, dan lord sengaja tidak dipakai karena baru diketahui setelah game selesai.");

// 7. Klasifikasi
s = pres.addSlide({ masterName: "CONTENT" });
title(s, `Klasifikasi pada M7: terbaik ${pct(best["Test Acc M7"])}`);
const order = cls.map((m) => m.Model.replace("Baseline: ", "Base: "));
s.addChart(pres.charts.BAR, [{ name: "Akurasi M7", labels: order, values: cls.map((m) => +(m["Test Acc M7"] * 100).toFixed(1)) }], {
  x: 0.5, y: 1.0, w: 5.6, h: 4.2, barDir: "bar", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", dataLabelFontSize: 11,
  dataLabelColor: INK, chartColors: [NAVY], valAxisMinVal: 40, valAxisMaxVal: 70, valAxisLabelColor: MUTED, catAxisLabelColor: INK,
  catAxisLabelFontSize: 11, valAxisLabelFontSize: 10, valGridLine: { color: "D9DEE7", size: 0.5 }, catGridLine: { style: "none" },
  showLegend: false, showTitle: true, title: "Akurasi pada 137 game M7 (%)", titleFontSize: 12, titleColor: INK,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", titleFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", catAxisOrientation: "maxMin",
});
bullets(s, ["Latih M6, uji M7 (backtest temporal)",
  `Augmentasi cermin: model netral terhadap side. Tanpa itu akurasi LR ${pct(S.ablation_mirror.without)}`,
  `Terbaik ${best.Model} (AUC ${dec(best["ROC-AUC"])})`,
  "Baseline 'selalu Red' = tebakan dari info M6 saja; 'selalu Blue' memakai info M7, jadi optimistis",
  "CV 5 fold per kelompok series, scaler di dalam Pipeline"], 6.3, 1.1, 3.2, 4.0, 12);
s.addNotes("Bacakan grafik dari bawah: model jauh di atas selalu Red dan Elo, tetapi hanya tipis di atas selalu Blue dan aturan region. Augmentasi cermin penting karena side yang diuntungkan berbalik dari M6 ke M7.");

// 7b. Signifikansi
s = pres.addSlide({ masterName: "CONTENT" });
title(s, "Seberapa yakin? Sinyal ada, tetapi lemah");
const sig = S.significance, rd = S.region_dependency;
const sigOf = (n) => sig.find((r) => r.Model === n);
const lrSig = sigOf("Logistic Regression"), bestSig = sigOf(best.Model);
const minMc = Math.min(...sig.map((r) => r["p McNemar vs Blue"]));
stat(s, 0.5, 1.15, 2.85, `p = ${dec(bestSig["p (vs 50%)"])}`, `${best.Model} vs tebakan acak 50% (uji binomial)`);
stat(s, 3.55, 1.15, 2.85, `p ≥ ${dec(minMc, 2)}`, "semua model vs 'selalu Blue' (McNemar): tidak beda nyata");
stat(s, 6.6, 1.15, 2.9, `${pct(rd.acc_tie)}`, `akurasi LR pada ${rd.tie_games} game yang region-nya setara`);
bullets(s, [`Selang 95% AUC Logistic Regression: ${dec(lrSig["AUC CI95 bawah"])}–${dec(lrSig["AUC CI95 atas"])} (di atas 0,5, tetapi lebar)`,
  `Sinyal terutama dari region: akurasi LR ${pct(rd.acc_nontie)} bila region berbeda, hampir acak bila setara`,
  `Random Forest tidak stabil: ${pct(S.rf_seed_range[0])}–${pct(S.rf_seed_range[1])} hanya karena ganti seed`,
  "Data uji 137 game: selisih beberapa persen belum bisa dibedakan dari kebetulan"], 0.5, 2.6, 9, 2.5, 14);
s.addNotes("Slide ini menunjukkan kejujuran analisis. Uji binomial: apakah lebih baik dari lempar koin. McNemar: membandingkan dua metode pada game yang sama, hanya menghitung game yang ditebak benar oleh salah satu saja. Bootstrap: sampel ulang data uji 2.000 kali untuk melihat seberapa goyah AUC.");

// 8. Clustering
s = pres.addSlide({ masterName: "CONTENT" });
title(s, "Gaya bermain tidak menentukan juara");
img(s, "team_clusters_pca.png", 0.5, 1.05, 5.3, 4.1);
const cl = S.clustering.clusters;
cl.forEach((k, i) => {
  const y = 1.1 + i * 1.33;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.0, y, w: 3.5, h: 1.2, fill: { color: LIGHT }, line: { color: LIGHT }, rectRadius: 0.08 });
  s.addText(`${k.name} · ${k.members.length} profil · WR ${Math.round(k.win_rate * 100)}%`, { x: 6.15, y: y + 0.08, w: 3.2, h: 0.32, fontFace: HEAD, fontSize: 14, bold: true, color: NAVY, margin: 0, isTextBox: true });
  s.addText(k.desc, { x: 6.15, y: y + 0.42, w: 3.2, h: 0.72, fontFace: BODY, fontSize: 11, color: INK, margin: 0, valign: "top", isTextBox: true });
});
s.addNotes(`43 profil tim-turnamen. Fitur hanya gaya: median durasi, kepatuhan meta, dan pool hero 5 game pertama, distandardisasi per turnamen. Win rate tidak dipakai, baru dibandingkan setelahnya: hampir sama di ketiga klaster (Kruskal-Wallis p = ${dec(S.clustering.kruskal_winrate_p)}). Silhouette sekitar 0,29, struktur lemah. Rasio sederhana hero unik per game berkorelasi ${dec(S.clustering.hero_pool_ratio_corr_games, 2)} dengan jumlah game, jadi diganti.`);

// 9. Backtest
s = pres.addSlide({ masterName: "CONTENT" });
title(s, "Uji proyeksi M7: sinyal ada, Knockout tetap sulit");
stat(s, 0.5, 1.15, 2.85, pct(bt.game_acc), "akurasi per game (LR)");
stat(s, 3.55, 1.15, 2.85, pct(bt.all_series_acc), "akurasi seluruh series M7");
stat(s, 6.6, 1.15, 2.9, `${bt.knockout_series_correct}/${bt.knockout_series_total}`, "series Knockout tertebak");
bullets(s, ["Grand Final Aurora Gaming PH 4–0 Alter Ego tidak tertebak (peluang ≈ 0,49)",
  "Peluang per game dikonversi ke peluang series Bo-n (binomial negatif), asumsi antar-game independen",
  "Di Knockout semua tim kuat, sehingga selisih fitur kecil dan probabilitas mendekati 50%",
  "17 dari 22 tim M7 tidak ikut M6, sehingga fitur historis mereka mulai dari nol"], 0.5, 2.65, 9, 2.4, 14);
s.addNotes("LR dipakai untuk backtest karena dipilih sebelum melihat hasil uji, menghasilkan probabilitas, dan paling stabil. Hasil jujur lebih bernilai daripada akurasi tinggi dari kebocoran target.");

// 10. Kesimpulan & kontribusi
s = pres.addSlide({ masterName: "DARK" });
s.addText("Kesimpulan & kontribusi", { x: 0.6, y: 0.35, w: 8.8, h: 0.6, fontFace: HEAD, fontSize: 26, bold: true, color: WHITE, margin: 0, isTextBox: true });
bullets(s, ["Tiga sumber terintegrasi dan tervalidasi silang (selisih pick 0)",
  "Cleaning menangani masalah nyata: game skip, alias, zona waktu, teks persen",
  "Prediksi pra-game: 3 dari 4 model lebih baik nyata dari acak, tetapi tidak beda nyata dari 'selalu Blue'; sinyal utama dari region",
  "Gaya bermain (draft & tempo) tidak membedakan tim juara dari tim lain"], 0.6, 1.0, 8.8, 1.7, 14, "E5E9F0");
const contrib = [["Anggota", "Peran"], ["Muhammad Akmal Abiyu (25031554100)", "Akuisisi API & scraping, parsing wikitext, integrasi"],
  ["Rajendra Alif Abhyasa Cahyono (25031554137)", "Audit, cleansing alias & tanggal, validasi silang, outlier, slide"],
  ["Dentar Muhammad Ababilla (25031554277)", "Fitur kronologis, korelasi, scaling, klasifikasi, clustering, backtest"]];
s.addTable(contrib.map((r, i) => r.map((v) => ({ text: v, options: { bold: i === 0, color: i === 0 ? NAVY : WHITE, fill: { color: i === 0 ? GOLD : "1E2F55" } } }))),
  { x: 0.6, y: 2.85, w: 8.8, colW: [3.8, 5.0], fontFace: BODY, fontSize: 12, border: { type: "solid", pt: 0.5, color: NAVY }, rowH: 0.4 });
s.addNotes("Tutup dengan keterbatasan: data kecil (137 game uji), 17 dari 22 tim M7 tanpa riwayat, belum ada statistik dalam game. Saran: tambah data MPL/MSC sebelum turnamen, roster, dan urutan pick/ban.");

pres.writeFile({ fileName: OUT }).then(() => console.log("Presentasi ditulis:", OUT));

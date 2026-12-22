# Writing Guide: artikel blog hadiset.com

Acuan menulis artikel di `src/content/blog/`. Disusun 2026-12-22 dari lima artikel yang sudah tayang:

| Singkatan | File | Jenis |
|---|---|---|
| WP1 | `wp-nginx-docker.md` | tutorial |
| WP2 | `deploy-second-wp-docker.md` | tutorial (lanjutan WP1) |
| PRM | `promise-javascript.md` | catatan konsep |
| TYP | `javasript-data-types.md` | catatan konsep |
| WO | `audit-smg-wo.md` | studi kasus |

Aturan di bagian 1–6 diambil dari kebiasaan di artikel itu. Bagian 7 berisi hal yang **jangan** ditiru dari artikel lama. Tampilan halaman artikel ada di `docs/design-guide.md` §5.

## 1. Suara dan sudut pandang

- **Bahasa Inggris** yang sederhana. Istilah teknis tidak diterjemahkan dan ditulis sesuai nama resminya (WordPress, NGINX, Docker Compose, JavaScript).
- **Penulis: "Hafi"**, orang pertama. Pembagian kata ganti:
  - **I / my** untuk pilihan, pengalaman, dan setup sendiri: "I prefer to store all environment variables in a separate `.env` file."
  - **we** saat mengerjakan langkah bersama pembaca: "Now that the `.env` file is ready, we can move on to…"
  - **you** untuk instruksi dan akibat bagi pembaca: "You can add it to your `.gitignore` file."
- **Posisi: praktisi yang berbagi catatan**, bukan ahli yang menggurui. Klaim dibatasi pada yang benar-benar dicoba: "It's based on what I've tested and implemented on my own VPS setup."
- **Jujur soal batas dan kegagalan.** WP2 menceritakan VPS yang macet saat menjalankan dua database. Bagian seperti ini membuat artikel dipercaya, jadi jangan dihilangkan.
- **Setiap pilihan diberi alasan**, bukan hanya langkahnya: kenapa database dipakai bersama, kenapa Cloudflare, kenapa `.env` dipisah.
- **Hangat dan tenang.** Tanpa hype, slang, atau lelucon yang dipaksakan. Boleh mengajak pembaca memberi masukan.

## 2. Kerangka artikel

1. **Pembuka tanpa heading**, 1–2 paragraf (2–5 kalimat).
2. `---`
3. **Section "kenapa"**: masalah atau alasan, sebelum masuk ke cara.
4. **Section isi**, dari dasar ke lanjutan atau sesuai urutan pengerjaan.
5. **Section hasil atau verifikasi**: bukti bahwa ini berhasil.
6. **`## Final Thoughts`**: penutup, 2–4 paragraf pendek.

Panjang artikel yang ada: 1.100–1.600 kata, termasuk kode. Kalau jauh lebih panjang, pecah jadi seri dan tautkan seperti WP2 ke WP1.

### Tutorial (WP1, WP2)
Kenapa → spesifikasi setup (versi OS, image, tool) → struktur folder → konfigurasi per file → `## Running the Setup` dengan `### 1.`, `### 2.`, `### 3.` → tes di browser → Final Thoughts.

- Tampilkan struktur folder sebelum isi file.
- Setiap langkah: **satu kalimat tujuan → blok kode → penjelasan atau hasil yang diharapkan**.
- Setelah konfigurasi panjang, jelaskan bagian pentingnya dalam bullet (`**Key points to note:**`).
- Sebutkan cara mengecek dan apa yang dilakukan kalau gagal ("if any container shows "Exited", check the logs using…").
- Beri alternatif kalau pilihanmu bukan satu-satunya ("you can replace this with Let's Encrypt").

### Catatan konsep (PRM, TYP)
Kenapa penting → definisi → analogi → contoh kode kecil → perbandingan → kesalahan umum → Final Thoughts.

- **Analogi dari kehidupan sehari-hari** sebelum kode: nilai primitif = fotokopi, referensi = alamat rumah.
- Satu contoh kode untuk satu gagasan. Kalau membandingkan dua cara, pakai contoh yang sama (PRM menulis ulang `checkMail()` dengan async/await).
- Kesalahan umum memakai pola tetap: **Problem → Why it happens → Solution**, masing-masing dengan kode.
- Ringkas inti artikel dalam satu blockquote yang mudah diingat.

### Studi kasus (WO)
Cerita awal → prinsip atau analogi (toko fisik) → temuan bernomor → proses → hasil → pelajaran → ajakan.

- Buka dengan kejadian nyata, bukan definisi.
- Tiap temuan: apa masalahnya + dampaknya bagi bisnis/pengguna + screenshot.
- Hasil wajib berupa **tabel Before/After** dengan angka dan alat ukurnya, lalu satu paragraf arti angkanya.
- Sebut tool yang dipakai, termasuk AI, dan apa yang tidak berhasil di percobaan awal.
- Tutup dengan link demo dan satu ajakan ringan ke `work@hadiset.com`.
- Untuk situs milik orang lain: kritik halamannya, bukan pemiliknya, dan jangan sebut nama bisnisnya.

## 3. Kalimat dan format

- Paragraf 2–4 kalimat. Satu paragraf satu gagasan.
- Kalimat penghubung sebelum kode: "Here's the configuration I'm using:", "Start by accessing the running database container:".
- Transisi yang mengingatkan posisi pembaca: "With the database prepared and environment variables defined, the next step is…".
- **Bold** untuk istilah kunci, peringatan, dan angka penting. Maksimal beberapa per section.
- `Inline code` untuk nama file, path, perintah, variabel, port, dan nilai.
- Bullet untuk daftar sejajar; angka hanya untuk urutan. Pola bullet: `**Istilah** untuk/— penjelasan singkat`.
- Tabel hanya untuk perbandingan.
- `---` di antara section `##`.

## 4. Heading

- Mulai dari `##`. Judul artikel otomatis menjadi `h1`, jadi jangan pakai `#`.
- `###` untuk sub-bagian dan langkah. Jangan lompat ke `####`.
- **Title Case**, dan sebut topiknya: `## Configuring NGINX Reverse Proxy`, bukan `## Configuration`.
- Heading dan `###` otomatis masuk ke daftar isi, jadi buat ringkas dan bisa dibaca sendiri.

## 5. Kode dan gambar

**Kode**
- Selalu tulis bahasanya. Yang dipakai: `bash`, `yaml`, `nginx`, `javascript`; pakai `sql` untuk query dan `text` untuk pohon folder atau output.
- Baris pertama file konfigurasi: komentar berisi path-nya (`# /etc/nginx/sites-available/wp.yourdomain.com`).
- Komentar kode berbahasa Inggris, menjelaskan alasan atau hasil (`console.log(x); // 5`).
- Contoh harus bisa disalin dan dijalankan. Uji dulu sebelum tayang.
- **Selalu pakai placeholder** untuk domain, password, dan IP: `yourdomain.com`, `your_root_password`. Jangan pernah menyalin nilai asli dari server.

**Gambar**
- WebP di `public/images/`; kalau lebih dari dua, buat subfolder per artikel (`public/images/smg-wo/`). Panggil dengan path absolut: `/images/...`.
- Gambar utama artikel lama 720×720 atau sekitar 1024×560, umumnya di bawah 50 KB. Usahakan tetap di bawah 100 KB.
- Alt text menjelaskan isi gambar, misalnya "JavaScript Memory Model: Primitive in Stack".
- Pakai gambar kalau membuktikan atau menjelaskan sesuatu: diagram, screenshot masalah, hasil pengukuran.

## 6. Frontmatter

```yaml
---
title: "Deploy WordPress with Docker Compose and NGINX Reverse Proxy"
author: "Hafi"
publish_date: 2025-11-11
category: "Docker"
tags: ["wordpress", "docker", "nginx"]
description: "Maksimal 160 karakter."
image: "/images/nama-file.webp"
imageAlt: "Deskripsi gambar"
draft: true
featured: false
---
```

- **title**: sebut teknologi dan hasilnya. Pola yang ada: "Deploy X with Y", "X Explained", "Getting Comfortable with X".
- **description**: maksimal 160 karakter (lebih dari itu build gagal). Sebut isi artikelnya.
- **category**: satu, dari yang sudah ada kalau cocok (`JavaScript`, `Docker`, `HTML`). Penulisan harus sama persis karena menjadi halaman `/category/...`.
- **tags**: 2–3, huruf kecil.
- **Nama file menjadi URL** (`/blog/<nama-file>`). Pakai kebab-case Inggris, periksa ejaannya, dan jangan diganti setelah tayang.
- Mulai dengan `draft: true`, ubah ke `false` saat siap tayang.

## 7. Jangan ditiru dari artikel lama

| Kebiasaan lama | Contoh | Gantinya |
|---|---|---|
| Pembuka berisi permintaan maaf | PRM: "not to present myself as an expert" | Langsung ke masalah. Cukup satu kalimat "based on my own setup". Pembaca utamanya recruiter |
| Heading di dalam bullet | PRM: `- ### **Pending**` | `### Pending` saja |
| `---` di antara item atau `###` | PRM, TYP | Hanya di antara section `##` |
| Angka tidak konsisten | WO: skor mobile 51 di teks, 59 di tabel | Satu sumber angka, cocokkan sebelum tayang |
| Terlalu banyak em dash, kadang berspasi kadang tidak | hampir semua | Utamakan titik atau koma; kalau perlu, selalu ` — ` |
| Tanda baca berlebih atau berspasi | "Why it happens??", "WordPress ?" | "Why it happens", "WordPress?" |
| Teks link "here" | WP1, WP2, WO | Teks link menyebut tujuannya |
| Variabel contoh berbahasa Indonesia | TYP: `uangAsli`, `nilai` | Bahasa Inggris |
| Bahasa blok kode keliru | WP1: pohon folder sebagai `yaml`; WP2: SQL sebagai `bash` | `text` dan `sql` |
| Klaim angka tanpa sumber | WO: "more than 80% of users" | Beri link sumber atau hapus |
| Salah ketik di nama file | `javasript-data-types.md` | Cek ejaan sebelum tayang (yang lama dibiarkan supaya URL tidak rusak) |

## 8. Cek sebelum tayang

- [ ] Pembuka menjawab: masalah apa, dan untuk siapa.
- [ ] Setiap pilihan teknis punya alasan.
- [ ] Ada bukti hasil: output, screenshot, atau angka.
- [ ] Semua angka sama di teks, tabel, dan gambar.
- [ ] Semua perintah dan kode sudah dijalankan.
- [ ] Tidak ada password, token, IP, domain, atau data klien asli, termasuk di screenshot.
- [ ] Heading rapi di daftar isi; semua gambar punya alt text.
- [ ] `description` maksimal 160 karakter, nama file benar, `draft: false`.
- [ ] `npm run build` lolos, dan artikel sudah dilihat di desktop dan HP.

# Panduan Burp Suite untuk Blind SQL Injection

Dec 30, 2026 · @lodHad

Panduan memakai Burp Suite untuk mengekstrak data lewat blind SQL injection tipe conditional response, dari pasang sampai login. Berdasarkan lab PortSwigger Web Security Academy, dan dikerjakan hanya di lab atau sistem milik sendiri.

## Kapan pakai Burp, kapan browser cukup

Blind SQL injection bekerja dengan menyuntik kondisi benar atau salah, lalu membaca satu sinyal: respons berubah atau tidak (misalnya pesan “Welcome back” muncul atau hilang). Eksekusi query terjadi di server dan tidak pernah terlihat langsung.

- **Browser (DevTools) cukup** untuk memahami mekanismenya: edit nilai cookie di tab Application, reload, lihat perubahannya. Bagus untuk 2-3 tes pertama.
- **Burp wajib** saat mulai mengekstrak data panjang. Mengambil password 20 karakter secara manual berarti ratusan kali edit-reload; Intruder mengotomatiskannya.

Aturan praktis: pakai browser sampai paham, pindah ke Burp saat mulai capek mengklik.

## Langkah 1 — Pasang Burp Suite Community

**Arch / EndeavourOS** (sekalian update sistem biar tak kena partial upgrade):

```
yay -Syu burpsuite
```

**Distro lain / cara universal** (installer membawa Java sendiri):

1. Unduh installer Linux (.sh) dari `portswigger.net/burp/communitydownload`
2. `chmod +x burpsuite_community_linux_*.sh`
3. `./burpsuite_community_linux_*.sh`

Buka Burp, pilih **Temporary project** lalu **Use Burp defaults**.

## Langkah 2 — Tangkap request yang benar

Kuncinya: request harus sudah membawa cookie `TrackingId`. Kunjungan pertama belum membawanya, karena cookie baru diberikan server di respons.

1. Tab **Proxy** → **Intercept**, pastikan **Intercept is off**
2. Klik **Open browser** (Chromium bawaan Burp, tanpa setup sertifikat)
3. Buka URL lab, lalu **reload sekali-dua kali** agar cookie terpasang
4. Tab **Proxy** → **HTTP history**, cari `GET /` yang panel Request-nya memuat `Cookie: ... TrackingId=...`
5. Klik kanan → **Send to Intruder** (Ctrl+I)

Jika request tidak punya baris `Cookie:`, itu kunjungan pertama — reload dan ambil request berikutnya.

## Langkah 3 — Setup Intruder (Cluster bomb)

1. Ubah **Attack type** jadi **Cluster bomb** (mencoba semua kombinasi dua posisi)
2. Klik **Clear §** untuk menghapus penanda otomatis
3. Di baris Cookie, biarkan nilai `TrackingId` asli, lalu tambahkan payload setelahnya:

```
TrackingId=NILAI_ASLI'/**/AND/**/SUBSTRING((SELECT/**/Password/**/FROM/**/Users/**/WHERE/**/Username='administrator'),1,1)='a
```

4. Sorot angka `1` di `,1,1)` lalu klik **Add §** (ini posisi huruf)
5. Sorot huruf `a` di `='a` lalu klik **Add §** (ini karakter tebakan)

Hasilnya `...),§1§,1)='§a§`, dan pojok kanan bawah menunjukkan **2 payload positions**.

Dua catatan penting: `/**/` adalah komentar SQL pengganti spasi, supaya payload tidak terpotong saat lewat cookie. Dan nilai `TrackingId` asli wajib dipertahankan, karena itu yang membuat kondisi dasar bernilai benar.

## Langkah 4 — Isi payload dan grep

Tab **Payloads**:

- **Payload set 1** (posisi) → type **Numbers**, From `1`, To `20`, Step `1`
- **Payload set 2** (karakter) → type **Brute forcer**, charset `abcdefghijklmnopqrstuvwxyz0123456789`, Min length `1`, Max length `1`

Tab **Settings** → bagian **Grep - Match**:

- Centang **Flag result items with responses matching these expressions**
- Hapus daftar bawaan, tambahkan satu baris: `Welcome back`

Ini membuat Burp otomatis menandai request yang responsnya cocok.

## Langkah 5 — Jalankan dan baca hasil

Klik **Start attack**. Dua payload dibaca sebagai satu pertanyaan: apakah huruf di posisi \[Payload 1\] adalah \[Payload 2\]?

Jawabannya ada di kolom **Length** (atau kolom grep): baris yang cocok punya Length berbeda, misalnya `11654` (cocok) vs `11593` (tidak). Baris cocok berarti ada “Welcome back”.

Cara membaca:

1. Klik header kolom **Length** untuk sort, agar baris cocok berkumpul
2. Akan ada tepat 20 baris menang, satu per posisi
3. Tiap baris: **Payload 1 = posisi**, **Payload 2 = huruf**

Soal kecepatan: Intruder versi Community sengaja dilambatkan (throttle sekitar 2 detik per request, dan bisa bertambah seiring waktu). 20 × 36 = 720 request, jadi sekitar 25 menit. Begitu semua 20 posisi ketemu, boleh **Stop** — tak perlu menunggu 720 penuh.

## Langkah 6 — Rakit password dan login

1. Urutkan baris menang dari posisi 1 sampai 20
2. Ambil Payload 2 (huruf) tiap posisi, susun berurutan
3. Klik **My account** / Login di lab
4. Username `administrator`, password hasil rakitan
5. Lab berubah jadi **Solved**

Hati-hati membedakan karakter mirip saat mengetik: nol `0` vs huruf `o`, angka `1` vs huruf `l`.

## Jebakan yang sering bikin gagal

| Gejala | Penyebab | Solusi |
| --- | --- | --- |
| Error atau tak ada perubahan apa pun | Payload panjang terpotong karena spasi | Ganti tiap spasi dengan `/**/` |
| Semua tebakan gagal, termasuk `>`, `<`, dan `=` | Query error, bukan menjawab ya/tidak | Pastikan payload sampai ke server utuh |
| “Welcome back” tak pernah muncul | Username pakai huruf besar `Administrator` | String case-sensitive, pakai `administrator` |
| “Welcome back” tak pernah muncul | `TrackingId` kedobel atau salah, kondisi dasar sudah false | Pertahankan satu `TrackingId` asli yang valid |
| Query rusak sejak awal | Lupa tanda kutip penutup string asli | Tambah `'` setelah nilai asli, sebelum `AND` |

## Kenapa ini penting (sisi defensif)

Bayangkan ini di aplikasi produksi: satu parameter yang tidak di-parameterize, dan seluruh tabel user bisa dibongkar pelan-pelan lewat jawaban benar/salah, tanpa satu pun error di log.

Pencegahan di kode:

- **Parameterized query / prepared statement** adalah pemisah utama. Input tidak pernah digabung langsung ke string query.
- Di Laravel: pakai **Eloquent** atau **query builder**; hati-hati dengan `DB::raw()` dan `whereRaw()` yang diisi input user.
- Pakai akun database **least privilege** untuk aplikasi.
- Jangan tampilkan error database mentah ke user.

Satu kebiasaan aman: perlakukan tiap input sebagai data, bukan bagian dari perintah.

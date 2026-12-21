<div align="center">

```
  ███████╗ █████╗ ██╗ ██████╗
  ╚══███╔╝██╔══██╗██║██╔═══██╗
    ███╔╝ ███████║██║██║   ██║
   ███╔╝  ██╔══██║██║██║   ██║
  ███████╗██║  ██║██║╚██████╔╝
  ╚══════╝╚═╝  ╚═╝╚═╝ ╚═════╝
```

![AIO Tools](https://img.shields.io/badge/AIO-Tools-8A2BE2?style=for-the-badge&labelColor=0d0d0d)
![LARP Lain Iwakura](https://img.shields.io/badge/LARP-Lain%20Iwakura-c2185b?style=for-the-badge&labelColor=0d0d0d)
![Developer ZEPARDON DECODE](https://img.shields.io/badge/Developer-ZEPARDON%20DECODE-00c853?style=for-the-badge&labelColor=0d0d0d)
![Python Tools](https://img.shields.io/badge/Python-Tools-3776AB?style=for-the-badge&logo=python&logoColor=white&labelColor=0d0d0d)

**Satu perintah, banyak sambungan.**
Toolkit terminal serbaguna untuk Termux dan Linux.

</div>

```
> menyambungkan ke the Wired ...
> identitas diterima.
> kamu di sini. terminalmu juga.
```

---

## Daftar Isi

1. [Tentang](#layer-00--tentang)
2. [Instalasi](#layer-01--instalasi)
3. [Cara Pakai](#layer-02--cara-pakai)
4. [Media](#layer-03--media)
5. [Dokumen](#layer-04--dokumen)
6. [File](#layer-05--file)
7. [Git](#layer-06--git)
8. [Sistem](#layer-07--sistem)
9. [Pemecahan Masalah](#layer-08--pemecahan-masalah)

---

## LAYER 00 · Tentang

**zaio** mengumpulkan pekerjaan kecil sehari-hari (konversi media, dokumen, pengelolaan file, dan Git) dalam satu skrip Python. Bisa dipakai lewat menu bernomor atau langsung lewat perintah.

Di balik layar hitam, setiap perintah adalah sinyal kecil yang dikirim ke dalam kabel. File berubah bentuk, lalu kursor kembali berkedip.

---

## LAYER 01 · Instalasi

### Termux (Android)

```bash
pkg update
pkg install -y python unzip
termux-setup-storage          # izinkan akses penyimpanan

cp /sdcard/Download/zaio.zip ~/
cd ~ && unzip zaio.zip
cd zaio
python zaio.py install        # pasang alias zaio dan z
source ~/.bashrc
zaio setup                    # pasang semua kebutuhan
```

### Linux (Debian / Ubuntu)

```bash
sudo apt update
sudo apt install -y python3 unzip

unzip zaio.zip
cd zaio
python3 zaio.py install
source ~/.bashrc              # pengguna zsh: source ~/.zshrc
zaio setup                    # meminta password sudo
```

Di distro tanpa `apt`, pasang manual: `ffmpeg`, `git`, `openssh`, `Pillow`, `yt-dlp`.

### Cek hasil instalasi

```bash
zaio info
```

> ⚠️ **Jangan pindahkan folder `zaio` setelah instalasi.** Alias menunjuk ke lokasi tersebut. Jika dipindah, jalankan `install` lagi dari lokasi baru.

---

## LAYER 02 · Cara Pakai

```bash
zaio                   # buka menu (bisa juga: z)
zaio <perintah> ...    # jalankan langsung
zaio <perintah> -h     # bantuan per perintah
```

Opsi untuk perintah yang memproses file:

| Opsi | Fungsi |
|---|---|
| `-loc FOLDER` | folder tempat bekerja |
| `-o NAMA` | nama atau lokasi output |
| `-f` | timpa file lama |

Tanpa `-f`, file lama aman: hasil baru diberi akhiran `_1`, `_2`, dan seterusnya. Banyak file bisa diproses sekaligus, misalnya `zaio mp3 '*.mp4'`.

---

## LAYER 03 · Media

*Gambar dan suara hanyalah data yang belum diubah.*

### `gif` · Video ke GIF
Membuat GIF dari video. Atur `--fps` (bawaan 12), `--width` (bawaan 480), `--start`, dan `--duration`.
```bash
zaio gif klip.mp4 --start 00:00:05 --duration 3
```

### `mp3` · Video ke MP3
Mengambil suara dari video.
```bash
zaio mp3 video.mp4
```

### `compress` · Kecilkan video
Mengompres ke MP4. `--crf` 18 lebih tajam, 35 lebih kecil (bawaan 28).
```bash
zaio compress video.mp4 --crf 30
```

### `trim` · Potong video / audio
Memotong tanpa encode ulang sehingga cepat. Titik potong bisa sedikit bergeser.
```bash
zaio trim lagu.mp3 --start 00:01:00 --duration 30
```

### `mute` · Hapus suara
Membuat salinan video tanpa audio.
```bash
zaio mute klip.mp4
```

### `foto` · Kecilkan foto
Mengubah foto menjadi JPG yang lebih ringan. `--width` mengatur sisi terpanjang (1600), `-q` kualitas (75).
```bash
zaio foto potret.png --width 1080
```

### `dl` · Download video
Mengunduh lewat `yt-dlp`. `-a` untuk MP3 saja, `-q` untuk batas resolusi. Unduh hanya konten yang boleh kamu simpan.
```bash
zaio dl URL_VIDEO -q 720
```

---

## LAYER 04 · Dokumen

*Ingatan bisa ditulis ulang. Formatnya juga.*

| Perintah | Penjelasan | Contoh |
|---|---|---|
| `zip2pdf` | foto di dalam ZIP menjadi satu PDF | `zaio zip2pdf komik.zip` |
| `img2pdf` | semua foto dalam folder menjadi satu PDF | `zaio img2pdf scan/` |
| `txt2pdf` | teks menjadi PDF | `zaio txt2pdf catatan.txt` |
| `txt2csv` | teks berkolom menjadi CSV (`-d` pemisah) | `zaio txt2csv data.txt -d ';'` |
| `txt2svg` | teks menjadi gambar vektor | `zaio txt2svg puisi.txt` |
| `txt2docx` | teks menjadi Word | `zaio txt2docx catatan.txt` |
| `docx2txt` | mengambil teks dari Word | `zaio docx2txt laporan.docx` |
| `docx2pdf` | Word menjadi PDF, **hanya teks** | `zaio docx2pdf laporan.docx` |

---

## LAYER 05 · File

*Tidak ada yang benar-benar hilang. Kadang cuma kembar.*

| Perintah | Penjelasan | Contoh |
|---|---|---|
| `zip` | membungkus folder menjadi ZIP | `zaio zip projek/` |
| `unzip` | mengekstrak ZIP ke folder | `zaio unzip arsip.zip` |
| `hash` | menampilkan sidik jari SHA-256 | `zaio hash file.apk` |
| `big` | daftar file terbesar (`-n` jumlah) | `zaio big /sdcard -n 20` |
| `dupe` | mencari file dengan isi sama, tanpa menghapus | `zaio dupe /sdcard/DCIM` |
| `serve` | berbagi folder lewat WiFi (`-p` port, bawaan 8000) | `zaio serve Download` |

> ⚠️ `serve` membuka folder untuk **semua** perangkat di jaringan yang sama. Tekan `Ctrl+C` untuk menutupnya.

---

## LAYER 06 · Git

*Setiap commit adalah jejak bahwa kamu pernah ada.*

### `git` · Konfigurasi
Menu untuk mengatur nama, email, branch bawaan, alias Git, dan SSH key.

### `set` · Folder ke GitHub
Melakukan `init`, commit, lalu push dalam satu langkah. Meminta konfirmasi sebelum push, dan memperingatkan jika ada file rahasia seperti `.env` atau private key.
```bash
zaio set projek -2 main -r URL_REPO -m "rilis awal"
zaio projek2main              # bentuk singkat
```

### `st`, `pull`, `log`
Status, tarik pembaruan, dan riwayat 15 commit terakhir.
```bash
zaio st projek
```

---

## LAYER 07 · Sistem

| Perintah | Penjelasan |
|---|---|
| `pass` | membuat password acak (`-n` panjang, bawaan 16, minimal 8) |
| `info` | menampilkan sistem, disk, IP, dan ketersediaan tools |
| `setup` | memasang kebutuhan, lalu alias |
| `install` | memasang alias `zaio` dan `z` tanpa internet |
| `alias` | membuat alias sendiri |

```bash
zaio alias t2w txt2docx       # buat
zaio alias -l                 # lihat
zaio alias -d t2w             # hapus
```

---

## LAYER 08 · Pemecahan Masalah

| Gejala | Solusi |
|---|---|
| `zaio: command not found` | `source ~/.bashrc` atau buka terminal baru |
| `'ffmpeg' belum ada` | jalankan `zaio setup` |
| `Pillow belum ada` | jalankan `zaio setup` |
| File di `/sdcard` tidak terbaca | jalankan `termux-setup-storage` |
| `dl` gagal | perbarui `yt-dlp`, atau jalankan `zaio setup` lagi |

---

<div align="center">

**Developer · ZEPARDON DECODE**

*Suasananya terinspirasi dari anime* Serial Experiments Lain. *Proyek penggemar, tidak resmi.*

```
> close session
> ... sampai jumpa di layer berikutnya.
```

</div>

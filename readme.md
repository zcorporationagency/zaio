```
  ███████╗ █████╗ ██╗ ██████╗
  ╚══███╔╝██╔══██╗██║██╔═══██╗
    ███╔╝ ███████║██║██║   ██║
   ███╔╝  ██╔══██║██║██║   ██║
  ███████╗██║  ██║██║╚██████╔╝
  ╚══════╝╚═╝  ╚═╝╚═╝ ╚═════╝
```

# zaio

![Python Tools](https://img.shields.io/badge/Python-Tools-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Python 3 Support](https://img.shields.io/badge/Python_3-Support-FFD43B?style=for-the-badge&logo=python&logoColor=black)
![Developer](https://img.shields.io/badge/Developer-ZEPARDON_DECODE-8A2BE2?style=for-the-badge)
![Lain Iwakura](https://img.shields.io/badge/Lain-Iwakura-E91E63?style=for-the-badge)
![The Wired](https://img.shields.io/badge/The_Wired-Connected-00C853?style=for-the-badge)

> `> menyambungkan ke the Wired ...`
> `> identitas diterima.`
> `> kamu di sini. terminalmu juga.`

Cuma kumpulan tools sederhana untuk Termux / Linux.
Tapi di balik layar hitam itu, setiap perintah adalah sinyal kecil yang kamu kirim ke dalam kabel.
File berubah bentuk. Video jadi GIF. Teks jadi dokumen.
Yang tersisa hanya kamu, kursor yang berkedip, dan dengung listrik.

*Terinspirasi dari suasana anime* Serial Experiments Lain. *Proyek penggemar, tidak resmi.*

---

## LAYER 00 · CONNECT

```bash
git clone https://github.com/zcorporationagency/zaio
cd zaio
python zaio.py install   # atau python3
source ~/.bashrc
zaio setup               # ffmpeg, git, Pillow, yt-dlp (butuh internet)
```

> Belum punya git? Di Termux: `pkg install git python`. Di Debian / Ubuntu: `sudo apt install git python3`.

> ⚠️ Jangan pindahkan folder setelah install. Kalau dipindah, sambungannya putus: jalankan `install` lagi.

Mau versi terbaru? Cukup `zaio update`.

Ketik `zaio` (atau `z`) tanpa argumen untuk membuka menu.

---

## LAYER 01 · MEDIA
*Gambar dan suara hanyalah data yang belum diubah.*

| Perintah | Fungsi |
|---|---|
| `gif` | video ke GIF |
| `mp3` | ambil suaranya saja |
| `compress` | kecilkan video |
| `trim` | potong video / audio |
| `mute` | hapus suara video |
| `speed` | percepat / perlambat video (`--x 0.25` sampai `4`, suara ikut menyesuaikan) |
| `frames` | video jadi kumpulan gambar JPG (`--fps 1` = satu gambar per detik) |
| `foto` | kecilkan foto |
| `dl` | download video (`-a` untuk MP3) |

## LAYER 02 · DOKUMEN
*Ingatan bisa ditulis ulang. Formatnya juga.*

| Perintah | Fungsi |
|---|---|
| `zip2pdf`, `img2pdf` | kumpulan foto ke PDF |
| `txt2pdf`, `txt2csv`, `txt2svg`, `txt2docx` | ubah TXT |
| `docx2txt`, `docx2pdf` | baca Word (PDF hanya teks) |

## LAYER 03 · FILE
*Tidak ada yang benar-benar hilang. Kadang cuma kembar.*

| Perintah | Fungsi |
|---|---|
| `zip`, `unzip` | bungkus dan buka |
| `hash` | sidik jari file (`-a md5/sha1/sha512`, `-c HASH` untuk verifikasi) |
| `b64` | Base64 encode / decode (file `.b64` otomatis di-decode) |
| `json` | rapikan JSON (`--min` untuk dikecilkan) |
| `ren` | ganti nama banyak file sekaligus, pratinjau dulu (`-y` untuk menerapkan) |
| `big` | cari file terbesar |
| `dupe` | cari file kembar (tidak menghapus apa pun) |
| `serve` | bagikan folder lewat WiFi |

> ⚠️ `serve` membuka folder ke **semua** perangkat di WiFi yang sama.

## LAYER 04 · GIT & SISTEM
*Setiap commit adalah jejak bahwa kamu pernah ada.*

| Perintah | Fungsi |
|---|---|
| `git` | menu konfigurasi Git |
| `set` | folder ke branch (commit + push) |
| `st`, `pull`, `log` | git cepat |
| `pass` | buat password acak |
| `info` | cek sistem |
| `update` | perbarui zaio dari GitHub |
| `setup`, `install`, `alias` | pasang dan atur |

---

## PROTOKOL

```bash
zaio txt2docx catatan.txt
zaio mp3 '*.mp4' -loc /sdcard/Download
zaio mute klip.mp4
zaio dupe /sdcard/DCIM
zaio dl -a URL_VIDEO
zaio alias t2w txt2docx
zaio gif -h              # bantuan per perintah

zaio speed klip.mp4 --x 2                    # dua kali lebih cepat
zaio frames klip.mp4 --fps 2                 # 2 gambar per detik
zaio hash app.apk -c 3a7bd3e2...             # cocokkan dengan hash yang diberikan
zaio ren foto -n 'liburan_{n:03}' -e jpg     # pratinjau
zaio ren foto -n 'liburan_{n:03}' -e jpg -y  # terapkan
zaio json data.json --min
zaio b64 rahasia.txt                         # -> rahasia.txt.b64 (jalankan lagi untuk decode)
zaio update
```

`-loc` lokasi kerja · `-o` nama output · `-f` timpa file lama

---

```
> close session
> ... sampai jumpa di layer berikutnya.
```

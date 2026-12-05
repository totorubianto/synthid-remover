# Inspeksi dan variasi gambar

## Aplikasi web

Buka `index.html` di browser untuk memeriksa informasi file dan mengonversi
gambar secara lokal. Aplikasi tidak mendeteksi atau menghapus SynthID.

## Batch variasi

`create_variants.py` membuat ZIP berisi gabungan area gambar asli dan gambar
hasil pemrosesan yang **sudah tersedia**. Skrip ini berjalan di CPU dan tidak
membuat gambar hasil pemrosesan, menjalankan model AI, atau memeriksa SynthID.
Mengembalikan piksel asli dapat menyebabkan penanda kembali terdeteksi; tidak
ada jaminan sebuah variasi bebas penanda. Periksa teks dan gambar secara visual.
Unggah ke detektor hanya jika Anda setuju membagikan gambar tersebut.

Siapkan Python dan Pillow dalam virtual environment:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Jalankan, misalnya dengan gambar berukuran sedikitnya 500 × 400 piksel:

```sh
python create_variants.py asli.jpg hasil.png variasi.zip \
  --region lokasi 10 10 200 40 \
  --region judul 10 50 200 90 \
  --region alamat 10 100 200 140 \
  --region label 210 50 400 90 \
  --region ilustrasi 210 100 400 300 \
  --always lokasi \
  --count 10
```

Koordinat contoh bukan koordinat otomatis: pilih ulang sesuai gambar Anda.
`--region` menggunakan `nama kiri atas kanan bawah` dalam piksel, dengan kanan
dan bawah tidak termasuk. `--always` menetapkan area yang disalin pada setiap
variasi; area lain dikombinasikan secara berurutan. Tambahkan cukup area
opsional agar jumlah kombinasinya memenuhi `--count` (default 10). Dimensi
kedua gambar harus sama setelah orientasi EXIF diterapkan.

ZIP berisi PNG dan `keterangan.txt` untuk mengidentifikasi area setiap variasi.
Jika piksel masukan sama di beberapa area, gambar keluaran dapat identik meski
kombinasinya berbeda. File keluaran yang sudah ada tidak ditimpa. Tidak ada
file gambar pribadi atau model dalam repository ini.

Jalankan tes dengan `python -m unittest test_create_variants.py`.

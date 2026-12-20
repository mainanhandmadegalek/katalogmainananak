# Katalog Mainan Edukatif

Website katalog mainan dengan pengelolaan produk dan info toko melalui panel admin.

## Deploy gratis ke Render

1. Masuk ke [Render](https://render.com/) dan pilih **New → Blueprint**.
2. Hubungkan repository `mainurizky12-prog/katalogmainananak`.
3. Saat diminta, isi `ADMIN_PASSWORD` sebagai secret. Nilai ini tidak disimpan di repository.
4. Deploy blueprint. Render akan memberikan URL publik `*.onrender.com`.

Render Free menggunakan penyimpanan sementara untuk file katalog dan info toko. Produk, gambar, dan pengaturan yang diubah admin dapat kembali ke versi awal saat service dimulai ulang atau di-deploy ulang. Untuk penyimpanan yang tetap, pasang persistent disk berbayar atau pindahkan data ke database/storage persisten.

## Menjalankan lokal

```sh
ADMIN_PASSWORD='ganti-dengan-password-anda' python server.py
```

Server berjalan di `http://127.0.0.1:8000`.
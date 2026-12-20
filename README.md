# Katalog Mainan Edukatif

Website katalog mainan dengan pengelolaan produk dan info toko melalui panel admin.

## Situs publik gratis dengan GitHub Pages

1. Buka **Settings → Pages** pada repository ini.
2. Pada **Build and deployment**, pilih **Deploy from a branch**, branch `main`, folder `/ (root)`, lalu **Save**.
3. Setelah beberapa menit, situs tersedia di `https://mainanhandmadegalek.github.io/katalogmainananak/`.

GitHub Pages melayani situs statis gratis. Admin tetap dapat mengunggah foto dan mengubah deskripsi, isi paket, serta fungsi/manfaat produk; perubahan disimpan sebagai commit ke `products.json` pada repository ini. Pengaturan toko termasuk alamat asal pengiriman disimpan ke `settings.json`.

### Akses admin

1. Buat [fine-grained personal access token](https://github.com/settings/personal-access-tokens/new) untuk repository ini saja.
2. Beri izin **Contents: Read and write**.
3. Di situs, buka **Admin** dan masukkan token tersebut. Token hanya disimpan sementara di memori tab browser, tidak ditulis ke repository atau local storage; login ulang diperlukan setelah refresh.

Repository ini publik. Katalog, foto produk, dan pengaturan toko yang disimpan di sini juga publik. Jangan membuat token dengan akses ke repository lain atau izin yang lebih luas dari yang diperlukan.

## Menjalankan lokal

```sh
ADMIN_PASSWORD='ganti-dengan-password-anda' python server.py
```

Server berjalan di `http://127.0.0.1:8000`.
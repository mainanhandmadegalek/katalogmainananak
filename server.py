#!/usr/bin/env python3
import hmac
import json
import os
import re
import secrets
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parent
PRODUCTS_FILE = ROOT / "products.json"
SETTINGS_FILE = ROOT / "settings.json"
SESSIONS = set()
DEFAULT_SETTINGS = {
    "storeName": "Katalog Mainan",
    "storeDescription": "Temukan mainan edukatif pilihan untuk menemani si kecil belajar warna, fokus, kreativitas, dan motorik halus.",
    "sellerPhone": "6282393007549",
    "sellerAddress": "Trenggalek, Trenggalek Kota",
    "bankName": "Bank BRI",
    "bankNumber": "655901029647537",
    "bankHolder": "Mega Arum Listiana P",
}
DEFAULT_PRODUCTS = [
    {"id": "kar-1", "name": "Mainan Stimulasi 5 in 1", "category": "Mainan Kardus", "price": 45000, "badge": "Best Seller", "emoji": "🌈", "desc": "Lima aktivitas seru untuk mengenal warna, bentuk, motorik halus, dan fokus.", "image": ""},
    {"id": "lam-1", "name": "Stringing Pet Treats", "category": "Mainan Laminasi", "price": 18000, "badge": "", "emoji": "🐻", "desc": "Meronce makanan hewan sesuai kartu petunjuk—seru untuk koordinasi dan fokus.", "image": ""},
    {"id": "lam-2", "name": "Caterpillar Pompom", "category": "Mainan Laminasi", "price": 22000, "badge": "", "emoji": "🐛", "desc": "Cocokkan pompom warna-warni dengan kartu menggunakan capit.", "image": ""},
    {"id": "lam-3", "name": "6 Flower Colors", "category": "Mainan Laminasi", "price": 36000, "badge": "", "emoji": "🌼", "desc": "Aktivitas tempel dan cocokkan gambar berdasarkan warna bunga.", "image": ""},
    {"id": "lam-4", "name": "Matching Head Animal", "category": "Mainan Laminasi", "price": 43000, "badge": "", "emoji": "🦁", "desc": "Cocokkan kepala dan tubuh 15 macam hewan dengan cara menjepit.", "image": ""},
    {"id": "kar-2", "name": "Colour Matching Fish", "category": "Mainan Kardus", "price": 18000, "badge": "", "emoji": "🐠", "desc": "Masukkan cotton bud sesuai warna duri ikan sambil melatih kreativitas.", "image": ""},
]


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, fmt, *args):
        pass

    def respond_json(self, status, data, headers=()):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        for key, value in headers:
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def session_token(self):
        cookies = self.headers.get("Cookie", "")
        for part in cookies.split(";"):
            key, separator, value = part.strip().partition("=")
            if separator and key == "admin_session":
                return value
        return ""

    def is_admin(self):
        return self.session_token() in SESSIONS

    def read_products(self):
        try:
            with PRODUCTS_FILE.open(encoding="utf-8") as file:
                data = json.load(file)
            return data if isinstance(data, list) else DEFAULT_PRODUCTS
        except FileNotFoundError:
            return DEFAULT_PRODUCTS
        except (OSError, json.JSONDecodeError):
            return DEFAULT_PRODUCTS

    def read_settings(self):
        try:
            with SETTINGS_FILE.open(encoding="utf-8") as file:
                data = json.load(file)
            return data if isinstance(data, dict) else DEFAULT_SETTINGS
        except FileNotFoundError:
            return DEFAULT_SETTINGS
        except (OSError, json.JSONDecodeError):
            return DEFAULT_SETTINGS

    def validate_settings(self, payload):
        if not isinstance(payload, dict):
            raise ValueError("Pengaturan toko tidak valid.")
        name = str(payload.get("storeName", "")).strip()
        description = str(payload.get("storeDescription", "")).strip()
        seller_phone = re.sub(r"\D", "", str(payload.get("sellerPhone", "")))
        seller_address = str(payload.get("sellerAddress", DEFAULT_SETTINGS["sellerAddress"])).strip()
        bank_name = str(payload.get("bankName", "")).strip()
        bank_number = re.sub(r"\D", "", str(payload.get("bankNumber", "")))
        bank_holder = str(payload.get("bankHolder", "")).strip()
        if seller_phone.startswith("00"):
            seller_phone = seller_phone[2:]
        if seller_phone.startswith("0"):
            seller_phone = "62" + seller_phone[1:]
        elif seller_phone.startswith("8"):
            seller_phone = "62" + seller_phone
        if not name or len(name) > 80:
            raise ValueError("Nama toko wajib diisi (maksimal 80 karakter).")
        if not description or len(description) > 500:
            raise ValueError("Deskripsi toko wajib diisi (maksimal 500 karakter).")
        if not re.fullmatch(r"62\d{8,15}", seller_phone):
            raise ValueError("Nomor WhatsApp penjual tidak valid.")
        if not seller_address or len(seller_address) > 240:
            raise ValueError("Alamat penjual wajib diisi (maksimal 240 karakter).")
        if not bank_name or len(bank_name) > 50:
            raise ValueError("Nama bank wajib diisi (maksimal 50 karakter).")
        if not re.fullmatch(r"\d{6,30}", bank_number):
            raise ValueError("Nomor rekening harus berisi 6–30 digit.")
        if not bank_holder or len(bank_holder) > 100:
            raise ValueError("Nama pemilik rekening wajib diisi (maksimal 100 karakter).")
        return {
            "storeName": name,
            "storeDescription": description,
            "sellerPhone": seller_phone,
            "sellerAddress": seller_address,
            "bankName": bank_name,
            "bankNumber": bank_number,
            "bankHolder": bank_holder,
        }

    def read_json_body(self, max_length):
        length = int(self.headers.get("Content-Length", "0"))
        if length < 1 or length > max_length:
            raise ValueError("Ukuran data tidak valid.")
        if self.headers.get_content_type() != "application/json":
            raise ValueError("Format data tidak valid.")
        return json.loads(self.rfile.read(length))

    def validate_products(self, payload):
        if not isinstance(payload, list) or len(payload) > 100:
            raise ValueError("Daftar produk tidak valid.")
        result = []
        seen_ids = set()
        for item in payload:
            if not isinstance(item, dict):
                raise ValueError("Data produk tidak valid.")
            product_id = str(item.get("id", ""))
            name = str(item.get("name", "")).strip()
            category = str(item.get("category", ""))
            description = str(item.get("desc", "")).strip()
            badge = str(item.get("badge", "")).strip()
            emoji = str(item.get("emoji", "🧸")).strip() or "🧸"
            image = str(item.get("image", ""))
            price = item.get("price")
            package_contents = item.get("packageContents", [])
            functions = item.get("functions", [])
            if not isinstance(package_contents, list) or not isinstance(functions, list):
                raise ValueError("Isi paket dan fungsi produk harus berupa daftar.")
            if any(not isinstance(value, str) or not value.strip() or len(value.strip()) > 150 for value in package_contents + functions):
                raise ValueError("Setiap isi paket dan fungsi harus berupa teks maksimal 150 karakter.")
            if len(package_contents) > 20 or len(functions) > 20:
                raise ValueError("Isi paket dan fungsi maksimal 20 item.")
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", product_id) or product_id in seen_ids:
                raise ValueError("ID produk tidak valid atau duplikat.")
            if not name or len(name) > 120 or category not in ("Mainan Laminasi", "Mainan Kardus"):
                raise ValueError("Nama atau kategori produk tidak valid.")
            if not description or len(description) > 2000 or len(badge) > 40 or len(emoji) > 12:
                raise ValueError("Deskripsi atau badge terlalu panjang.")
            if isinstance(price, bool) or not isinstance(price, int) or price < 0 or price > 100_000_000:
                raise ValueError("Harga produk tidak valid.")
            if len(image) > 1_500_000:
                raise ValueError("Gambar terlalu besar. Pilih gambar yang lebih kecil.")
            if image and not (image.startswith("https://") or re.fullmatch(r"data:image/(?:jpeg|png|webp);base64,[A-Za-z0-9+/=]+", image)):
                raise ValueError("Format gambar tidak didukung.")
            seen_ids.add(product_id)
            result.append({
                "id": product_id, "name": name, "category": category, "price": price,
                "badge": badge, "emoji": emoji, "desc": description, "image": image,
                "packageContents": [value.strip() for value in package_contents],
                "functions": [value.strip() for value in functions],
            })
        return result

    def do_GET(self):
        route = urlparse(self.path).path
        if route == "/api/products":
            self.respond_json(200, self.read_products())
            return
        if route == "/api/settings":
            self.respond_json(200, self.read_settings())
            return
        if route == "/api/session":
            if self.is_admin():
                self.respond_json(200, {"authenticated": True})
            else:
                self.respond_json(401, {"authenticated": False})
            return
        if route.startswith("/api/"):
            self.respond_json(404, {"error": "Not found"})
            return
        if route == "/":
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self):
        route = urlparse(self.path).path
        if route == "/api/login":
            expected = os.environ.get("ADMIN_PASSWORD", "")
            if not expected:
                self.respond_json(503, {"error": "Login admin belum dikonfigurasi di server."})
                return
            try:
                length = min(int(self.headers.get("Content-Length", "0")), 4096)
                payload = json.loads(self.rfile.read(length))
            except (ValueError, json.JSONDecodeError):
                self.respond_json(400, {"error": "Permintaan login tidak valid."})
                return
            supplied = str(payload.get("password", ""))
            if not hmac.compare_digest(supplied, expected):
                self.respond_json(401, {"error": "Password salah. Coba lagi."})
                return
            token = secrets.token_urlsafe(32)
            SESSIONS.add(token)
            secure_cookie = "; Secure" if os.environ.get("RENDER") else ""
            self.respond_json(200, {"authenticated": True}, (("Set-Cookie", f"admin_session={token}; HttpOnly; SameSite=Lax; Path=/{secure_cookie}"),))
            return
        if route == "/api/logout":
            SESSIONS.discard(self.session_token())
            self.respond_json(200, {"authenticated": False}, (("Set-Cookie", "admin_session=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0"),))
            return
        self.respond_json(404, {"error": "Not found"})

    def do_PUT(self):
        route = urlparse(self.path).path
        if route not in ("/api/products", "/api/settings"):
            self.respond_json(404, {"error": "Not found"})
            return
        if not self.is_admin():
            self.respond_json(401, {"error": "Login admin diperlukan."})
            return
        try:
            if route == "/api/products":
                data = self.validate_products(self.read_json_body(20_000_000))
                destination = PRODUCTS_FILE
                result = {"products": data}
            else:
                data = self.validate_settings(self.read_json_body(10_000))
                destination = SETTINGS_FILE
                result = {"settings": data}
            temporary_file = destination.with_suffix(".json.tmp")
            temporary_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            temporary_file.replace(destination)
        except (ValueError, json.JSONDecodeError) as error:
            self.respond_json(400, {"error": str(error)})
            return
        except OSError:
            self.respond_json(500, {"error": "Gagal menyimpan katalog di server."})
            return
        self.respond_json(200, result)


if __name__ == "__main__":
    server = ThreadingHTTPServer((os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", "8000"))), Handler)
    print(f"Serving {ROOT} on port {server.server_port}", flush=True)
    server.serve_forever()

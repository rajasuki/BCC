# BCC

Bot farming **Clash of Clans** berbasis computer vision. Bot melihat layar emulator lewat ADB,
mengenali kondisi layar, membaca loot, lalu melakukan tap otomatis — tanpa API game dan tanpa
modifikasi aplikasi.

Alur kerja: Home → menu Attack → Army → cari lawan (Next) sampai loot memenuhi threshold →
drop pasukan → tunggu battle selesai → Return Home, diulang sebanyak `ITERATIONS`.

---

## Fitur

- Mengenali layar (home, attack menu, scout, battle, result) dari template gambar.
- Membaca angka gold/elixir/dark elixir langsung dari layar (tanpa OCR eksternal).
- Melewati base yang loot-nya di bawah threshold (`Next`).
- Menghancurkan air defense dengan lightning, lalu menyebar pasukan di sekitar base.
- Mode `--show` untuk melihat apa yang bot lihat dan putuskan secara live.
- Mode `--save` untuk merekam base, battle, dan frame sebagai data training.

---

## Persyaratan

| Kebutuhan | Keterangan |
|---|---|
| **Windows 10/11** | Tutorial ini ditulis untuk Windows; Linux/macOS bisa menyesuaikan perintahnya. |
| **Python 3.11 atau 3.12** | 3.12 dipakai di CI. Python 3.13+ belum diuji. |
| **BlueStacks 5** | Emulator Android dengan ADB diaktifkan. |
| **Android SDK Platform-Tools** | Menyediakan `adb.exe`. |
| **FFmpeg** | Hanya untuk mode `--show`. |
| **Clash of Clans** | Sudah login dan berada di home village. |

> Resolusi emulator **wajib 1920×1080 (landscape)**. Semua template dan koordinat tap dihitung
> pada resolusi ini; resolusi lain membuat layar tidak dikenali dan tap meleset.

---

## 1. Clone repository

```powershell
git clone https://github.com/rajasuki/BCC.git
cd BCC
```

## 2. Siapkan Python dan dependency

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

PyTorch berukuran besar. Untuk mempercepat instalasi di mesin tanpa GPU NVIDIA, pasang versi CPU
terlebih dahulu:

```powershell
pip install torch==2.15.0 torchvision==0.29.2 --index-url https://download.pytorch.org/whl/cpu
```

Lalu instal sisanya:

```powershell
pip install -r requirements.txt
```

> Jika PowerShell menolak aktivasi venv, jalankan sekali:
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

## 3. Siapkan ADB (Android SDK Platform-Tools)

1. Unduh **SDK Platform-Tools for Windows** dari
   <https://developer.android.com/tools/releases/platform-tools>.
2. Ekstrak ke `C:\platform-tools`.
3. Tambahkan `C:\platform-tools` ke `PATH` (Environment Variables → Path → New).
4. Buka terminal baru, lalu cek:

```powershell
adb version
```

`adbutils` (dependency bot) akan mencari `adb` dari `PATH`. Kalau lokasinya tidak standar,
set variabel berikut:

```powershell
$env:ADBUTILS_ADB_PATH = "D:\tools\platform-tools\adb.exe"
```

## 4. Siapkan BlueStacks

1. Buka **BlueStacks 5** → **Settings** → **Display**.
2. Set resolusi **1920×1080**, orientasi **Landscape**.
3. Masuk ke **Settings** → **Advanced** → aktifkan **Android Debug Bridge**.
4. Catat port ADB yang ditampilkan (biasanya `5555`; port runtime sering `5556`).
5. Buka Clash of Clans, login, dan pastikan berada di **home village**.

> Jangan minimize jendela BlueStacks saat bot berjalan. Emulator yang tertutup/minimize
> membuat capture melambat dan bot bisa kehilangan frame.

## 5. Hubungkan bot ke emulator

```powershell
adb connect 127.0.0.1:5555
adb devices
```

Output `adb devices` harus menampilkan device dengan status `device`:

```
List of devices attached
127.0.0.1:5555  device
```

Jika port BlueStacks berbeda, set serialnya:

```powershell
# PowerShell
$env:COC_ADB_SERIAL = "127.0.0.1:5556"

# Command Prompt
set COC_ADB_SERIAL=127.0.0.1:5556
```

Tanpa `COC_ADB_SERIAL`, bot mencoba `127.0.0.1:5556`, lalu `127.0.0.1:5555`, lalu `emulator-5554`.

## 6. Jalankan bot

Uji koneksi dan pengenalan layar tanpa melakukan tap:

```powershell
python main.py --dry-run
```

Jika layar berhasil dikenali, jalankan farming:

```powershell
python main.py
```

Opsi lain:

```powershell
python main.py --show      # jendela live: layar + hasil deteksi + keputusan bot
python main.py --save      # rekam base/battle/frame ke templates/scout
python main.py --no-save   # paksa tidak merekam (default)
```

Tekan `q` atau `Esc` pada jendela `--show` untuk berhenti.

> `--show` membutuhkan **FFmpeg** di `PATH`. Instal dengan `winget install Gyan.FFmpeg`,
> lalu buka terminal baru. Tanpa FFmpeg, mode biasa (`python main.py`) tetap berjalan.

## 7. Konfigurasi

**Threshold loot — `policy/thresholds.py`**

```python
PRIORITY_GOLD = False        # aktifkan salah satu saja
PRIORITY_ELIXIR = False
PRIORITY_DARK_ELIXIR = False

MIN_GOLD = 500_000
MIN_ELIXIR = 500_000
MIN_DARK_ELIXIR = 5_000
MIN_TOTAL = 1_000_000        # dipakai jika ketiga priority False (gold + elixir)
```

Jika tidak ada priority yang aktif, bot memakai `MIN_TOTAL` (gold + elixir).
`MAX_NEXTS` membatasi berapa kali `Next` berturut-turut sebelum base berikutnya tetap diserang.

**Pasukan dan jumlah battle — `main.py`**

```python
ITERATIONS = 40
DECK = (("troop", 11), ("hero", 1), ("hero", 1), ("spell", 9))
```

`DECK` harus sesuai urutan slot pasukan di game (kiri ke kanan):

- `troop` — tap kartu, lalu drop sebanyak `count`.
- `hero` — tap kartu, satu drop; ability aktif otomatis setelah `HERO_ABILITY_DELAY` detik.
- `spell` — lightning, dipakai ke air defense lebih dulu.

Sesuaikan `DECK` dengan komposisi pasukanmu sebelum menjalankan bot.

## 8. Menjalankan test (opsional)

Frame test (~222 MB) tidak disimpan di git, melainkan di Release `frames-v1`:

```powershell
python -m tools.frames fetch
python -m pytest -q
```

Jika `fetch` gagal 404, pastikan Release `frames-v1` sudah dibuat dan berisi `frames.zip`.

---

## Troubleshooting

**`no online ADB device`**
- Pastikan BlueStacks berjalan dan ADB diaktifkan.
- Jalankan `adb connect 127.0.0.1:5555`, lalu `adb devices`.
- Coba `adb kill-server` lalu ulangi.
- Set `COC_ADB_SERIAL` sesuai port yang terlihat di pengaturan BlueStacks.

**Layar tidak dikenali / tap meleset**
- Pastikan resolusi emulator **1920×1080 landscape**.
- Tutup dialog/popup game yang menutupi layar.
- Jalankan `python main.py --show` untuk melihat apa yang dideteksi bot.

**`ffmpeg` tidak ditemukan saat `--show`**
- Instal FFmpeg dan pastikan `ffmpeg -version` berhasil di terminal baru.

**Instalasi `torch` lambat / disk penuh**
- Pakai wheel CPU seperti pada langkah 2; wheel default Linux/Windows bisa menarik library CUDA
  berukuran beberapa GB.

**Test gagal mengambil frame**
- Buat Release `frames-v1` di repo ini dan unggah `frames.zip`, lalu jalankan ulang
  `python -m tools.frames fetch`.

---

## Struktur project

```
capture/     capture layar dan stream video lewat ADB
control/     tap pada device
policy/      aturan loot, navigasi layar, dan pemakaian spell
vision/      deteksi building, tombol, digit loot, dan overlay
templates/   template gambar (tombol, digit, frame test)
models/      model YOLO untuk deteksi building
tests/       test suite (berjalan pada frame tersimpan)
tools/       utilitas dataset, training, dan frame
main.py      entry point bot
```

---

## Catatan

- Gunakan dengan risiko sendiri. Bot ini melakukan tap otomatis pada akun game-mu.
- Jangan bagikan file konfigurasi pribadi atau data akun.
- Frame test diunduh dari Release, bukan disimpan di repository.

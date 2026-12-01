# Analisa `sudo_input.txt` vs Kondisi Terkini Joki

> Dokumen ini dibuat dari pembacaan kode dan pengujian langsung pada
> `/home/budi/joki`. Semua nomor baris mengacu pada kondisi file saat analisa
> ini dibuat. Dokumen ini merupakan versi sinkronisasi dari analisa sebelumnya
> yang sudah mencerminkan perbaikan yang telah diterapkan.

---

## 0. Yang saya periksa dan jalankan

- Membaca `sudo_input.txt`, lalu `joki/tools/shell.py`, `joki/utils.py`,
  `joki/state.py`, `joki/tui.py`, `joki/cli.py`, `joki/display.py`,
  `joki/executor.py`, `joki/constants.py`, `tests/test_sudo_prompt.py`,
  `tests/test_sudo_detection.py`, `tests/test_shell.py`, dan tes sudo di
  `tests/test_tui.py`.
- Menjalankan tes: `tests/test_sudo_prompt.py` + `tests/test_sudo_detection.py`
  + `tests/test_shell.py` → **48 passed**; tes TUI terkait sudo/password →
  lulus.
- Membuat demo `sudo` palsu untuk membuktikan jalur yang lolos deteksi vs tidak.
- Lingkungan mesin ini: **Ubuntu 26.04.1 LTS**, **Python 3.14.4**, `sudo`
  adalah **sudo-rs 0.2.13-0ubuntu1.2**, user `budi` ada di grup `sudo`. Shell
  tool saya bukan TTY; PTY Joki memakai `/dev/pts/1`.

---

## 1. Ringkasan Eksekutif

**Penyebab utama (deteksi `sudo` yang tidak lengkap + sudo berjalan di PTY
tanpa handler password) SUDAH DIPERBAIKI.** Kode terkini sudah menangkap
token `sudo` di posisi mana pun, dan PTY (`_shell_execute` dan
`_run_with_pty`) sekarang memiliki handler prompt sudo yang menjawab lewat
`_prompt_sudo()`. Wrapper `_run_elevated()` sudah tidak lagi merusak perintah
compound (`cd ... && sudo ...`, pipeline, beberapa sudo).

Sisa masalah yang masih terbuka:

1. **`_run_popen_with_idle()` (fallback tanpa PTY)** — belum memiliki handler
   prompt sudo. Jika PTY tidak tersedia dan perintah ber-sudo dijalankan lewat
   jalur ini, akan stuck.
2. **`handle_run_tests()`** — masih menjalankan perintah test via
   `subprocess.run` tanpa deteksi sudo. Risiko relatif rendah (framework test
   umumnya tidak butuh sudo), tetapi belum ditangani.
3. **Skrip internal** (`run_command(cmd="bash deploy.sh")` di mana `deploy.sh`
   memanggil sudo) — sudah tertangani secara parsial melalui fallback prompt
   PTY (7.2), karena sudo akan muncul di output PTY dan dipicu handler-nya.

Gejala "kadang muncul, kadang tidak" sekarang sangat jarang, kecuali pada
kasus di atas.

---

## 2. Perbandingan `sudo_input.txt` dengan Kondisi Terkini

| Klaim / asumsi di `sudo_input.txt` | Kondisi terkini | Status |
|---|---|---|
| Shell PTY persisten + pyte untuk `run_command` | Benar: `_get_pty_session()` `shell.py:92-151`, `_shell_execute()` `shell.py:275-405`, `_run_with_pty()` `shell.py:408-497` | FAKTA |
| Fungsi terpisah `_prompt_sudo`, `_run_elevated`, cache global | Benar: `utils.py:21-81`, `utils.py:126-155`, `_SUDO_PASSWORD` di `state.py:789` | FAKTA |
| Ada cancel monitor dan spinner yang mengubah mode terminal | Benar: `state.py:879-907`, `display.py:261-328` | FAKTA |
| TUI memakai dialog; non-TUI memakai input terminal | Benar: `utils.py:45-47` → `state.py:289-304` → `tui.py:1042-1044` / `tui.py:1080-1084`; non-TUI `getpass` di `utils.py:49-81` | FAKTA |
| "Deteksi sudo hanya memeriksa awal perintah" (hipotesis a) | **Sudah diperbaiki.** `_is_elevated_cmd()` sekarang menggunakan `_SUDO_ANYWHERE_RE` yang mendeteksi `sudo` di posisi mana pun (`shell.py:593-614`). | DIPERBAIKI |
| "Cache password global kedaluwarsa / tidak sinkron" (hipotesis b) | Cache global, divalidasi `sudo -n true` (`utils.py:26-38`). Tiket sudo di terminal utama masih tidak selalu berlaku untuk PTY (sudo-rs per terminal), tetapi fallback prompt PTY menutup celah ini. | DIPERBAIKI SEBAGIAN |
| "Modal dipanggil dari thread yang salah" (hipotesis c) | Untuk TUI, pola sudah benar: worker thread hanya mengirim request ke queue, dialog dijalankan di UI thread (`state.py:289-304`, `tui.py:1042-1044`). Sekarang juga punya timeout 300 detik. | DIBANTAH untuk TUI |
| "Prompt sudo tidak dikenali di output PTY" (hipotesis d) | **Sudah diperbaiki.** `_SUDO_PTY_RE` deteksi prompt di output PTY, lalu jawab via `_prompt_sudo()` di `_shell_execute()` (`:356-374`) dan `_run_with_pty()` (`:464-477`). | DIPERBAIKI |
| "Idle/timeout mematikan shell sebelum dialog" (hipotesis e) | Di jalur tidak terdeteksi (sisa), idle timeout masih mengakhiri gantung. `idle_timeout_s` sudah diperbaiki agar tidak jadi 0 bila < 1000 ms (`shell.py:759`). | DIDUKUNG sebagai akibat |
| "Mode non-interaktif menolak/menunggu tanpa pesan" (hipotesis f) | `_prompt_sudo()` masih tidak memeriksa `isatty()` sebelum `getpass` (`utils.py:49-56`). Bisa EOF atau menunggu `/dev/tty`. | BELUM DIPERBAIKI |
| Tes `sudo` sudah ada | `tests/test_sudo_prompt.py` dan `tests/test_sudo_detection.py` sudah ada dan lulus. `test_sudo_detection.py` menguji 21 kasus posisi sudo + 3 tes spesifik. | SUDAH ADA |
| Logging keputusan sudo | Sudah ada `_sudo_log()` (diaktifkan `JOKI_SUDO_DEBUG=1`) di `utils.py:108-123`. Prefix Rich `[sudo]` sudah di-escape di `shell.py:773`. | SUDAH ADA |

Catatan waktu file: `sudo_input.txt` 30 Nov 09:19; `utils.py` 30 Nov 19:16;
`shell.py` 28 Nov 14:02 (sudah diubah setelah analisa awal). Checkpoint
`session_20261128_131352` sudah menandai "perluas deteksi", "tambah logging",
dan "buat tes" sebagai selesai — dan kini sudah terwujud dalam kode.

---

## 3. Peta Alur Perintah Ber-Sudo (FAKTA, Kondisi Terkini)

### 3.1 Jalur yang terdeteksi (`sudo` ditemukan oleh `_is_elevated_cmd`)

1. `handle_run_command()` — `shell.py:705`.
   - Validasi `cmd` kosong (`:707-708`).
   - Blokir edit file via shell (`:710-723`).
   - Gate destruktif (`:729-749`); di TUI, gate ini memakai dialog konfirmasi
     `cli.py:483-537`.
   - Hitung `timeout_s` dan `idle_timeout_s` (`:751-760`).
   - Jika ada `cwd`, perintah diubah menjadi `cd {cwd} && {cmd}` (`:765-769`).
2. Deteksi: `_elevated, _elevated_cmd_rest = _is_elevated_cmd(cmd)` —
   `shell.py:771`, fungsi di `:601-614`.
3. Jika terdeteksi (`:772-781`):
   - `_console.print("[dim]\\[sudo] sudo terdeteksi: ...")` (`:773`) — prefix
     sekarang di-escape, tidak ditelan Rich markup.
   - `password = _prompt_sudo()` (`:774`).
   - `_prompt_sudo()` — `utils.py:21-81`:
     - Cache `_SUDO_PASSWORD` (`:26-38`); divalidasi `sudo -n true` (`:30-33`).
     - Jika root → `"__ROOT__"` (`:40-43`).
     - Jika TUI aktif → `_prompt_sudo_tui()` (`:45-47`).
     - Non-TUI → `getpass.getpass()` + validasi `sudo -S -v` (`:49-81`).
   - `_prompt_sudo_tui()` — `utils.py:84-105`:
     - `_request_tui_password()` (`:90`) → `state.py:289-304`.
     - Sekarang punya **timeout 300 detik** (`state.py:298-303`).
     - Request dikirim ke queue `_PASSWORD_KIND` (`state.py:297`), worker
       menunggu `threading.Event` (`state.py:299-302`).
     - TUI `_drain_queue()` menerima (`tui.py:1042-1044`), menampilkan
       `_PasswordDialog` (`tui.py:1080-1084`, dialog di `:225-265`).
     - Submit → `state._resolve_tui_password(rid, value)` (`tui.py:1090-1094`,
       `state.py:308-313`).
     - Password divalidasi `sudo -S -v` (`utils.py:97-101`), lalu disimpan ke
       `_SUDO_PASSWORD` (`:103`).
   - `_run_elevated(target_cmd, password, timeout=timeout_s)` (`:781`) —
     `utils.py:126-155`.
     - `sudo -S bash -c {cmd}` dengan `input=password+"\n"` (`:139-143`).
     - Root: jalankan `cmd` langsung (`:135-137`).
     - **Perbaikan:** seluruh compound command dijalankan dalam satu shell root,
       tidak lagi `sudo -S {cmd}` tunggal yang merusak `cd && sudo` / pipeline.
4. Selesai; keluarkan `[ELEVATED] SUCCESS/FAILED/TIMEOUT`.

### 3.2 Jalur yang tidak terdeteksi tapi ditangani oleh fallback PTY

Jika `_is_elevated_cmd()` mengembalikan `(None, cmd)` (mis. `sudo` dalam
string yang tidak cocok pola regex, atau `bash deploy.sh` yang memanggil sudo
di dalamnya):

1. `handle_run_command()` memilih:
   - `isInteractive=True` → `_run_with_pty()` (`:782-783`, `:408-497`), atau
   - default → `_shell_execute()` (`:784-785`, `:275-405`).
2. Keduanya membuat PTY persisten dengan `bash --norc --noprofile`
   (`:92-151`, `:412-418`).
3. `stty -echo` + `PS1=` + perintah ditulis ke master fd + marker (`:291`).
4. **Deteksi prompt sudo di output PTY** — sudah ada:
   - `_shell_execute()`: `shell.py:356-374` (`_SUDO_PTY_RE`, `_prompt_sudo()`,
     `os.write(master_fd, pw + "\n")`).
   - `_run_with_pty()`: `shell.py:464-477` (polanya sama).
   - Maksimal 3 prompt sudo ditangani (`sudo_answered < 3`).
5. Jika `sudo` meminta password di PTY:
   - Prompt dikenali oleh `_SUDO_PTY_RE`.
   - `_prompt_sudo()` dipanggil (modal TUI atau `getpass`).
   - Password ditulis ke master fd PTY.
   - `sudo` berjalan, output kembali normal.

### 3.3 Jalur yang BELUM ditangani (gap yang tersisa)

- **`_run_popen_with_idle()`** (`shell.py:215-272`): fallback tanpa PTY.
  stdin adalah `PIPE` yang tidak pernah diisi. Tidak ada handler prompt sudo.
  Jika PTY tidak tersedia (`_HAS_PTY = False` atau `_get_pty_session()` gagal)
  dan perintah ber-sudo dijalankan, akan stuck menunggu input.
- **`handle_run_tests()`** (`shell.py:984-1065`): menjalankan perintah test via
  `subprocess.run` tanpa deteksi sudo. Framework test umumnya tidak butuh sudo,
  tetapi jika test memanggil sudo, tidak akan ada dialog.
- **Non-TUI tanpa TTY** (`utils.py:49-56`): `getpass` bisa EOF atau menunggu
  `/dev/tty` yang tak terlihat (cron, CI, SSH tanpa pty).

---

## 4. Evaluasi Hipotesis a–g (Kondisi Terkini)

### a. Deteksi sudo tidak lengkap — **DIPERBAIKI**

`_is_elevated_cmd()` (`shell.py:601-614`) sekarang menggunakan:

```python
_SUDO_ANYWHERE_RE = re.compile(r"(?<![\w./-])sudo(?=\s|$)", re.IGNORECASE)
```

Semua kasus yang sebelumnya tidak terdeteksi sekarang terdeteksi:
```text
echo x\nsudo id          ← deteksi (baris baru)
env sudo id              ← deteksi
timeout 30 sudo id       ← deteksi
nice -n 5 sudo id        ← deteksi
echo $(sudo id)          ← deteksi
find . -name x -exec sudo id {} ;  ← deteksi
printf '%s' x | xargs sudo id    ← deteksi
FOO=1 sudo id            ← deteksi
if true; then sudo id; fi        ← deteksi
while true; do sudo id; done     ← deteksi
bash -lc 'sudo id'       ← deteksi
```

Konsekuensi: `echo "sudo"` juga dianggap elevated → modal muncul padahal tidak
perlu. Itu jauh lebih baik daripada menggantung.

### b. Cache/timestamp/tty tidak sinkron — **DIDUKUNG, sebagai penguat**

FAKTA kode:
- Cache hanya satu global `_SUDO_PASSWORD` (`state.py:789`, `utils.py:26-38`).
- Validasi cache dijalankan di **proses utama**: `sudo -n true` (`utils.py:30-33`).
- Perintah elevated dijalankan di subprocess terpisah: `sudo -S bash -c cmd`
  (`utils.py:139-143`).
- PTY terpisah punya tty `/dev/pts/N` sendiri (`shell.py:104-109`).

FAKTA lingkungan: sudo-rs memakai record per terminal (man page `sudoers(5)`),
tty PTY `/dev/pts/1` berbeda dari terminal utama Joki.

DUGAAN: tiket sudo yang dibuat `_prompt_sudo()` di terminal utama **tidak
berlaku** untuk `sudo` yang berjalan di PTY. Tetapi fallback prompt PTY
(7.2 di bawah) menutup celah ini — prompt sudo di PTY akan dikenali dan
dijawab lewat dialog TUI / getpass.

### c. Dialog dari thread salah / race cancel monitor — **DIBANTAH untuk TUI**

FAKTA TUI:
- Worker thread hanya memanggil `_request_tui_password()` (`state.py:289-304`),
  yang mengirim ke queue dan menunggu `Event`.
- Dialog benar-benar dibuat/ditampilkan di UI thread lewat `_drain_queue()`
  (`tui.py:1020-1078`) dan `_request_password_ui()` (`tui.py:1080-1084`).
- Ini pola yang benar.

FAKTA yang sudah diperbaiki:
- `_request_tui_password()` sekarang punya **timeout 300 detik** (`state.py:
  298-303`). Jika queue tidak pernah diproses, worker tidak lagi menunggu
  selamanya.

Race yang masih ada (kasus tepi):
- TUI menyimpan satu `_pw_request_id` (`tui.py:878`). Jika dua request password
  datang bersamaan, request pertama bisa kehilangan jawaban. Di agent loop
  normal tool berjalan sekuensial, jadi ini kasus tepi.

### d. Prompt sudo tidak dikenali di output PTY — **DIPERBAIKI**

Sudah ada `_SUDO_PTY_RE` (`shell.py:595-598`) dan handler di
`_shell_execute()` (`:356-374`) serta `_run_with_pty()` (`:464-477`).

### e. Idle/timeout mematikan shell sebelum dialog — **DIDUKUNG sebagai akibat**

- Di jalur terdeteksi, dialog muncul sebelum `_run_elevated`, dan
  `_shell_execute` tidak dipakai.
- Di jalur tidak terdeteksi (yang sekarang ditangani fallback PTY), idle
  timeout masih bisa mengakhiri gantung jika fallback gagal menangkap prompt.
- `idle_timeout_s` sudah diperbaiki: `max(1, int(idle_ms) // 1000)` (`shell.py:
  759`), sehingga nilai < 1000 ms tidak lagi jadi 0 (nonaktif).

### f. Mode non-interaktif — **BELUM DIPERBAIKI untuk lingkungan tanpa TTY**

- `_prompt_sudo()` tidak memeriksa `_HAS_TTY`/`sys.stdin.isatty()` sebelum
  `getpass` (`utils.py:49-56`).
- Jika tidak ada TTY dan tidak ada `/dev/tty`, `getpass` bisa EOF → `EOFError`
  → return `None` → `[CANCELLED]`.
- Jika `/dev/tty` ada tetapi tidak terlihat (background/cron/tmux detach),
  `getpass` bisa menunggu di sana tanpa terlihat.

### g. Penyebab lain yang ditemukan (kondisi terkini)

1. **`_run_popen_with_idle()` (fallback tanpa PTY)** — tidak ada handler sudo.
   stdin `PIPE` tidak pernah diisi. **BELUM DIPERBAIKI.**
2. **`handle_run_tests()`** — tidak ada deteksi sudo. **BELUM DIPERBAIKI.**
3. **Skrip internal** (`bash deploy.sh` yang memanggil sudo) — sudah tertangani
   secara parsial melalui fallback prompt PTY (sudo muncul di output PTY).

---

## 5. Urutan Penyebab (Paling Mungkin → Kurang Mungkin, Kondisi Terkini)

1. **`_run_popen_with_idle()` tanpa PTY + sudo** — sudo berjalan tanpa handler
   prompt, stdin PIPE tidak diisi. Stuck. **(Gap terbesar yang tersisa)**
2. **`handle_run_tests()` dengan sudo** — `subprocess.run` tanpa deteksi sudo.
3. **Non-TUI tanpa TTY** — `getpass` EOF atau menunggu `/dev/tty` tak terlihat.
4. **TUI timeout** — sudah diperbaiki (300 detik), hanya masalah jika UI thread
   macet atau teardown.

---

## 6. Cara Mereproduksi Tanpa Sudo Sungguhan

### 6.1 Demo sudo palsu

Buat `sudo` palsu di PATH (contoh di `/tmp/joki_sudo_demo.py`):

```bash
#!/bin/bash
args=("$@")
if [ "${args[0]}" = "-n" ]; then exit 0; fi
if [ "${args[0]}" = "-S" ]; then shift; fi
if [ "$1" = "-v" ]; then IFS= read -r pw; [ "$pw" = "secret" ] && exit 0 || exit 1; fi
echo "[sudo] password for user:" >&2
IFS= read -r pw || exit 1
if [ "$pw" = "secret" ]; then exec "$@"; else echo "Sorry, try again." >&2; exit 1; fi
```

Lalu:
```python
sh._prompt_sudo = lambda: "secret"
sh.handle_run_command({"cmd": "sudo id", ...})          # → [ELEVATED] SUCCESS
sh.handle_run_command({"cmd": "echo before\nsudo id", ...})  # → [ELEVATED] SUCCESS (fallback PTY)
sh.handle_run_command({"cmd": "bash deploy.sh", ...})   # deploy.sh memanggil sudo → fallback PTY menangkap
```

### 6.2 Tes pytest yang sudah ada

File `tests/test_sudo_detection.py` (sudah ada, 24 tes):

```python
@pytest.mark.parametrize("cmd", [
    "sudo id",
    "echo x\nsudo id",
    "env sudo id",
    "timeout 30 sudo id",
    "nice -n 5 sudo id",
    "echo $(sudo id)",
    "echo `sudo id`",
    "find . -name x -exec sudo id {} ;",
    "printf '%s' x | xargs sudo id",
    "FOO=1 sudo id",
    "if true; then sudo id; fi",
    "while true; do sudo id; done",
    "bash -lc 'sudo id'",
    "cd /tmp && sudo apt update",
    "echo hi | sudo tee /etc/x",
])
def test_sudo_di_posisi_apa_pun_terdeteksi(cmd):
    elevated, _ = shell._is_elevated_cmd(cmd)
    assert elevated, f"sudo tidak terdeteksi pada: {cmd!r}"
```

Semua tes lulus: **48 passed** (`test_sudo_prompt.py` + `test_sudo_detection.py`
+ `test_shell.py`).

---

## 7. Perbaikan yang Sudah Diterapkan (7.1–7.7)

Semua rekomendasi analisa sebelumnya sudah diterapkan:

### 7.1 Deteksi `sudo` di posisi mana pun ✅
`shell.py:593-614` — `_SUDO_ANYWHERE_RE` + `_is_elevated_cmd()`.

### 7.2 Fallback prompt sudo di PTY ✅
- `_shell_execute()`: `shell.py:356-374`.
- `_run_with_pty()`: `shell.py:464-477`.
- `_SUDO_PTY_RE`: `shell.py:595-598`.

### 7.3 `_run_elevated()` tidak merusak compound command ✅
`utils.py:126-155` — `sudo -S bash -c "{cmd}"` dengan `input=password+"\n"`.

### 7.4 Tool lain menolak sudo ✅
- `handle_test_and_fix()`: `shell.py:879-889` — `[DITOLAK]` jika sudo.
- `handle_sandbox_run()`: `shell.py:951-957` — `[DITOLAK]` jika kode ber-sudo.

### 7.5 TUI timeout request password ✅
`state.py:289-305` — `deadline = time.time() + 300`, worker tidak lagi
menunggu selamanya.

### 7.6 Logging terstruktur ✅
`utils.py:108-123` — `_sudo_log()` diaktifkan `JOKI_SUDO_DEBUG=1`, tulis ke
`/tmp/joki_sudo.log`. Prefix Rich `[sudo]` di-escape di `shell.py:773`.

### 7.7 Perbaikan kecil ✅
- `idle_timeout_s = max(1, int(idle_ms) // 1000)` (`shell.py:759`).
- Tes `tests/test_sudo_prompt.py` sudah pakai `timeout` (bukan `timeout_ms`).

---

## 8. Langkah Verifikasi

1. **Lengkapi lingkungan:**
   ```bash
   sudo -V
   tty
   ```

2. **Cek tiket sudo:**
   ```bash
   sudo -n true; echo "rc=$?"
   sudo -k
   sudo -n true; echo "rc=$?"   # harus gagal setelah -k
   ```

3. **Bandingkan tty proses utama vs PTY Joki:**
   ```bash
   PYTHONPATH=/home/budi/joki ./venv/bin/python - <<'EOF'
   import os
   from joki.tools.shell import _shell_execute
   print("main:", os.ttyname(0) if os.isatty(0) else "not a tty")
   print("pty :", _shell_execute("tty"))
   EOF
   ```

4. **Jalankan tes yang ada:**
   ```bash
   cd /home/budi/joki
   ./venv/bin/python -m pytest tests/test_sudo_prompt.py tests/test_sudo_detection.py tests/test_shell.py -q
   ./venv/bin/python -m pytest tests/test_tui.py -q -k "sudo or password"
   ```
   Saat ini: **48 passed**.

5. **Reproduksi manual di TUI:**
   - `sudo id` → harus muncul dialog.
   - `true` lalu newline `sudo id` → harus muncul dialog (fallback PTY), bukan `[STUCK]`.
   - `env sudo id`, `timeout 30 sudo id`, `echo $(sudo id)`, `bash -lc 'sudo id'` → matriks yang sama.
   - `run_command(cmd="sudo id", cwd="/tmp")` → harus `[ELEVATED] SUCCESS`, bukan `FAILED`.
   - `test_and_fix(cmd="sudo id")` → `[DITOLAK]`.
   - Buat `/tmp/deploy.sh` berisi `sudo id`, lalu `run_command(cmd="bash /tmp/deploy.sh")` → dialog muncul via fallback PTY.

6. **Setelah patch, ulangi regresi:**
   ```bash
   ./venv/bin/python -m pytest tests/test_sudo_prompt.py tests/test_sudo_detection.py \
     tests/test_shell.py tests/test_executor.py tests/test_tui.py -q
   ```

---

## 9. Kesimpulan Singkat

- **FAKTA:** Semua perbaikan utama dari analisa sebelumnya sudah diterapkan
  (deteksi `sudo` di mana pun, fallback prompt PTY, wrapper `_run_elevated`
  yang benar, penolakan sudo di `test_and_fix`/`sandbox_run`, timeout TUI,
  logging terstruktur, dan tes deteksi).
- **FAKTA:** 48 tes lulus (`test_sudo_prompt.py` + `test_sudo_detection.py` +
  `test_shell.py`).
- **GAP TERSESA:** `_run_popen_with_idle()` (fallback tanpa PTY) masih belum
  punya handler prompt sudo; `handle_run_tests()` belum deteksi sudo; non-TUI
  tanpa TTY masih rentan `getpass` EOF.
- **Rekomendasi lanjutan:** tambahkan handler sudo ke `_run_popen_with_idle()`
  (arahkan ke PTY jika memungkinkan), dan tambahkan deteksi sudo ke
  `handle_run_tests()`.

Saya belum mengubah kode apa pun dalam analisis ini. Semua perbaikan
terdokumentasi di atas sudah ada dalam kode terkini di `/home/budi/joki/`.
import getpass
import os
import subprocess

from joki import state
from joki.display import _color_error, _color_warn, _pause_spinner, _resume_spinner
from joki.state import (
    _MONITOR_PAUSED,
    _SUDO_PASSWORD,
    _console,
    _request_tui_password,
)

__all__ = [
    "_is_admin", "_prompt_sudo", "_run_elevated",
]

def _is_admin():
    """Check if current process has admin/root privileges."""
    try:
        return os.geteuid() == 0
    except AttributeError:
        return True


def _prompt_sudo():
    """Prompt user for sudo password and cache it for the session.
    Returns the password string, or '__ROOT__' if already admin, or None on cancel.
    """
    global _SUDO_PASSWORD
    if _SUDO_PASSWORD is not None:
        _console.print("[dim][sudo] password di-cache (cache hit)[/dim]")
        # Validasi cache masih berlaku (sudo timestamp belum expired).
        # Jika sudo butuh password lagi, abaikan cache dan minta ulang.
        r = subprocess.run(
            ["sudo", "-n", "true"],
            capture_output=True, text=True, timeout=5, check=False
        )
        if r.returncode != 0:
            _console.print("[dim][sudo] cache kedaluwarsa, meminta ulang password[/dim]")
            _SUDO_PASSWORD = None
        else:
            return _SUDO_PASSWORD

    if _is_admin():
        _SUDO_PASSWORD = "__ROOT__"
        _console.print("[dim][sudo] sudah root, tidak perlu password[/dim]")
        return _SUDO_PASSWORD

    if state._TUI_ACTIVE:
        _console.print("[dim][sudo] mode TUI, meminta password lewat dialog[/dim]")
        return _prompt_sudo_tui()

    _console.print("[dim][sudo] mode non-TUI, meminta password lewat getpass[/dim]")
    try:
        _pause_spinner()
        _MONITOR_PAUSED.set()
        try:
            _console.print("Autentikasi administrator (sudo) diperlukan:")
            while True:
                _SUDO_PASSWORD = getpass.getpass("  Password: ")
                r = subprocess.run(
                    ["sudo", "-S", "-v"],
                    input=_SUDO_PASSWORD + "\n",
                    capture_output=True, text=True, timeout=10, check=False
                )
                if r.returncode == 0:
                    _console.print("[dim][sudo] autentikasi berhasil[/dim]")
                    break
                _console.print("  Password salah!")
                _SUDO_PASSWORD = None
                _console.print("[dim][sudo] autentikasi gagal, coba lagi[/dim]")
            _console.print("  Autentikasi berhasil.")
        finally:
            _MONITOR_PAUSED.clear()
        _resume_spinner()
        return _SUDO_PASSWORD
    except (EOFError, KeyboardInterrupt):
        _console.print(f"\n[{_color_warn()}]  Autentikasi dibatalkan.[/{_color_warn()}]")
        _console.print("[dim][sudo] autentikasi dibatalkan pengguna[/dim]")
        _SUDO_PASSWORD = None
        return None
    except Exception:  # noqa: BLE001
        _console.print("[dim][sudo] autentikasi error[/dim]")
        _SUDO_PASSWORD = None
        return None


def _prompt_sudo_tui():
    """Prompt sudo lewat dialog TUI (worker thread) — validasi tetap pakai
    `sudo -S -v` sehingga credential ter-cache di timestamp sudo."""
    global _SUDO_PASSWORD
    message = "Masukkan password administrator (sudo):"
    while True:
        password = _request_tui_password(message)
        if password is None:
            _console.print(f"[{_color_warn()}]  Autentikasi dibatalkan.[/{_color_warn()}]")
            return None
        if not password:
            message = f"[{_color_error()}]Password tidak boleh kosong.[/{_color_error()}] Password administrator (sudo):"
            continue
        r = subprocess.run(
            ["sudo", "-S", "-v"],
            input=password + "\n",
            capture_output=True, text=True, timeout=10, check=False
        )
        if r.returncode == 0:
            _SUDO_PASSWORD = password
            return password
        message = f"[{_color_error()}]Password salah, coba lagi.[/{_color_error()}] Password administrator (sudo):"


def _sudo_log(event, **fields):
    """Log terstruktur untuk debug sudo (diaktifkan hanya jika JOKI_SUDO_DEBUG=1)."""
    if os.getenv("JOKI_SUDO_DEBUG") not in ("1", "true", "yes"):
        return
    try:
        import json
        import tempfile
        import time
        line = json.dumps(
            {"ts": time.time(), "event": event, "tui": state._TUI_ACTIVE, **fields},
            ensure_ascii=False,
        )
        with open(os.path.join(tempfile.gettempdir(), "joki_sudo.log"), "a") as f:
            f.write(line + "\n")
    except Exception:  # noqa: BLE001, S110
        pass


def _run_elevated(cmd, password, timeout=60):
    """Run command with root privileges using cached password.

    Seluruh perintah dijalankan dalam satu shell root (`sudo -S bash -c "cmd"`)
    agar perintah compound (`cd ... && sudo ...`, pipeline, beberapa sudo)
    tidak rusak oleh wrapper `sudo -S {cmd}` tunggal.

    Returns (stdout+stderr) string, or error message on failure."""
    try:
        if password == "__ROOT__":
            argv = ["bash", "-c", cmd]
            kw = {}
        else:
            argv = ["sudo", "-S", "bash", "-c", cmd]
            kw = {"input": password + "\n"}
        r = subprocess.run(
            argv, capture_output=True, text=True, timeout=timeout, check=False, **kw
        )
        output = (r.stdout or "") + (r.stderr or "")
        if not output.strip():
            output = "(no output)"
        if r.returncode == 0:
            return f"[ELEVATED] SUCCESS\n{output.strip()}"
        else:
            return f"[ELEVATED] FAILED (exit {r.returncode})\n{output.strip()}"
    except subprocess.TimeoutExpired:
        return f"[ELEVATED] TIMEOUT (>{timeout}s)"
    except Exception as e:  # noqa: BLE001
        return f"[ELEVATED] Error: {e}"


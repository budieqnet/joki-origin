import os

from joki.tools import shell as shell_mod
from joki.tools.shell import handle_run_command


def test_sudo_password_is_sent(monkeypatch, tmp_path):
    """Sudo palsu meminta password lewat stdin; handle_run_command harus
    mengirimkan password agar perintah berhasil, tidak stuck."""
    sudo_dir = tmp_path / "bin"
    sudo_dir.mkdir()
    sudo_bin = sudo_dir / "sudo"
    sudo_bin.write_text(
        """#!/bin/bash
echo "[sudo] password for user:" >&2
read -r pw
if [ "$pw" = "secret" ]; then shift; "$@"; else echo "Sorry, try again." >&2; exit 1; fi
""",
        encoding="utf-8",
    )
    sudo_bin.chmod(0o755)
    monkeypatch.setenv("PATH", str(sudo_dir) + os.pathsep + os.environ["PATH"])

    import joki.utils as u
    u._SUDO_PASSWORD = None

    # Tanpa TTY getpass akan hang; mock _prompt_sudo untuk simulasi input user.
    monkeypatch.setattr(shell_mod, "_prompt_sudo", lambda: "secret")

    out = handle_run_command(
        {"cmd": "sudo echo hello", "isInteractive": True, "timeout": 5000, "idle_timeout": 3000}
    )
    assert "hello" in out, f"Expected sudo to run, got: {out!r}"

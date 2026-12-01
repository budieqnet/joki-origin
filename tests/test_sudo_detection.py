import pytest
from joki.tools import shell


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


def test_sudo_leading_returns_sisa_cmd():
    elevated, rest = shell._is_elevated_cmd("sudo id")
    assert elevated == "sudo"
    assert rest == "id"


def test_sudo_non_leading_returns_full_cmd():
    elevated, rest = shell._is_elevated_cmd("echo x\nsudo id")
    assert elevated == "sudo"
    assert rest == "echo x\nsudo id"


def test_bukan_sudo_tidak_terdeteksi():
    elevated, _ = shell._is_elevated_cmd("ls -la")
    assert elevated is None

from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1]


def test_env_example_and_gitignore_defaults():
    env_example = (SRC_DIR / ".env.example").read_text(encoding="utf-8")
    assert "\nBACKEND_HOST=127.0.0.1\n" in env_example
    assert "\nBACKEND_HOST=0.0.0.0\n" not in env_example
    assert "\nFAST_PARSE_FORMATS=\n" in env_example
    assert "ALLOWED_TELEGRAM_USER_IDS=" in env_example
    assert "API_AUTH_TOKEN=" in env_example

    gitignore = (SRC_DIR / ".gitignore").read_text(encoding="utf-8")
    assert ".pids/" in gitignore


def test_shell_scripts_cross_platform_and_correct_ports():
    sccparser = (SRC_DIR / "sccparser").read_text(encoding="utf-8")
    assert sccparser.startswith("#!/usr/bin/env bash")
    assert "((waited++))" not in sccparser
    assert "((stopped++))" not in sccparser
    assert "/api/health" in sccparser

    start = (SRC_DIR / "start").read_text(encoding="utf-8")
    assert "5050" not in start
    assert "/api/health" in start

    setup_sh = (SRC_DIR / "setup.sh").read_text(encoding="utf-8")
    for script in ("sccparser", "on", "off", "status", "install_sccparser.sh", "HEALTH_CHECK.sh"):
        assert script in setup_sh

    for name in ("on", "off", "status", "install_sccparser.sh"):
        content = (SRC_DIR / name).read_text(encoding="utf-8")
        assert content.startswith("#!/usr/bin/env bash")

    installer = (SRC_DIR / "install_sccparser.sh").read_text(encoding="utf-8")
    assert ".bashrc" in installer
    assert "$SCRIPT_DIR/sccparser" in installer
    assert "~/sccparser/sccparser" not in installer

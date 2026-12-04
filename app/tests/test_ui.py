"""Tests for terminal UI helpers (banner, panel, spinner)"""
from utils.banner import print_banner, print_panel, BANNER
from utils.spinner import Spinner


class TestBanner:
    def test_print_banner(self, capsys):
        print_banner()
        out = capsys.readouterr().out
        # Every art line is printed
        for line in BANNER:
            assert line in out

    def test_print_panel_rows(self, capsys):
        print_panel([("Model", "test/model"), ("Device", "CPU")], title="Session")
        out = capsys.readouterr().out

        assert "Session" in out
        assert "Model" in out
        assert "test/model" in out
        assert "CPU" in out
        # Box is drawn
        assert "╭" in out and "╰" in out and "│" in out

    def test_print_panel_alignment(self, capsys):
        import re
        print_panel([("A", "1"), ("Long label", "value")])
        strip = lambda s: re.sub(r'\033\[[0-9;]*m', '', s)
        lines = [strip(l) for l in capsys.readouterr().out.splitlines() if l.strip()]
        # All lines have equal display width
        widths = {len(l) for l in lines}
        assert len(widths) == 1

    def test_print_panel_no_title(self, capsys):
        print_panel([("key", "value")])
        out = capsys.readouterr().out
        assert "key" in out and "value" in out


class TestSpinner:
    def test_disabled_spinner_is_silent(self, capsys):
        # Non-TTY (pytest capture) -> disabled by default
        spinner = Spinner("thinking")
        assert spinner.enabled is False

        spinner.start()
        spinner.stop()
        assert capsys.readouterr().out == ""

    def test_stop_is_idempotent(self):
        spinner = Spinner("thinking", enabled=False)
        spinner.start()
        spinner.stop()
        spinner.stop()  # must not raise

    def test_enabled_spinner_writes_frames(self, capsys):
        import time
        spinner = Spinner("work", enabled=True)
        spinner.start()
        time.sleep(0.2)
        spinner.stop()
        out = capsys.readouterr().out
        assert "work" in out

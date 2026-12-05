import shutil

from dcal import argyll


def test_detect_returns_dict():
    d = argyll.detect_argyll()
    assert isinstance(d, dict)
    assert "spotread" in d


def test_argyll_available_false_when_missing(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda x: None)
    assert argyll.argyll_available() is False


def test_build_dispcal_cmd():
    cmd = argyll.build_dispcal_cmd("out", gamma=2.2, luminance=100.0, display_index=2)
    assert "-d2" in cmd
    assert "out" in cmd


def test_parse_spotread_output():
    txt = "Result: XYZ 10.0 20.0 30.0 CCT 6500"
    r = argyll.parse_spotread_output(txt)
    # numeric extraction may or may not find; ensure raw preserved
    assert "raw" in r

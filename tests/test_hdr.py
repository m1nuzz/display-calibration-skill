from dcal.hdr import is_hdr_enabled


def test_is_hdr_enabled_returns_bool() -> None:
    assert isinstance(is_hdr_enabled(), bool)

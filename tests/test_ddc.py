from dcal.ddc.backend import FakeDdcBackend
from dcal.ddc.controller import DdcController
from dcal.ddc.safety import VCP_BLOCKLIST, VCP_WHITELIST, SafetyError, check_write_allowed


def test_blocklist_not_overridable():
    for code in VCP_BLOCKLIST:
        try:
            check_write_allowed(code)
            raise AssertionError("should raise")
        except SafetyError:
            pass


def test_whitelist_allowed():
    for code in VCP_WHITELIST:
        check_write_allowed(code)  # no raise


def test_controller_write_and_readback():
    be = FakeDdcBackend()
    be.add_monitor("m1", caps="10 12 16")
    be.set_vcp("m1", 0x10, 50, 100)
    c = DdcController(be)
    assert c.write("m1", 0x10, 80) is True
    assert c.read("m1", 0x10) == (80, 100)


def test_controller_blocks_unsupported_write():
    be = FakeDdcBackend()
    be.add_monitor("m1", caps="10")
    be.set_vcp("m1", 0x10, 50, 100)
    c = DdcController(be)
    try:
        c.write("m1", 0x60, 1)
        raise AssertionError()
    except (SafetyError, ValueError):
        pass


def test_backup_restore(tmp_path):
    be = FakeDdcBackend()
    be.add_monitor("m1", caps="")
    be.set_vcp("m1", 0x10, 50, 100)
    be.set_vcp("m1", 0x12, 60, 100)
    c = DdcController(be)
    p = tmp_path / "backup.json"
    c.backup("m1", str(p))
    # change
    c.write("m1", 0x10, 90)
    # restore
    c.restore("m1", str(p))
    assert c.read("m1", 0x10)[0] == 50

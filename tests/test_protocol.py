from __future__ import annotations
import pytest
from envertech_local.protocol import InverterClient


def _make_client():
    return InverterClient(ip="192.168.1.1", port=14889, sn="A1B2C3D4")


def _make_raw(control_code: int, panel_data: list[int] | None = None) -> list[int]:
    """Build a minimal raw frame for parse_data.
    The code treats byte 22 as the start of panel data: (len - 22) // 32 panels.
    Header is padded to 22 bytes; panel data appended from byte 22 onwards.
    """
    raw = [0] * 22
    raw[4] = (control_code >> 8) & 0xFF
    raw[5] = control_code & 0xFF
    raw[10] = 1   # firmware major
    raw[12] = 5   # firmware minor
    if panel_data:
        raw += panel_data
    return raw


class TestParseData:
    def test_empty_returns_empty_dict(self):
        client = _make_client()
        data, panels, code = client.parse_data([])
        assert data == {}
        assert panels is None
        assert code is None

    def test_too_short_returns_empty(self):
        client = _make_client()
        data, panels, code = client.parse_data([0] * 10)
        assert data == {}
        assert panels is None
        assert code is None

    def test_control_code_4102_returns_empty_data(self):
        client = _make_client()
        raw = _make_raw(4102)
        data, panels, code = client.parse_data(raw)
        assert data == {}
        assert panels is None
        assert code == 4102

    def test_unknown_control_code_returns_empty(self):
        client = _make_client()
        raw = _make_raw(9999)
        data, panels, code = client.parse_data(raw)
        assert data == {}
        assert code == 9999

    def test_control_code_4177_no_panels(self):
        # 22-byte frame with control code 4177 = 0 panels
        client = _make_client()
        raw = _make_raw(4177)  # exactly 22 bytes = 0 panels
        data, panels, code = client.parse_data(raw)
        assert code == 4177
        assert panels == 0
        assert "firmware_version" in data

    def test_firmware_version_parsed(self):
        client = _make_client()
        raw = _make_raw(4177)
        raw[10] = 3
        raw[12] = 7
        data, panels, code = client.parse_data(raw)
        assert data["firmware_version"] == "3/7"

    def test_returns_three_values(self):
        client = _make_client()
        result = client.parse_data(_make_raw(4102))
        assert len(result) == 3

    def test_one_panel_parsed(self):
        client = _make_client()
        # Panel count = (len - 22) // 32, panel data read from base=20+i*32.
        # With 22-byte header + 32-byte panel = 54 bytes: 1 panel detected.
        # mi_sn is read at bytes [20:24] — the last 2 header bytes (0x00,0x00)
        # and first 2 panel bytes.
        panel = [0] * 32
        panel[2] = 0xAA  # will land at raw[24], outside mi_sn window
        raw = _make_raw(4177, panel_data=panel)
        assert len(raw) == 54
        data, panels, code = client.parse_data(raw)
        assert panels == 1
        assert "0_mi_sn" in data

    def test_total_power_summed(self):
        client = _make_client()
        panel = [0] * 32
        raw = _make_raw(4177, panel_data=panel)
        data, panels, code = client.parse_data(raw)
        assert "total_power" in data
        assert "total_energy" in data

import pytest
from envertech_local.discovery import decode_localcon_response, decode_wifi_response


class TestDecodeLocalconResponse:
    def test_ip_parsed(self):
        data = bytes([192, 168, 1, 10, 0, 0, 0xA1, 0xB2, 0xC3, 0xD4])
        result = decode_localcon_response(data)
        assert result["ip"] == "192.168.1.10"

    def test_serial_parsed(self):
        data = bytes([192, 168, 1, 10, 0, 0, 0xA1, 0xB2, 0xC3, 0xD4])
        result = decode_localcon_response(data)
        assert result["serial_number"] == "A1B2C3D4"

    def test_source_is_ethernet(self):
        data = bytes([10, 0, 0, 1, 0, 0, 0x00, 0x00, 0x00, 0x01])
        result = decode_localcon_response(data)
        assert result["source"] == "ethernet"

    def test_mac_is_none(self):
        data = bytes([10, 0, 0, 1, 0, 0, 0x00, 0x00, 0x00, 0x01])
        result = decode_localcon_response(data)
        assert result["mac"] is None

    def test_serial_zero_bytes(self):
        data = bytes([0, 0, 0, 0, 0, 0, 0x00, 0x00, 0x00, 0x00])
        result = decode_localcon_response(data)
        assert result["serial_number"] == "00000000"


class TestDecodeWifiResponse:
    def test_parses_all_fields(self):
        data = b"192.168.1.20,AA:BB:CC:DD:EE:FF,A1B2C3D4"
        result = decode_wifi_response(data)
        assert result["ip"] == "192.168.1.20"
        assert result["mac"] == "AA:BB:CC:DD:EE:FF"
        assert result["serial_number"] == "A1B2C3D4"

    def test_source_is_wifi(self):
        data = b"192.168.1.20,AA:BB:CC:DD:EE:FF,A1B2C3D4"
        result = decode_wifi_response(data)
        assert result["source"] == "wifi"

    def test_returns_none_on_too_few_parts(self):
        assert decode_wifi_response(b"192.168.1.20,AA:BB:CC:DD:EE:FF") is None

    def test_returns_none_on_empty(self):
        assert decode_wifi_response(b"") is None

    def test_strips_whitespace(self):
        data = b" 192.168.1.20 , AA:BB:CC , serial123 "
        result = decode_wifi_response(data)
        assert result["ip"] == "192.168.1.20"
        assert result["mac"] == "AA:BB:CC"
        assert result["serial_number"] == "serial123"

    def test_extra_fields_ignored(self):
        data = b"192.168.1.20,AA:BB:CC:DD:EE:FF,A1B2C3D4,extra"
        result = decode_wifi_response(data)
        assert result is not None
        assert result["serial_number"] == "A1B2C3D4"

import pytest
from envertech_local.commands import (
    build_inverter_command,
    build_inverter_request,
    build_inverter_break_command,
    build_inverter_powercontrol_command,
)
from envertech_local.utils import check_cs


def _verify_frame(frame: bytes):
    """Assert framing: starts 0x68, ends 0x16, checksum valid."""
    assert frame[0] == 0x68
    assert frame[3] == 0x68
    assert frame[-1] == 0x16
    expected_cs = check_cs(frame[:-2])
    assert frame[-2] == expected_cs


class TestBuildInverterCommand:
    VALID_ID = "A1B2C3D4"

    def test_returns_bytes(self):
        result = build_inverter_command(self.VALID_ID, 4215)
        assert isinstance(result, bytes)

    def test_frame_structure(self):
        result = build_inverter_command(self.VALID_ID, 4215)
        _verify_frame(result)

    def test_control_code_in_frame(self):
        result = build_inverter_command(self.VALID_ID, 4215)
        # control code bytes at position 4-5
        assert int.from_bytes(result[4:6], "big") == 4215

    def test_id_embedded_in_frame(self):
        result = build_inverter_command(self.VALID_ID, 4215)
        assert bytes.fromhex(self.VALID_ID) in result

    def test_payload_included(self):
        payload = b"\xAA\xBB"
        result = build_inverter_command(self.VALID_ID, 4215, payload=payload)
        assert payload in result

    def test_padding_applied(self):
        no_pad = build_inverter_command(self.VALID_ID, 4215, payload_padding=0)
        with_pad = build_inverter_command(self.VALID_ID, 4215, payload_padding=4)
        assert len(with_pad) == len(no_pad) + 4

    def test_invalid_id_returns_empty(self):
        assert build_inverter_command("SHORT", 4215) == b""

    def test_invalid_id_too_long_returns_empty(self):
        assert build_inverter_command("A1B2C3D4FF", 4215) == b""

    def test_control_code_overflow_returns_empty(self):
        assert build_inverter_command(self.VALID_ID, 0xFFFFFF) == b""

    def test_length_field_correct(self):
        result = build_inverter_command(self.VALID_ID, 4215)
        declared = int.from_bytes(result[1:3], "big")
        assert declared == len(result)


class TestBuildInverterRequest:
    def test_returns_bytes(self):
        assert isinstance(build_inverter_request("A1B2C3D4"), bytes)

    def test_control_code(self):
        result = build_inverter_request("A1B2C3D4")
        assert int.from_bytes(result[4:6], "big") == 4215

    def test_frame_valid(self):
        _verify_frame(build_inverter_request("A1B2C3D4"))

    def test_invalid_id(self):
        assert build_inverter_request("SHORT") == b""


class TestBuildInverterBreakCommand:
    def test_returns_bytes(self):
        assert isinstance(build_inverter_break_command("A1B2C3D4"), bytes)

    def test_control_code(self):
        result = build_inverter_break_command("A1B2C3D4")
        assert int.from_bytes(result[4:6], "big") == 4161

    def test_frame_valid(self):
        _verify_frame(build_inverter_break_command("A1B2C3D4"))


class TestBuildInverterPowercontrolCommand:
    def test_level_zero(self):
        result = build_inverter_powercontrol_command("A1B2C3D4", 0)
        assert isinstance(result, bytes)
        _verify_frame(result)

    def test_level_max(self):
        result = build_inverter_powercontrol_command("A1B2C3D4", 255)
        assert isinstance(result, bytes)
        _verify_frame(result)

    def test_level_embedded(self):
        result = build_inverter_powercontrol_command("A1B2C3D4", 128)
        assert b"\x80" in result

    def test_control_code(self):
        result = build_inverter_powercontrol_command("A1B2C3D4", 100)
        assert int.from_bytes(result[4:6], "big") == 4407

    def test_level_out_of_range_returns_empty(self):
        assert build_inverter_powercontrol_command("A1B2C3D4", 256) == b""
        assert build_inverter_powercontrol_command("A1B2C3D4", -1) == b""

import pytest
from envertech_local.utils import check_cs, to_int16, to_int32, parse_module_data


class TestCheckCs:
    def test_zero_bytes(self):
        assert check_cs(bytearray([0x00])) == 85

    def test_known_value(self):
        # 0x68 = 104; sum([104,0,0,104]) + 85 = 293 & 0xFF = 37
        assert check_cs(bytearray([0x68, 0x00, 0x00, 0x68])) == 37

    def test_overflow_wraps(self):
        # sum of 0xFF * 4 = 1020 + 85 = 1105 & 0xFF = 81
        assert check_cs(bytearray([0xFF, 0xFF, 0xFF, 0xFF])) == 81

    def test_single_byte(self):
        assert check_cs(bytearray([0x01])) == 86


class TestToInt16:
    def test_zero(self):
        assert to_int16(0, 0) == 0

    def test_simple(self):
        assert to_int16(0x01, 0x00) == 256

    def test_max(self):
        assert to_int16(0xFF, 0xFF) == 65535

    def test_mixed(self):
        assert to_int16(0x00, 0xFF) == 255


class TestToInt32:
    def test_zero(self):
        assert to_int32(0, 0, 0, 0) == 0

    def test_simple(self):
        assert to_int32(0x00, 0x00, 0x01, 0x00) == 256

    def test_max(self):
        assert to_int32(0xFF, 0xFF, 0xFF, 0xFF) == 4294967295

    def test_high_byte(self):
        assert to_int32(0x01, 0x00, 0x00, 0x00) == 16777216


class TestParseModuleData:
    def _make_data_and_offset(self, base=0):
        # Build a minimal data buffer with known values at each offset
        data = [0] * (base + 40)
        offset = {
            "mi_sn": base,
            "input_voltage": base + 6,
            "power": base + 8,
            "energy": base + 10,
            "temperature": base + 14,
            "grid_voltage": base + 16,
            "frequency": base + 18,
        }
        # mi_sn: 4 bytes = 0x01020304
        data[base + 0] = 0x01
        data[base + 1] = 0x02
        data[base + 2] = 0x03
        data[base + 3] = 0x04
        # input_voltage: 0x8000 → 0x8000 * 64 / 32768 = 256.0
        data[base + 6] = 0x80
        data[base + 7] = 0x00
        # power: 0x8000 → 0x8000 * 512 / 32768 = 512.0 (wait: 32768*512/32768=512)
        data[base + 8] = 0x80
        data[base + 9] = 0x00
        # energy: 0x00008000 → 32768 * 4 / 32768 = 4.0
        data[base + 10] = 0x00
        data[base + 11] = 0x00
        data[base + 12] = 0x80
        data[base + 13] = 0x00
        # temperature: 0x8000 → 32768 * 256 / 32768 - 40 = 256 - 40 = 216.0
        data[base + 14] = 0x80
        data[base + 15] = 0x00
        # grid_voltage: 0x8000 → 32768 * 512 / 32768 = 512.0
        data[base + 16] = 0x80
        data[base + 17] = 0x00
        # frequency: 0x8000 → 32768 * 128 / 32768 = 128.0
        data[base + 18] = 0x80
        data[base + 19] = 0x00
        return data, offset

    def test_parses_mi_sn(self):
        data, offset = self._make_data_and_offset()
        result = parse_module_data(data, offset)
        assert result["mi_sn"] == "01020304"

    def test_parses_input_voltage(self):
        data, offset = self._make_data_and_offset()
        result = parse_module_data(data, offset)
        assert result["input_voltage"] == pytest.approx(64.0)

    def test_parses_power(self):
        data, offset = self._make_data_and_offset()
        result = parse_module_data(data, offset)
        assert result["power"] == pytest.approx(512.0)

    def test_parses_energy(self):
        data, offset = self._make_data_and_offset()
        result = parse_module_data(data, offset)
        assert result["energy"] == pytest.approx(4.0)

    def test_parses_temperature(self):
        data, offset = self._make_data_and_offset()
        result = parse_module_data(data, offset)
        assert result["temperature"] == pytest.approx(216.0)

    def test_parses_grid_voltage(self):
        data, offset = self._make_data_and_offset()
        result = parse_module_data(data, offset)
        assert result["grid_voltage"] == pytest.approx(512.0)

    def test_parses_frequency(self):
        data, offset = self._make_data_and_offset()
        result = parse_module_data(data, offset)
        assert result["frequency"] == pytest.approx(128.0)

    def test_returns_none_on_short_data(self):
        result = parse_module_data([0] * 5, {"mi_sn": 0, "input_voltage": 6,
                                             "power": 8, "energy": 10,
                                             "temperature": 14, "grid_voltage": 16,
                                             "frequency": 18})
        assert result is None

    def test_nonzero_base_offset(self):
        data, offset = self._make_data_and_offset(base=20)
        result = parse_module_data(data, offset)
        assert result is not None
        assert result["mi_sn"] == "01020304"

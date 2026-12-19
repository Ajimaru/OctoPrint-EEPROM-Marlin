"""
Tests for the data processing and storage part of the plugin
"""

import unittest
from unittest import mock

from octoprint_eeprom_marlin import data, parser, util


class DataTestCase(unittest.TestCase):
    def test_individual_data_from_to_dict(self):
        logger = mock.Mock()
        eeprom_parser = parser.Parser(logger)

        # Setup an example steps data class
        data_class = data.IndividualData(
            "steps", "M92", data.ALL_DATA_STRUCTURE["steps"]["params"]
        )

        line = "echo: M92 X80.0 Y80.0 Z800.0 E90.0"
        parsed_data = eeprom_parser.parse_eeprom_data(line)

        data_class.params_from_dict(parsed_data["params"])

        self.assertEqual(
            data_class.params_to_dict(), {"X": 80.0, "Y": 80.0, "Z": 800.0, "E": 90.0}
        )

    def test_input_shaping_structure(self):
        plugin = mock.Mock()  # mock logger
        eeprom_parser = parser.Parser(plugin)
        eeprom_data = data.EEPROMData(plugin)

        # Simulate printer response for input shaping
        lines = [
            "echo:  M593 X F57.00 D0.25",
            "echo:  M593 Y F38.50 D0.15",
        ]

        # Parse each line and feed into the data class
        for line in lines:
            parsed_data = eeprom_parser.parse_eeprom_data(line)
            eeprom_data.from_parser(parsed_data)

        result = eeprom_data.to_dict()["input_shaping"]

        expected = {
            "command": "M593",
            "params": {
                # Unswitched params stay present as None, the UI hides them by value
                "F": None,
                "D": None,
                # Each switch (X and Y) gets its own parameter dict
                "X": {"F": 57.0, "D": 0.25},
                "Y": {"F": 38.5, "D": 0.15},
            },
        }

        self.assertEqual(result, expected)

    def test_data_class(self):
        plugin = mock.Mock()  # mocks the logger that's used in data
        eeprom_parser = parser.Parser(plugin)

        data_class = data.EEPROMData(plugin)

        # Simple one first
        line = "echo: M92 X80.0 Y80.0 Z800.0 E90.0"
        parsed_data = eeprom_parser.parse_eeprom_data(line)
        data_class.from_parser(parsed_data)

        self.assertEqual(
            data_class.to_dict()["steps"],
            {"command": "M92", "params": {"X": 80.0, "Y": 80.0, "Z": 800.0, "E": 90.0}},
        )

        # Now a switched one
        line = "echo: M913 I1 Z164"
        parsed_data = eeprom_parser.parse_eeprom_data(line)
        data_class.from_parser(parsed_data)

        # print(data_class.to_dict()["tmc_hybrid"])

        self.assertEqual(
            data_class.to_dict()["tmc_hybrid"],
            {
                "command": "M913",
                "params": {
                    "I1": {"E": None, "X": None, "Y": None, "Z": 164.0},
                    "X": None,
                    "Y": None,
                    "Z": None,
                    "E": None,
                },
            },
        )

        line = "echo:  M913 T0 E19"
        parsed_data = eeprom_parser.parse_eeprom_data(line)
        data_class.from_parser(parsed_data)

        self.assertEqual(
            data_class.to_dict()["tmc_hybrid"],
            {
                "command": "M913",
                "params": {
                    "I1": {"X": None, "Y": None, "Z": 164.0, "E": None},
                    "T0": {"X": None, "Y": None, "Z": None, "E": 19.0},
                    "X": None,
                    "Y": None,
                    "Z": None,
                    "E": None,
                },
            },
        )

        line = "echo:  M913 X229 Y229 Z164"
        parsed_data = eeprom_parser.parse_eeprom_data(line)
        data_class.from_parser(parsed_data)

        self.assertEqual(
            data_class.to_dict()["tmc_hybrid"],
            {
                "command": "M913",
                "params": {
                    "I1": {"X": None, "Y": None, "Z": 164.0, "E": None},
                    "T0": {"X": None, "Y": None, "Z": None, "E": 19.0},
                    "X": 229.0,
                    "Y": 229.0,
                    "Z": 164.0,
                    "E": None,
                },
            },
        )

    def test_kitchen_sink(self):
        sink = """
            ; @MMcLure
            echo:  G21    ; Units in mm (mm)
            echo:  M149 C ; Units in Celsius
            echo:; Filament settings: Disabled
            echo:  M200 S0 D1.7500
            echo:; Steps per unit:
            echo: M92 X200.0000 Y200.0000 Z400.0000 E415.0000
            echo:; Maximum feedrates (units/s):
            echo:  M203 X400.0000 Y400.0000 Z8.0000 E50.0000
            echo:; Maximum Acceleration (units/s2):
            echo:  M201 X2000.0000 Y2000.0000 Z100.0000 E10000.0000
            echo:; Acceleration (units/s2): P<print_accel> R<retract_accel> T<travel_accel>
            echo:  M204 P800.0000 R10000.0000 T2000.0000
            echo:; Advanced: B<min_segment_time_us> S<min_feedrate> T<min_travel_feedrate> X<max_x_jerk> Y<max_y_jerk> Z<max_z_jerk> E<max_e_jerk>
            echo:  M205 B20000.0000 S0.0000 T0.0000 X8.0000 Y8.0000 Z0.3000 E5.0000
            echo:; Home offset:
            echo:  M206 X0.0000 Y0.0000 Z0.0000
            echo:; Unified Bed Leveling:
            echo:  M420 S1 Z10.0000
            Unified Bed Leveling System v1.01 active
            echo:; Active Mesh Slot: 0
            echo:; EEPROM can hold 3 meshes.
            echo:; Material heatup parameters:
            echo:  M145 S0 H190.0000 B60.0000 F0
            echo:  M145 S1 H210.0000 B70.0000 F0
            echo:; PID settings:
            echo:  M301 P19.0986 I1.3998 D65.1453
            echo:  M304 P46.3000 I9.0700 D157.5700
            echo:; Z-Probe Offset (mm):
            echo:  M851 X-29.0000 Y1.0000 Z-1.9250
            echo:; Stepper driver current:
            echo:  M906 X1200 Y1200 Z400
            echo:  M906 I1 Z400
            echo:  M906 T0 E900
            echo:; Driver stepping mode:
            echo:  M569 S1 X Y Z
            echo:  M569 S1 I1 Z
            echo:; Linear Advance:
            echo:  M900 K0.0400
            echo:; Filament load/unload lengths:
            echo:  M603 L25.0000 U75.0000
            echo:; Filament runout sensor:
            echo:  M412 S0
            ok P63 B31
            """  # noqa: E501 - verbatim Marlin output

        plugin = mock.Mock()  # mocks the logger that's used in data
        eeprom_parser = parser.Parser(plugin)
        eeprom_data = data.EEPROMData(plugin)

        for line in sink.splitlines():
            parsed_data = eeprom_parser.parse_eeprom_data(line.strip())
            if parsed_data:
                eeprom_data.from_parser(parsed_data)

        result = eeprom_data.to_dict()

        # Some randomly sampled expected results
        expected = {
            "steps": {
                "command": "M92",
                "params": {
                    "X": 200.0,
                    "Y": 200.0,
                    "Z": 400.0,
                    "E": 415.0,
                },
            },
            "tmc_current": {
                "command": "M906",
                "params": {
                    "X": 1200.0,
                    "Y": 1200.0,
                    "Z": 400.0,
                    "E": None,
                    "I1": {"E": None, "X": None, "Y": None, "Z": 400.0},
                    "T0": {"E": 900.0, "X": None, "Y": None, "Z": None},
                },
            },
        }

        self.assertEqual(result["steps"], expected["steps"])
        self.assertEqual(result["tmc_current"], expected["tmc_current"])

    def test_unswitched_and_switched_lines_kept_together(self):
        # Axis values come on one line, per-extruder values on indexed lines
        plugin = mock.Mock()
        eeprom_parser = parser.Parser(plugin)
        eeprom_data = data.EEPROMData(plugin)

        for line in [
            "echo:  M92 X80.00 Y80.00 Z400.00",
            "echo:  M92 T0 E93.00",
            "echo:  M92 T1 E95.00",
        ]:
            eeprom_data.from_parser(eeprom_parser.parse_eeprom_data(line))

        self.assertEqual(
            eeprom_data.to_dict()["steps"]["params"],
            {
                "X": 80.0,
                "Y": 80.0,
                "Z": 400.0,
                "E": None,
                "T0": {"X": None, "Y": None, "Z": None, "E": 93.0},
                "T1": {"X": None, "Y": None, "Z": None, "E": 95.0},
            },
        )

    def test_unindexed_switch_key_normalised(self):
        # Unindexed switches are keyed by letter even when the input carries an index
        plugin = mock.Mock()
        eeprom_data = data.EEPROMData(plugin)

        eeprom_data.from_dict(
            {"name": "input_shaping", "params": {"X1": {"F": 40.0, "D": 0.1}}}
        )

        self.assertEqual(
            eeprom_data.to_dict()["input_shaping"]["params"],
            {"F": None, "D": None, "X": {"F": 40.0, "D": 0.1}},
        )

    def test_input_shaping_commands(self):
        plugin = mock.Mock()
        eeprom_parser = parser.Parser(plugin)
        eeprom_data = data.EEPROMData(plugin)

        for line in ["echo:  M593 X F57.00 D0.25", "echo:  M593 Y F38.50 D0.15"]:
            eeprom_data.from_parser(eeprom_parser.parse_eeprom_data(line))

        self.assertEqual(
            util.construct_command(
                eeprom_data.to_dict()["input_shaping"], "input_shaping"
            ),
            ["M593 X F57.0 D0.25", "M593 Y F38.5 D0.15"],
        )

    def test_temperature_units_flags(self):
        """M149 reports the unit as a bare letter and is sent back the same way."""
        plugin = mock.Mock()
        eeprom_parser = parser.Parser(plugin)

        parsed = eeprom_parser.parse_eeprom_data("echo:  M149 C ; Units in Celsius")
        self.assertEqual(parsed["params"], {"C": True, "F": False, "K": False})

        parsed = eeprom_parser.parse_eeprom_data("echo:  M149 K")
        self.assertEqual(parsed["params"], {"C": False, "F": False, "K": True})

        eeprom_data = data.EEPROMData(plugin)
        eeprom_data.from_parser(
            eeprom_parser.parse_eeprom_data("echo:  M149 F ; Units in Fahrenheit")
        )
        self.assertEqual(
            util.construct_command(
                eeprom_data.to_dict()["temperature_units"], "temperature_units"
            ),
            ["M149 F"],
        )

    def test_backlash_and_motor_current(self):
        """M425 and M907 round-trip through parser, data and command building."""
        plugin = mock.Mock()
        eeprom_parser = parser.Parser(plugin)
        eeprom_data = data.EEPROMData(plugin)

        for line in [
            "echo:  M425 F1.00 S0.00 X0.10 Y0.10 Z0.05",
            "echo:  M907 X800 Y800 Z1000 E900 B700",
        ]:
            eeprom_data.from_parser(eeprom_parser.parse_eeprom_data(line))

        result = eeprom_data.to_dict()
        self.assertEqual(
            util.construct_command(result["backlash"], "backlash"),
            ["M425 F1.0 S0.0 X0.1 Y0.1 Z0.05"],
        )
        self.assertEqual(
            util.construct_command(result["motor_current"], "motor_current"),
            ["M907 X800.0 Y800.0 Z1000.0 E900.0 B700.0"],
        )

    def test_bool_params_without_flag_keep_values(self):
        """Ordinary bool params still go out as 0/1, flags only touch M149."""
        plugin = mock.Mock()
        eeprom_parser = parser.Parser(plugin)
        eeprom_data = data.EEPROMData(plugin)
        eeprom_data.from_parser(eeprom_parser.parse_eeprom_data("echo:  M412 S1 H0"))

        self.assertEqual(
            util.construct_command(
                eeprom_data.to_dict()["filament_runout"], "filament_runout"
            ),
            ["M412 H0 S1"],
        )

    def test_temperature_units_saved_from_ui(self):
        """A unit ticked in the UI goes out as its bare letter."""
        eeprom_data = data.EEPROMData(mock.Mock())
        eeprom_data.from_list(
            [
                {
                    "name": "temperature_units",
                    "command": "M149",
                    "params": {"C": False, "F": False, "K": True},
                }
            ]
        )
        self.assertEqual(
            util.construct_command(
                eeprom_data.to_dict()["temperature_units"], "temperature_units"
            ),
            ["M149 K"],
        )

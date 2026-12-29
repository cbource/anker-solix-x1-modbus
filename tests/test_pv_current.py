"""Tests for PV string current decoding (no Home Assistant needed).

Run: python -m unittest discover -s tests
"""

import ast
import pathlib
import struct
import unittest

_PATH = (
    pathlib.Path(__file__).parent.parent
    / "custom_components"
    / "anker_solix_x1"
    / "sensor.py"
)
_TREE = ast.parse(_PATH.read_text(encoding="utf-8"))

SENSOR_TYPES = next(
    ast.literal_eval(node.value)
    for node in _TREE.body
    if isinstance(node, ast.Assign) and node.targets[0].id == "SENSOR_TYPES"
)
_namespace = {"struct": struct}
exec(
    compile(
        ast.Module(
            body=[
                node
                for node in _TREE.body
                if isinstance(node, ast.FunctionDef)
                and node.name == "_decode_register_value"
            ],
            type_ignores=[],
        ),
        str(_PATH),
        "exec",
    ),
    _namespace,
)
decode = _namespace["_decode_register_value"]

PV_CURRENTS = {
    f"solix_x1_pv{n}_current": address
    for n, address in zip(range(1, 5), (10168, 10170, 10172, 10174))
}


def _sensor(unique_id: str) -> dict:
    return next(s for s in SENSOR_TYPES if s["unique_id"] == unique_id)


class PvCurrentTests(unittest.TestCase):
    def test_small_negative_reading_stays_small(self):
        # Raw 65530 is -6 as int16; at night it showed as 655.30 A.
        for unique_id, address in PV_CURRENTS.items():
            with self.subTest(unique_id):
                config = _sensor(unique_id)
                self.assertEqual(config["address"], address)
                self.assertEqual(decode([65530], config), -0.06)

    def test_positive_reading_unchanged(self):
        for unique_id in PV_CURRENTS:
            with self.subTest(unique_id):
                self.assertEqual(decode([1234], _sensor(unique_id)), 12.34)


if __name__ == "__main__":
    unittest.main()

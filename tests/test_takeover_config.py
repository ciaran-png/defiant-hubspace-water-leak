"""The logic of the ESPHome config, checked without ESPHome and without hardware."""

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "esphome" / "swlz20bwb-takeover.yaml"


def config_text() -> str:
    """Return the config with its substitutions filled in."""
    text = CONFIG_PATH.read_text(encoding="utf-8")
    block = text[text.index("\nsubstitutions:\n") : text.index("\nesphome:\n")]
    values = dict(re.findall(r'(?m)^  (\w+): "?([^"\s#]+)', block))
    return re.sub(r"\$\{(\w+)\}", lambda match: values[match.group(1)], text)


class WaterFilterTest(unittest.TestCase):
    """The order of the two delays on "Water"."""

    def test_dry_gap_is_bridged_before_the_on_delay(self) -> None:
        """delayed_off comes first.

        The other way round, delayed_on passes a dip on as "dry" at once and
        holds back the "wet" that would cancel it, so a leak whose reading dips
        for under a second turns "Water" off, and repeated dips keep it off.
        """
        water = config_text().split("    id: water\n")[1].split("\n  - platform:")[0]
        filters = re.findall(r"(?m)^      - (\w+): (\w+)$", water)
        assert filters == [("delayed_off", "2s"), ("delayed_on", "5s")], filters


if __name__ == "__main__":
    unittest.main()

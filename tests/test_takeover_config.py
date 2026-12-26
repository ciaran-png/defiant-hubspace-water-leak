"""The logic of the ESPHome config, checked without ESPHome and without hardware.

The once-a-second lambda is taken out of the config as it is, compiled with the
system's C++ compiler and run against a simulated bus (takeover_bus.cpp). This
shows what the logic does, not how the real chips answer.
"""

import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "esphome" / "swlz20bwb-takeover.yaml"
HARNESS_PATH = ROOT / "tests" / "takeover_bus.cpp"
LAMBDA_KEY = "      - lambda: |-\n"


def config_text() -> str:
    """Return the config with its substitutions filled in."""
    text = CONFIG_PATH.read_text(encoding="utf-8")
    block = text[text.index("\nsubstitutions:\n") : text.index("\nesphome:\n")]
    values = dict(re.findall(r'(?m)^  (\w+): "?([^"\s#]+)', block))
    return re.sub(r"\$\{(\w+)\}", lambda match: values[match.group(1)], text)


def poll_lambda() -> str:
    """Return the C++ of the interval that polls the two chips."""
    interval = config_text().split("\ninterval:\n")[1]
    assert interval.count(LAMBDA_KEY) == 1
    return interval.split(LAMBDA_KEY)[1]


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


class PollLambdaTest(unittest.TestCase):
    """The poll of both chips, run for 60 simulated seconds per scenario."""

    folder: tempfile.TemporaryDirectory[str]
    program: pathlib.Path

    @classmethod
    def setUpClass(cls) -> None:
        """Compile the lambda into the simulated bus once."""
        compiler = shutil.which("c++") or shutil.which("g++")
        assert compiler, "these tests need a C++ compiler (c++ or g++)"
        cls.folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        folder = pathlib.Path(cls.folder.name)
        (folder / "lambda.inc").write_text(poll_lambda(), encoding="utf-8")
        cls.program = folder / "takeover_bus"
        command = [compiler, "-std=gnu++20", "-Wall", "-I", str(folder)]
        command += ['-DLAMBDA_FILE="lambda.inc"', str(HARNESS_PATH)]
        command += ["-o", str(cls.program)]
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        assert result.returncode == 0, result.stderr

    def changes(self, scenario: str, entity: str) -> list[tuple[int, str]]:
        """Run a scenario and return the changes of one entity: (second, value)."""
        command = [str(self.program), scenario]
        output = subprocess.run(command, capture_output=True, text=True, check=True)
        rows = [line.split(" ", 2) for line in output.stdout.splitlines()]
        return [(int(when), value) for when, name, value in rows if name == entity]

    def test_undisturbed_chips(self) -> None:
        """Both chips come up on the first poll and one motion is reported once."""
        online = "STK(0x0F)=ONLINE | CHT(0x40)=ONLINE"
        assert self.changes("motion", "bus") == [(1, online)]
        assert self.changes("motion", "fault") == [(1, "off")]
        assert self.changes("motion", "temperature") == [(1, "23.625")]
        assert self.changes("motion", "humidity") == [(1, "59.305")]
        assert self.changes("motion", "tamper") == [(2, "off"), (20, "on"), (21, "off")]

    def test_cell_out_and_back(self) -> None:
        """The fault turns on at the fifth missed poll, and clears with the chips."""
        assert self.changes("cell_out", "fault") == [(1, "off"), (14, "on"), (31, "off")]
        temperature = [(1, "23.625"), (14, "unknown"), (30, "23.625")]
        assert self.changes("cell_out", "temperature") == temperature

    def test_short_power_loss_runs_the_set_up_again(self) -> None:
        """Power lost and back between two polls: motion still works afterwards."""
        tamper = self.changes("short_power_loss", "tamper")
        assert [when for when, value in tamper if value == "on"] == [20, 40], tamper
        assert self.changes("short_power_loss", "fault") == [(1, "off")]

    def test_fault_when_the_status_never_reads(self) -> None:
        """A set-up that works does not count as an answer of its own."""
        assert self.changes("status_unreadable", "fault") == [(1, "off"), (5, "on")]

    def test_fault_when_the_power_mode_does_not_stick(self) -> None:
        """A chip that is set up again every other second is a fault as well."""
        assert self.changes("mode_stuck", "fault") == [(1, "off"), (5, "on")]

    def test_one_missed_poll_is_neither_a_fault_nor_a_motion(self) -> None:
        """A chip that misses one poll comes straight back."""
        assert self.changes("missed_poll", "fault") == [(1, "off")]
        assert self.changes("missed_poll", "tamper") == [(2, "off")]

    def test_motion_before_a_missed_poll_is_reported(self) -> None:
        """The new set-up reads the latched motion before it clears it."""
        tamper = [(2, "off"), (21, "on"), (22, "off")]
        assert self.changes("motion_then_missed_poll", "tamper") == tamper

    def test_motion_found_during_a_fault_does_not_stay_on(self) -> None:
        """With no good read after the set-up, "Tamper" still goes off again."""
        assert self.changes("motion_during_fault", "fault") == [(1, "off"), (14, "on")]
        tamper = [(2, "off"), (21, "on"), (21, "off")]
        assert self.changes("motion_during_fault", "tamper") == tamper

    def test_motion_while_the_power_mode_does_not_stick(self) -> None:
        """A chip that is set up over and over does not leave "Tamper" on."""
        assert self.changes("mode_stuck_later", "fault") == [(1, "off"), (14, "on")]
        tamper = [(2, "off"), (25, "on"), (25, "off")]
        assert self.changes("mode_stuck_later", "tamper") == tamper

    def test_tamper_goes_off_when_the_fault_starts(self) -> None:
        """Motion in the last good read does not stay on without the chip."""
        assert self.changes("motion_then_cell_out", "fault") == [(1, "off"), (14, "on")]
        tamper = [(2, "off"), (9, "on"), (14, "off")]
        assert self.changes("motion_then_cell_out", "tamper") == tamper

    def test_humidity_at_full_scale(self) -> None:
        """The top bit of the humidity register reads as 100 %, not as 0 %."""
        assert self.changes("humidity_full_scale", "humidity") == [(1, "100.000")]
        assert self.changes("humidity_just_below", "humidity") == [(1, "99.997")]


if __name__ == "__main__":
    unittest.main()

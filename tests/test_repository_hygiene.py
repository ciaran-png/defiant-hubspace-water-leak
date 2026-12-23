"""The audit settings of this repository catch what identifies a Hubspace device.

test_privacy_audit.py tests the shared checks with neutral settings. The tests
here run the audit with the config block of scripts/audit_no_secrets.py as it
is, on temporary trees. Text that the audit rejects (addresses, ids, codes,
paths) is put together at run time, so this file stays clean.
"""

import base64
import contextlib
import importlib.util
import io
import pathlib
import re
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
AUDIT_PATH = ROOT / "scripts" / "audit_no_secrets.py"
CONFIG_PATH = ROOT / "esphome" / "swlz20bwb-takeover.yaml"

SPEC = importlib.util.spec_from_file_location("audit_no_secrets", AUDIT_PATH)
assert SPEC is not None
assert SPEC.loader is not None
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)

EXIT_CLEAN = 0
EXIT_FINDINGS = 1

# Made at run time: six bytes in no placeholder range, a 16-digit id, a
# 24-digit code in groups of four and a random-looking UUID.
ADDRESS_BYTES = [f"{value:02x}" for value in range(0x5A, 0x60)]
ADDRESS = ":".join(ADDRESS_BYTES)
BARE_ADDRESS = "".join(ADDRESS_BYTES)
DEVICE_ID = "0123" + "4567" + "89ab" + "cdef"
CODE_GROUPS = ["1A2B", "3C4D", "5E6F", "7A8B", "9C0D", "1E2F"]
UUID_GROUPS = ["1b2c3d4e", "5f60", "4a7b", "8c9d", BARE_ADDRESS]
OTHER_UUID = "-".join(UUID_GROUPS)
DUMP = "library/water-leak-sensor.patch"


def run_cli(*arguments: str) -> tuple[int, str, str]:
    """Run the audit's command line in this process: (status, output, errors)."""
    output, errors = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
        status = audit.main(list(arguments))
    return status, output.getvalue(), errors.getvalue()


def write_tree(root: pathlib.Path, files: dict[str, str]) -> None:
    """Write small text files, by path from the root."""
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def labels(issues: list[str]) -> str:
    """Return findings as one string, for readable assertion messages."""
    return "\n".join(issues) or "(no findings)"


class HubspaceSettingsTest(unittest.TestCase):
    """The config block of this repository, as committed."""

    def test_identifiers_of_a_hubspace_device_are_reported(self) -> None:
        """Each form an id, an address, a code or a path can take is a finding."""
        cases = [
            ("Hardware address (MAC)", "wifi-mac-address " + ADDRESS.upper()),
            ("Hardware MAC address (12 bare hex)", "ble-mac-address " + BARE_ADDRESS),
            ("Afero device id (16 bare hex)", "deviceId " + DEVICE_ID),
            ("Afero device id (16 bare hex)", "deviceId " + DEVICE_ID.upper()),
            ("setup code (24 hex in groups of 4)", "code " + "-".join(CODE_GROUPS)),
            ("setup code (24 hex in groups of 4)", "code " + " ".join(CODE_GROUPS)),
            ("setup code (24 bare hex)", "code " + "".join(CODE_GROUPS).lower()),
            ("geo-coordinates value", '"geo-coordinates": "12.' + '345"'),
            ("Latitude/longitude pair", "at 40." + "712800, -74." + "006000"),
            ("Tailscale / CGNAT IPv4 address", "node 100." + "1.2.3"),
            ("Private LAN or CGNAT IPv4 address", "host 192." + "168.4.20"),
            ("Local mDNS or Tailscale hostname", "http://homeassistant" + ".local"),
            ("Home-relative path", "notes in ~" + "/bench/leak-sensor"),
            ("Home-relative path", "PATH=x~" + "/bench"),
            ("Local user home path", "open /" + "Users/someone/capture"),
            ("Device identifier (UUID)", "id " + OTHER_UUID),
        ]
        for label, line in cases:
            with self.subTest(label=label, line=line[:12]):
                issues = audit.scan_text("harmless\n" + line + "\n")
                assert any(label in issue for issue in issues), labels(issues)
                assert all(issue.startswith("2: ") for issue in issues), issues

    def test_what_the_documents_say_about_the_hardware_passes(self) -> None:
        """Part numbers, register values, voltages and placeholders are not findings."""
        lines = [
            "SWLZ20BWB, FCC ID: 2AB2Q-LA02301, Home Depot Internet #338277757",
            "ESP32-U4WDH (rev 3), Afero firmware 2.6.1.32, board P-SS-A10-01A-A V2.0",
            "CHT8315 at 0x40: 0xFE = 0x5959, 0xFF = 0x8315; STK8321 at 0x0F: 0x23",
            "bone dry 0.142 to 0.296 V, wet at or above 1.05 V, ceiling 3.155 V",
            "<ms since boot> S 1E+ 00+ S 1F+ 23- P",
            "81.4 x 113.2 x 40.8 mm closed, 93 g, 2 h 9 min, on 12/17/2026",
            "placeholder " + "AA:BB:CC" + ":DD:EE:FF and " + ":".join(["00"] * 6),
            "--port /dev/cu.usbmodemXXXX --baud 115200 --seconds 120",
        ]
        for line in lines:
            with self.subTest(line=line[:24]):
                assert audit.scan_text(line) == [], labels(audit.scan_text(line))

    def test_leak_written_into_a_clean_tree_fails_the_audit(self) -> None:
        """The command line passes a clean tree and fails once an id is added."""
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder).resolve()
            write_tree(root, {"README.md": "fine\n", "docs/notes.md": "fine\n"})
            status, output, errors = run_cli("--root", str(root))
            assert status == EXIT_CLEAN, errors
            assert output.startswith("AUDIT PASSED: 2 files"), output
            leak = "fine\ndevice " + DEVICE_ID + " at " + ADDRESS + "\n"
            write_tree(root, {"docs/notes.md": leak})
            status, output, errors = run_cli("--root", str(root))
        assert status == EXIT_FINDINGS, errors
        assert output == ""
        assert "docs/notes.md:2: Afero device id (16 bare hex)" in errors, errors
        assert "docs/notes.md:2: Hardware address (MAC)" in errors, errors
        assert "README.md" not in errors, errors

    def test_uuids_pass_in_the_anonymised_dump_only(self) -> None:
        """The UUID exemption covers the library patch and nothing else in it."""
        assert {DUMP} == audit.UUID_EXEMPT_FILES
        assert (ROOT / DUMP).is_file()
        line = '"id": "' + OTHER_UUID + '", "mac": "' + ADDRESS + '"\n'
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder).resolve()
            write_tree(root, {DUMP: line, "docs/notes.md": line})
            _, failures = audit.audit_tree(root)
        found = labels(failures)
        assert DUMP + ":1: Device identifier (UUID)" not in found, found
        assert DUMP + ":1: Hardware address (MAC)" in found, found
        assert "docs/notes.md:1: Device identifier (UUID)" in found, found

    def test_private_value_in_the_anonymised_dump_is_found(self) -> None:
        """A real id left in the dump is caught through the private-values file."""
        line = '"id": "' + OTHER_UUID.upper() + '"\n'
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder).resolve()
            write_tree(root, {DUMP: line})
            assert audit.audit_tree(root)[1] == []
            _, failures = audit.audit_tree(root, {OTHER_UUID})
        assert failures == [DUMP + ":1: matched one of your private values"]

    def test_build_output_real_secrets_and_captures_are_refused(self) -> None:
        """Only the example secrets file may be here; .esphome/ may not exist."""
        files = {
            ".esphome/build/defiant-leak-sensor.yaml": "x: 1\n",
            ".esphome/storage/defiant-leak-sensor.json": "{}\n",
            "esphome/secrets.yaml": "wifi_ssid: x\n",
            "esphome/secrets.example.yaml": "wifi_ssid: x\n",
            "captures/boot.log": "x\n",
            "captures/boot.jsonl": "{}\n",
        }
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder).resolve()
            write_tree(root, files)
            checked, failures = audit.audit_tree(root)
        assert checked == len(files) - 2, labels(failures)
        assert sorted(failures) == [
            ".esphome/: forbidden folder (build output)",
            "captures/boot.jsonl: forbidden file extension '.jsonl'",
            "captures/boot.log: forbidden file extension '.log'",
            "esphome/secrets.yaml: forbidden file name containing 'secret'",
        ]


class ExampleSecretsTest(unittest.TestCase):
    """The placeholder secrets that the ESPHome config is validated with."""

    def example(self) -> dict[str, str]:
        """Return the names and values of the example secrets file."""
        path = CONFIG_PATH.with_name(audit.SECRETS_EXAMPLE_NAME)
        text = path.read_text(encoding="utf-8")
        return dict(re.findall(r'(?m)^(\w+): "([^"]*)"$', text))

    def test_example_has_every_secret_of_the_config_and_no_other(self) -> None:
        """Each !secret name in the config has a placeholder in the example."""
        config = CONFIG_PATH.read_text(encoding="utf-8")
        wanted = set(re.findall(r"!secret\s+(\w+)", config))
        assert wanted, "the config reads no secrets"
        assert set(self.example()) == wanted

    def test_example_values_are_placeholders(self) -> None:
        """The example holds the published placeholder values, not credentials."""
        example = self.example()
        key = example.pop("api_encryption_key")
        assert base64.b64decode(key) == bytes(range(32))
        assert example == {
            "wifi_ssid": "YourWiFiName",
            "wifi_password": "your-wifi-password",
            "ota_password": "change-me-ota-password",
        }


if __name__ == "__main__":
    unittest.main()

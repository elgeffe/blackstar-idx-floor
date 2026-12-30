"""Checks that need the real operating system but no unit."""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = pathlib.Path(__file__).parents[1] / "skills/blackstar-idx-floor-setup/scripts"
sys.path.insert(0, str(SCRIPTS))
import usb_hid


class PlatformTest(unittest.TestCase):
    def test_transport_loads_and_searches(self):
        try:
            usb_hid.open_device().close()
        except RuntimeError as e:
            self.assertEqual(str(e), usb_hid.NOT_FOUND)

    @unittest.skipUnless(sys.platform == "darwin", "macOS only")
    def test_macos_lists_devices(self):
        import hid_macos
        manager = hid_macos._mgr_create(None, 0)
        found, rows = hid_macos.devices(manager)
        print(f"macOS HID devices seen: {len(rows)}")
        for dev, vid, pid in rows:
            self.assertTrue(dev)
        if found:
            hid_macos._release(found)
        hid_macos._release(manager)

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux only")
    def test_linux_finds_unit_by_id(self):
        import hid_linux
        with tempfile.TemporaryDirectory() as tmp:
            for name, hid_id in (("hidraw0", "0003:0000046D:0000C52B"), ("hidraw3", "0003:000027D4:000000E2")):
                d = pathlib.Path(tmp, name, "device")
                d.mkdir(parents=True)
                (d / "uevent").write_text(f"DRIVER=hid-generic\nHID_ID={hid_id}\n")
            self.assertEqual(hid_linux.find_paths(sysfs=tmp), ["/dev/hidraw3"])

    def test_mcp_server(self):
        msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "list_options", "arguments": {}}}]
        p = subprocess.run([sys.executable, str(SCRIPTS / "mcp_server.py")], capture_output=True, text=True, timeout=30,
                           input="".join(json.dumps(m) + "\n" for m in msgs))
        out = [json.loads(x) for x in p.stdout.splitlines()]
        self.assertEqual([m["id"] for m in out], [1, 2, 3])
        self.assertIn("save_patch", [t["name"] for t in out[1]["result"]["tools"]])
        self.assertNotIn("isError", out[2]["result"])

        def check(schema, where):  # strict clients need every object's properties listed
            if schema["type"] == "object":
                self.assertIn("properties", schema, where)
                for name, child in schema["properties"].items():
                    self.assertTrue(child.get("properties", True), f"{where}.{name}")
                    check(child, f"{where}.{name}")

        for tool in out[1]["result"]["tools"]:
            check(tool["inputSchema"], tool["name"])


if __name__ == "__main__":
    unittest.main()

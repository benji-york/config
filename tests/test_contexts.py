"""Compare the portable Contexts presets without touching live preferences."""
import base64
import json
from pathlib import Path
import plistlib
import unittest


MACOS = Path(__file__).resolve().parents[1] / "macos"
DOMAIN = "com.contextsformac.Contexts"
KEY = "CTPreferenceSwitchers"


def switchers(data):
    archive = plistlib.loads(base64.b64decode(data, validate=True))

    # Compare values, since NSKeyedArchiver can renumber object references.
    def resolve(value):
        if isinstance(value, plistlib.UID):
            return resolve(archive["$objects"][value.data])
        if isinstance(value, dict):
            return {k: resolve(v) for k, v in value.items()}
        if isinstance(value, list):
            return [resolve(v) for v in value]
        return value

    return resolve(archive["$top"]["root"])["NS.objects"]


class ContextsTests(unittest.TestCase):
    def test_direct_preset_only_enables_a_matching_option_tab_switcher(self):
        shared = json.loads((MACOS / "ui.json").read_bytes())
        direct = json.loads((MACOS / "contexts-direct.json").read_bytes())
        data = direct[DOMAIN][KEY]["$data"]
        self.assertEqual(direct, {DOMAIN: {KEY: {"$data": data}}})

        original = switchers(shared[DOMAIN][KEY]["$data"])
        self.assertEqual([bool(row["enabled"]) for row in original], [True, False, False, False])
        primary = original[0]
        self.assertEqual(primary["spacesOption"], "CTSpacesOptionVisibleAndFullScreen")
        for field in ("hiddenWindowsDisplay", "minimizedWindowsDisplay", "windowlessProcessesDisplay"):
            self.assertEqual(primary[field], "CTItemDisplayInSeparateGroup")

        # Match the primary switcher's filters, changing only the two shortcuts.
        option, shift = 1 << 19, 1 << 17
        third = dict(primary)
        for key, flags in (("nextShortcut", option), ("previousShortcut", option | shift)):
            third[key] = dict(primary[key], KeyCode=48, ModifierFlags=flags)
        self.assertEqual(switchers(data), [primary, original[1], third, original[3]])

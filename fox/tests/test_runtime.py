# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

import json
import tempfile
import zipfile
from pathlib import Path

from marionette_driver.addons import Addons
from marionette_harness import MarionetteTestCase


class TestFoxRuntime(MarionetteTestCase):
    def chrome_script(self, script):
        with self.marionette.using_context(self.marionette.CONTEXT_CHROME):
            return self.marionette.execute_script(script)

    def addon_state(self, addon_id):
        with self.marionette.using_context(self.marionette.CONTEXT_CHROME):
            return self.marionette.execute_async_script(
                """
                const [id, done] = arguments;
                const { AddonManager } = ChromeUtils.importESModule(
                  "resource://gre/modules/AddonManager.sys.mjs"
                );
                AddonManager.getAddonByID(id).then(addon => done(addon && {
                  active: addon.isActive,
                  temporary: addon.temporarilyInstalled,
                  unsigned: addon.signedState == AddonManager.SIGNEDSTATE_MISSING,
                }));
                """,
                script_args=[addon_id],
            )

    def test_unsigned_extension_and_process_mode_restart(self):
        required_prefs = self.marionette.instance.required_prefs
        forced_fission = required_prefs.pop("fission.autostart", None)
        addon_id = "runtime-test@fox.invalid"
        installed = False
        try:
            self.marionette.restart(in_app=False, clean=True)
            defaults = self.chrome_script(
                """
                const { AppConstants } = ChromeUtils.importESModule(
                  "resource://gre/modules/AppConstants.sys.mjs"
                );
                let prefs = Services.prefs.getDefaultBranch("");
                return {
                  signing: prefs.getBoolPref("xpinstall.signatures.required"),
                  signingRequired: AppConstants.MOZ_REQUIRE_SIGNING,
                  isolation: prefs.getBoolPref("fission.autostart"),
                  activeIsolation: Services.appinfo.fissionAutostart,
                  sandboxLevel: prefs.getIntPref("security.sandbox.content.level"),
                };
                """
            )
            self.assertFalse(defaults["signing"])
            self.assertFalse(defaults["signingRequired"])
            self.assertFalse(defaults["isolation"])
            self.assertFalse(defaults["activeIsolation"])
            self.assertGreater(defaults["sandboxLevel"], 0)

            with tempfile.TemporaryDirectory(prefix="fox-extension-") as directory:
                extension = Path(directory) / "unsigned.xpi"
                with zipfile.ZipFile(extension, "w") as archive:
                    archive.writestr(
                        "manifest.json",
                        json.dumps({
                            "manifest_version": 2,
                            "name": "Fox restart test",
                            "version": "1.0",
                            "browser_specific_settings": {"gecko": {"id": addon_id}},
                        }),
                    )
                self.assertEqual(
                    Addons(self.marionette).install(str(extension)), addon_id
                )
                installed = True

            expected = {"active": True, "temporary": False, "unsigned": True}
            self.assertEqual(self.addon_state(addon_id), expected)
            for isolation in [True, False]:
                self.marionette.set_pref("fission.autostart", isolation)
                self.marionette.restart(in_app=True, clean=False)
                self.assertEqual(
                    self.chrome_script("return Services.appinfo.fissionAutostart;"),
                    isolation,
                )
                self.assertEqual(self.addon_state(addon_id), expected)
        finally:
            if installed:
                Addons(self.marionette).uninstall(addon_id)
            self.marionette.clear_pref("fission.autostart")
            if forced_fission is not None:
                required_prefs["fission.autostart"] = forced_fission
            self.marionette.restart(in_app=False, clean=True)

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

    def test_lean_build_defaults_and_ui(self):
        required_prefs = self.marionette.instance.required_prefs
        forced_fission = required_prefs.pop("fission.autostart", None)
        try:
            self.marionette.restart(in_app=False, clean=True)
            state = self.chrome_script(
                """
                const { AppConstants } = ChromeUtils.importESModule(
                  "resource://gre/modules/AppConstants.sys.mjs"
                );
                const prefs = Services.prefs.getDefaultBranch("");
                const tools = SidebarController.getTools().reduce((acc, tool) => {
                  acc[tool.name] = { hidden: tool.hidden };
                  return acc;
                }, {});
                return {
                  build: {
                    dataReporting: AppConstants.MOZ_DATA_REPORTING,
                    telemetryReporting: AppConstants.MOZ_TELEMETRY_REPORTING,
                    crashreporter: AppConstants.MOZ_CRASHREPORTER,
                    normandy: AppConstants.MOZ_NORMANDY,
                    backgroundtasks: AppConstants.MOZ_BACKGROUNDTASKS,
                    updater: AppConstants.MOZ_UPDATER,
                    requireSigning: AppConstants.MOZ_REQUIRE_SIGNING,
                    speechSynthesis: typeof window.speechSynthesis,
                  },
                  stripped: {
                    dataSubmission: prefs.getBoolPref(
                      "datareporting.policy.dataSubmissionEnabled"
                    ),
                    healthreportUpload: prefs.getBoolPref(
                      "datareporting.healthreport.uploadEnabled"
                    ),
                    telemetryEnabled: prefs.getBoolPref("toolkit.telemetry.enabled"),
                    telemetryUnified: prefs.getBoolPref("toolkit.telemetry.unified"),
                    normandy: prefs.getBoolPref("app.normandy.enabled"),
                    studies: prefs.getBoolPref("app.shield.optoutstudies.enabled"),
                    nimbusRollouts: prefs.getBoolPref("nimbus.rollouts.enabled"),
                    aiDefault: prefs.getStringPref("browser.ai.control.default"),
                    mlEnable: prefs.getBoolPref("browser.ml.enable"),
                    mlChat: prefs.getBoolPref("browser.ml.chat.enabled"),
                    linkPreview: prefs.getBoolPref("browser.ml.linkPreview.enabled"),
                    smartGroups: prefs.getBoolPref("browser.tabs.groups.smart.enabled"),
                    translations: prefs.getBoolPref("browser.translations.enable"),
                    extensionsMl: prefs.getBoolPref("extensions.ml.enabled"),
                    pdfjsAltText: prefs.getBoolPref("pdfjs.enableAltText"),
                    aiControlsPane: prefs.getBoolPref("browser.preferences.aiControls"),
                    moreFromMozilla: prefs.getBoolPref(
                      "browser.preferences.moreFromMozilla"
                    ),
                    discoveryStream: prefs.getBoolPref(
                      "browser.newtabpage.activity-stream.discoverystream.enabled"
                    ),
                    topStories: prefs.getBoolPref(
                      "browser.newtabpage.activity-stream.feeds.section.topstories"
                    ),
                    sponsored: prefs.getBoolPref(
                      "browser.newtabpage.activity-stream.showSponsored"
                    ),
                    sponsoredTopSites: prefs.getBoolPref(
                      "browser.newtabpage.activity-stream.showSponsoredTopSites"
                    ),
                    weather: prefs.getBoolPref(
                      "browser.newtabpage.activity-stream.showWeather"
                    ),
                    quickSuggest: prefs.getBoolPref("browser.urlbar.quicksuggest.enabled"),
                    fxAccounts: prefs.getBoolPref("identity.fxaccounts.enabled"),
                    remoteTabSuggest: prefs.getBoolPref(
                      "browser.urlbar.suggest.remotetab"
                    ),
                    processCount: prefs.getIntPref("dom.ipc.processCount"),
                    prelaunch: prefs.getBoolPref("dom.ipc.processPrelaunch.enabled"),
                    newtabPreload: prefs.getBoolPref("browser.newtab.preload"),
                    tabWarmup: prefs.getBoolPref("browser.tabs.remote.warmup.enabled"),
                    prefetchNext: prefs.getBoolPref("network.prefetch-next"),
                    disableDnsPrefetch: prefs.getBoolPref("network.dns.disablePrefetch"),
                    speculativeLimit: prefs.getIntPref(
                      "network.http.speculative-parallel-limit"
                    ),
                    unloadOnLowMemory: prefs.getBoolPref(
                      "browser.tabs.unloadOnLowMemory"
                    ),
                    lowCommitMb: prefs.getIntPref("browser.low_commit_space_threshold_mb"),
                    lowCommitPct: prefs.getIntPref(
                      "browser.low_commit_space_threshold_percent"
                    ),
                    minInactiveMs: prefs.getIntPref(
                      "browser.tabs.min_inactive_duration_before_unload"
                    ),
                  },
                  preserved: {
                    widevineVisible: prefs.getBoolPref(
                      "media.gmp-widevinecdm.visible"
                    ),
                    widevineEnabled: prefs.getBoolPref(
                      "media.gmp-widevinecdm.enabled"
                    ),
                    webrtc: prefs.getBoolPref("media.peerconnection.enabled"),
                    pdfjsDisabled: prefs.getBoolPref("pdfjs.disabled"),
                    reader: prefs.getBoolPref("reader.parse-on-load.enabled"),
                    webglDisabled: prefs.getBoolPref("webgl.disabled"),
                    newtabSearch: prefs.getBoolPref(
                      "browser.newtabpage.activity-stream.showSearch"
                    ),
                    newtabTopSites: prefs.getBoolPref(
                      "browser.newtabpage.activity-stream.feeds.topsites"
                    ),
                    langpackSigning: prefs.getBoolPref(
                      "extensions.langpacks.signatures.required"
                    ),
                    sandboxLevel: prefs.getIntPref("security.sandbox.content.level"),
                  },
                  tools,
                };
                """
            )
            for flag in [
                "dataReporting",
                "telemetryReporting",
                "crashreporter",
                "normandy",
                "backgroundtasks",
                "updater",
                "requireSigning",
            ]:
                self.assertFalse(state["build"][flag], flag)
            self.assertEqual(state["build"]["speechSynthesis"], "undefined")

            stripped = state["stripped"]
            self.assertEqual(stripped["aiDefault"], "blocked")
            self.assertEqual(stripped["processCount"], 2)
            self.assertEqual(stripped["speculativeLimit"], 0)
            self.assertEqual(stripped["lowCommitMb"], 512)
            self.assertEqual(stripped["lowCommitPct"], 10)
            self.assertEqual(stripped["minInactiveMs"], 300000)
            self.assertTrue(stripped["disableDnsPrefetch"])
            self.assertTrue(stripped["unloadOnLowMemory"])
            for key in [
                "dataSubmission",
                "healthreportUpload",
                "telemetryEnabled",
                "telemetryUnified",
                "normandy",
                "studies",
                "nimbusRollouts",
                "mlEnable",
                "mlChat",
                "linkPreview",
                "smartGroups",
                "translations",
                "extensionsMl",
                "pdfjsAltText",
                "aiControlsPane",
                "moreFromMozilla",
                "discoveryStream",
                "topStories",
                "sponsored",
                "sponsoredTopSites",
                "weather",
                "quickSuggest",
                "fxAccounts",
                "remoteTabSuggest",
                "prelaunch",
                "newtabPreload",
                "tabWarmup",
                "prefetchNext",
            ]:
                self.assertFalse(stripped[key], key)

            preserved = state["preserved"]
            self.assertTrue(preserved["widevineVisible"])
            self.assertTrue(preserved["widevineEnabled"])
            self.assertTrue(preserved["webrtc"])
            self.assertFalse(preserved["pdfjsDisabled"])
            self.assertTrue(preserved["reader"])
            self.assertFalse(preserved["webglDisabled"])
            self.assertTrue(preserved["newtabSearch"])
            self.assertTrue(preserved["newtabTopSites"])
            self.assertTrue(preserved["langpackSigning"])
            self.assertGreater(preserved["sandboxLevel"], 0)

            self.assertTrue(state["tools"]["aichat"]["hidden"])
            self.assertTrue(state["tools"]["syncedtabs"]["hidden"])

            self.marionette.navigate("about:preferences")
            hidden_panes = self.marionette.execute_script(
                """
                const isHidden = id => {
                  const el = document.getElementById(id);
                  return !el || el.hidden;
                };
                return {
                  categoriesPresent: !!document.getElementById("categories"),
                  ai: isHidden("category-ai-features"),
                  moreFromMozilla: isHidden("category-more-from-mozilla"),
                  experimental: isHidden("category-experimental"),
                };
                """
            )
            self.assertTrue(hidden_panes["categoriesPresent"])
            self.assertTrue(hidden_panes["ai"])
            self.assertTrue(hidden_panes["moreFromMozilla"])
            self.assertTrue(hidden_panes["experimental"])
        finally:
            if forced_fission is not None:
                required_prefs["fission.autostart"] = forced_fission
            self.marionette.restart(in_app=False, clean=True)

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

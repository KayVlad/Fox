/* Any copyright is dedicated to the Public Domain.
 * http://creativecommons.org/publicdomain/zero/1.0/ */

add_task(async function test_shared_process_settings() {
  await SpecialPowers.pushPrefEnv({
    set: [
      ["dom.ipc.processCount", 12],
      ["fission.autostart", false],
      ["browser.preferences.defaultPerformanceSettings.enabled", false],
    ],
  });

  await openPreferencesViaOpenPreferencesAPI(PERF_PREF_PANE, {
    leaveOpen: true,
  });
  let tab = gBrowser.selectedTab;
  try {
    let doc = tab.linkedBrowser.contentDocument;
    let count = doc.getElementById("contentProcessCount");
    let isolation = doc.getElementById("siteIsolation");
    let recommended = doc.getElementById("useRecommendedPerformanceSettings");
    await count.updateComplete;

    ok(BrowserTestUtils.isVisible(count), "Custom process limit is visible");
    is(count.value, "12", "Existing custom counts remain selectable");
    is(
      count.disabled,
      Services.appinfo.fissionAutostart,
      "Changing the pref does not disable isolation until restart"
    );

    if (!Services.appinfo.fissionAutostart) {
      count.value = "2";
      await count.updateComplete;
      count.dispatchEvent(new Event("change", { bubbles: true }));
      await TestUtils.waitForCondition(
        () => Services.prefs.getIntPref("dom.ipc.processCount") == 2,
        "The selected process count is saved"
      );
      is(
        Services.prefs.getIntPref("dom.ipc.processCount"),
        2,
        "The selector updates the shared process pool limit"
      );
    }

    isolation.click();
    await count.updateComplete;
    ok(
      Services.prefs.getBoolPref("fission.autostart"),
      "Site isolation can be enabled for the next startup"
    );
    ok(count.disabled, "The shared process limit is disabled for isolation");

    recommended.click();
    await count.updateComplete;
    is(
      Services.prefs.getIntPref("dom.ipc.processCount"),
      Services.prefs.getDefaultBranch("").getIntPref("dom.ipc.processCount"),
      "Recommended settings restore the default process limit"
    );
    ok(
      !BrowserTestUtils.isVisible(count),
      "Recommended settings hide the process limit"
    );
  } finally {
    BrowserTestUtils.removeTab(tab);
  }
});

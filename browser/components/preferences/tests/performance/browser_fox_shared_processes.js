/* Any copyright is dedicated to the Public Domain.
 * http://creativecommons.org/publicdomain/zero/1.0/ */

add_task(async function test_shared_process_allocation() {
  await SpecialPowers.pushPrefEnv({
    set: [
      ["dom.ipc.processCount", 1],
      ["privacy.userContext.enabled", true],
    ],
  });

  let tabs = [];
  let privateWindow;
  let pools = new Map();
  let path =
    "/browser/browser/components/preferences/tests/performance/file_fox_process.html";

  async function openPage(win, host, userContextId = 0) {
    let tab = await BrowserTestUtils.openNewForegroundTab({
      gBrowser: win.gBrowser,
      opening() {
        win.gBrowser.selectedTab = BrowserTestUtils.addTab(
          win.gBrowser,
          `https://${host}${path}`,
          { userContextId }
        );
      },
    });
    tabs.push(tab);
    let browser = tab.linkedBrowser;
    ok(
      browser.remoteType == "web" || browser.remoteType.startsWith("web=^"),
      "The page uses a shared web-process pool"
    );
    is(
      browser.contentPrincipal.originAttributes.userContextId,
      userContextId,
      "The page retains its container identity"
    );
    let context = browser.browsingContext;
    let pid = context.currentWindowGlobal.osPid;
    if (pools.has(browser.remoteType)) {
      is(
        pid,
        pools.get(browser.remoteType),
        "Sites in the same pool share a process"
      );
    } else {
      pools.set(browser.remoteType, pid);
    }
    is(context.children.length, 1, "The cross-site frame loaded");
    is(
      context.children[0].currentWindowGlobal.osPid,
      pid,
      "The cross-site frame shares its parent process"
    );
    let title = await SpecialPowers.spawn(
      browser,
      [],
      () => content.document.title
    );
    is(title, "Fox shared process test", "The content process responds");
    return browser;
  }

  try {
    await openPage(window, "example.com");
    await openPage(window, "example.net");
    await openPage(window, "example.com", 1);
    await openPage(window, "example.net", 1);
    privateWindow = await BrowserTestUtils.openNewBrowserWindow({
      private: true,
    });
    let privateBrowser = await openPage(privateWindow, "example.net");
    await openPage(privateWindow, "example.com");
    is(
      privateBrowser.contentPrincipal.originAttributes.privateBrowsingId,
      1,
      "The private page retains its private browsing identity"
    );
    is(
      pools.size,
      3,
      "Normal tabs, the container, and private tabs have separate pools"
    );
    is(
      new Set(pools.values()).size,
      3,
      "The three pools use separate processes"
    );
  } finally {
    for (let tab of tabs) {
      BrowserTestUtils.removeTab(tab);
    }
    if (privateWindow) {
      await BrowserTestUtils.closeWindow(privateWindow);
    }
  }
});

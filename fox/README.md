# Fox personal Firefox fork

Based on Mozilla Firefox release, initially 160.0.1 at
`b59ea98ffcd5707003e24c773f7a81eaca13a625`.

## Repository

- `origin`: https://github.com/KayVlad/Fox.git
- `upstream`: https://github.com/mozilla-firefox/firefox.git
- Local development branch: `fox`
- The local clone contains a shallow release history to conserve disk space.

## Scope

Fox is a leaner Firefox fork for everyday browsing on resource-constrained
devices. It defaults to:

- Persistent unsigned WebExtensions (`xpinstall.signatures.required=false`),
  while language packs still require signatures and the OS content sandbox stays
  enabled.
- Shared web content processes (`fission.autostart=false`) with a default shared
  pool limit of `2` (`dom.ipc.processCount=2`), plus Linux low-memory tab
  unloading enabled (`browser.tabs.unloadOnLowMemory=true`, 10% / 512 MiB
  thresholds, 5-minute minimum inactivity) and idle preloading/prefetching
  disabled (`dom.ipc.processPrelaunch.enabled=false`,
  `browser.newtab.preload=false`, `browser.tabs.remote.warmup.enabled=false`,
  `network.prefetch-next=false`, `network.dns.disablePrefetch=true`,
  `network.http.speculative-parallel-limit=0`).
- Telemetry, data reporting, Normandy/studies, Nimbus rollouts, crash reporting,
  parental controls, speech synthesis, necko-wifi, and background tasks disabled
  at build time and/or via defaults.
- AI and local ML features disabled (`browser.ai.control.default="blocked"`,
  `browser.ml.enable=false`, chatbot sidebar, link previews, smart tab groups,
  local translations, PDF.js AI alt-text) with the AI Controls Settings pane
  hidden.
- Minimal New Tab (search bar and shortcuts only; no Pocket/Discover stories,
  sponsored tiles, weather, widgets, or CFR promos), clean URL bar suggestions,
  and More from Mozilla hidden.
- Mozilla Accounts and Sync disabled by default (`identity.fxaccounts.enabled=false`),
  hiding Sync toolbar/sidebar UI and account promos.

Everyday browsing features stay enabled: Widevine/EME DRM support, hardware
video decoding and WebGL, WebRTC, the built-in PDF viewer (without AI alt-text),
Reader Mode, and Developer Tools.

In Settings, open Tabs and Browsing, then Performance. Turn off "Use recommended
performance settings" to show the shared content process limit. Choose 1–8
processes; an existing custom value is also preserved in the selector. Restart
after changing the process settings. The limit controls the shared web-process
pool. Normal tabs, private windows, and each container have separate pools,
each with this limit. GPU, networking, extensions, privileged pages, and other
process types have separate allocation rules.

"Enable site isolation" restores Fission after restart. The shared process
selector is disabled while Fission is active or selected for the next startup.
Existing profiles with explicit preferences keep their choices. Setting
`xpinstall.signatures.required=true` restores WebExtension signature enforcement.

The full source build and the settings, shared-process, signing, and browser
restart tests have passed locally on SteamOS. See [validation](VALIDATION.md)
for results and limits.

Install unsigned `.xpi` files through `about:addons` for persistent installation.

## Build configuration

The ignored root `mozconfig` sources the tracked `fox/mozconfig`. Recreate it
with `. "$topsrcdir/fox/mozconfig"` as its single line when setting up a new clone.

The configuration uses unofficial branding and four build jobs, and disables
debug symbols, tests, the Mozilla application updater, crash reporter, parental
controls, Web Speech / speech-dispatcher, necko-wifi, background tasks, and
telemetry reporting. `browser/moz.configure` also disables Health Report and
Normandy so `MOZ_DATA_REPORTING` is compiled out.
Updates must be built from upstream; do not point this fork at Mozilla's binary
update service. Full source builds are required to validate signing and native
process-model changes. Artifact builds are insufficient for those changes.

`MOZ_REQUIRE_SIGNING` is explicitly empty so the runtime signing preference can
be changed. The Fox patch sets `xpinstall.signatures.required=false` by default.

On a supported Linux build host:

```sh
./mach --no-interactive bootstrap --application-choice browser --no-system-changes
./mach build
./mach run --no-remote --profile /absolute/path/to/a/dedicated/fox-profile
```

Bootstrap with `--no-system-changes` installs user-local tooling, including the
compiler and Linux sysroot, but does not supply GNU make. On the initial SteamOS
3.9.5 host, configure succeeds using the installed FreeDesktop SDK's GNU Make:

```sh
mkdir -p /tmp/fox-build-bin
ln -sf /home/deck/.local/share/flatpak/runtime/org.freedesktop.Sdk/x86_64/25.08/active/files/bin/make /tmp/fox-build-bin/make
export PATH="/tmp/fox-build-bin:$PATH"
./mach configure
```

For tests, use `MOZCONFIG=fox/mozconfig-test`, which enables tests and uses
`obj-fox-test`. Do not reuse a daily browsing profile for development.

```sh
MOZCONFIG=fox/mozconfig-test ./mach build
MOZCONFIG=fox/mozconfig-test ./mach mochitest --headless browser/components/preferences/tests/performance
MOZCONFIG=fox/mozconfig-test ./mach mochitest --headless --disable-fission --setpref dom.ipc.processCount=1 browser/components/preferences/tests/performance
MOZCONFIG=fox/mozconfig-test ./mach xpcshell-test toolkit/mozapps/extensions/test/xpcshell/test_signed_updatepref.js toolkit/mozapps/extensions/test/xpcshell/test_signed_langpack.js
MOZCONFIG=fox/mozconfig-test ./mach marionette-test --headless fox/tests/test_runtime.py
```

## Upstream updates

```sh
git fetch --depth=100 upstream release
git switch fox
git merge upstream/release
```

If Git cannot find a common ancestor, deepen the upstream history until the
previous base is present. Review conflicts, build, and test before pushing.
Avoid replacing the fork branch with upstream or force-pushing as an update
shortcut.

`mach test --auto` currently receives a 404 from Mozilla's test-selection service
for this release-fork base. The direct harness commands above work locally.

To launch the verified test build with a dedicated development profile:

```sh
mkdir -p artifacts/fox-profile
MOZCONFIG=fox/mozconfig-test ./mach run --no-remote --profile "$PWD/artifacts/fox-profile"
```

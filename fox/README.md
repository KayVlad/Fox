# Fox personal Firefox fork

Based on Mozilla Firefox release, initially 160.0.1 at
`b59ea98ffcd5707003e24c773f7a81eaca13a625`.

## Repository

- `origin`: https://github.com/KayVlad/Fox.git
- `upstream`: https://github.com/mozilla-firefox/firefox.git
- Local development branch: `fox`
- The local clone contains a shallow release history to conserve disk space.

## Scope

Fox defaults to allowing persistent unsigned WebExtensions and sharing web
content processes between sites. The OS content sandbox stays enabled.
Language packs still require signatures.

In Settings, open Tabs and Browsing, then Performance. Turn off "Use recommended
performance settings" to show the shared content process limit. Choose 1–8
processes; an existing custom value is also preserved in the selector. Restart
after changing the process settings. The limit controls the shared web-process
pool. Normal tabs, private windows, and each container have separate pools,
each with this limit. GPU, networking, extensions, privileged pages, preallocated
processes, and other process types have separate allocation rules.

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
debug symbols, tests, and the Mozilla application updater.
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

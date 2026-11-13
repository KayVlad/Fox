# Fox local validation

Date: 2026-11-13. Base: Firefox 160.0.1, commit
`b59ea98ffcd5707003e24c773f7a81eaca13a625`, with the local Fox changes.

Host: SteamOS 3.9.5, x86_64, approximately 14 GiB RAM and 8 GiB swap.
Configuration: `fox/mozconfig-test`; optimized full source build, tests enabled,
debug symbols disabled, signing requirement disabled. The build used Mozilla's
Clang and Linux sysroot with GNU Make 4.4.1 from the FreeDesktop SDK.

## Build and functional checks

| Check | Result |
| --- | --- |
| Full source build | Passed; approximately 119 minutes |
| Frontend refresh | Passed |
| Preferences suite with Fission | 46 passed; no unexpected results |
| Preferences suite without Fission | 83 passed; no unexpected results |
| Extension signing xpcshell tests | Both files passed |
| Full-browser restart smoke test | Passed |
| Relevant JavaScript, Fluent, manifest, and Python lint | Passed |

The settings test checks custom counts, saving a selection, the disabled state
while Fission is active, and restoring recommended settings. The allocation
test checks cross-site tabs and frames, a container, and a private window.
With a limit of one, ordinary sites share a process within each pool. Normal
tabs, each container, and private windows retain separate pools and processes.
This is a limit per shared web-process pool, not a total process cap.

The signing tests check an unsigned extension remains active after an add-on
manager restart and signature rescan, and that language-pack signatures remain
required. The Marionette test installs a permanent unsigned extension and
checks it stays active across full browser restarts into both Fission modes.
It also checks the compiled signing flag, preference defaults, and a positive
content-sandbox default level. Tests use temporary profiles.

Logs are under `artifacts/`: `build-test.log`, `test-performance-isolated-final.log`,
`test-performance-shared-2.log`, `test-signing.log`, and `test-runtime.log`.

## Memory comparison

Both local AWSY multi-site replay runs passed. They used twelve pages, one
iteration, a two-second pause between tabs, and a thirty-second settling
interval. The shared run used `--disable-fission` and
`--setpref dom.ipc.processCount=1`; the isolated run used
`--setpref fission.autostart=true`. The default shared limit was not changed
by this patch.

At the `TabsOpenSettled` checkpoint, before forced garbage collection:

| Metric | Fission enabled | Shared mode, limit 1 | Reduction |
| --- | ---: | ---: | ---: |
| AWSY resident memory | 1,772.84 MiB | 1,402.95 MiB | 20.86% |
| Explicit memory | 1,446.18 MiB | 1,112.81 MiB | 23.05% |
| Reported web content processes | 25 | 1 | |

These are one paired local sample on recorded pages, not a general browsing
benchmark or a statistically established performance improvement. The workload
used normal tabs; container and private pools were checked separately by the
functional test. Resident memory remained nonzero for services outside the
shared pool.

Raw data: `artifacts/awsy-isolated/perfherder-data.json` and
`artifacts/awsy-shared/perfherder-data.json`. Both directories contain full
memory reports. Logs: `artifacts/test-memory-isolated-2.log` and
`artifacts/test-memory-shared.log`.

The older TP5 localhost page set was avoided because different localhost ports
have the same site identity in this release. Results paths must be absolute
for the memory dumper. The generated proxy policy in the build's distribution
directory was removed after replay testing, restoring normal proxy selection.

## Tooling notes

`mach test --auto` returned HTTP 404 from Mozilla's test-selection service for
the fork's release base. Direct mochitest and xpcshell harness commands work.
The broad lint command attempted an unrelated cargo-audit setup, which failed
because the host has no `cc` command. Linters relevant to this patch were run
directly instead. ESLint intentionally ignores the preprocessed `firefox.js`;
the preference linter checks that file.

The first selector test exposed a callback binding error; it was corrected
before the passing runs. Shared-mode tests established the separate pool
boundaries described above. Leak detection was unavailable in this non-debug
build, and no general responsiveness benchmark has been run.

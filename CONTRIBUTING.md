# Contributing to Ultimate Wireless Projection

Thanks for helping! Contributions are encouraged, and good ones will be accepted.

## Contribution policy

- **Maintainer-gated.** The project is maintained by [KSubedi](https://github.com/KSubedi). Every outside change
  arrives as a pull request, and the maintainer reviews and merges it. This keeps what reaches people's cars
  safe and consistent; it isn't a sign that contributions are unwelcome.
- **What's accepted.** Bug fixes, ports to new cars and firmware, AR HUD and EV improvements, new features,
  tests, tools and documentation are all in scope. A change is merged when it follows the [rules](#rules)
  below, is tested (on the mock head unit, and on a real car where it touches the car), and fits the project.
- **Talk first for big changes.** For a new feature or a large refactor, open an issue first, so we can agree
  on the approach before you spend the time.
- **Feedback, not silence.** If a pull request can't be merged as it is, the maintainer will say what it
  needs. The maintainer has the final say on what is merged and released.
- **Credit.** Contributors are credited in the README and in [NOTICE.md](NOTICE.md) where their work is used.
- **Licence.** By contributing you agree your work is licensed under the project's [GPL-3.0](LICENSE).

## Ways to help

You don't need to write code to contribute:

- **Drive reports.** After a drive, attach your logs to an issue with the **EV6 AR drive report** form; the
  [README](README.md#report-a-problem) explains how the install drive collects them.
- **Port to your car.** Owners of other Hyundai, Kia and Genesis Gen5W cars, especially with an AR HUD, are the
  most wanted. Run the read-only porting kit and file a port request: see the [porting guide](PORTING.md).
- **Test a build** on your car and say how it went.
- **Code:** read on.

Security problems go through [SECURITY.md](SECURITY.md), not public issues.

## Setup (Linux)

| Need | For | Fedora / Ubuntu package |
|---|---|---|
| `clang`, `lld` | building `lpatch` and `libev6aac.so` | `clang lld` |
| `qemu-arm-static` | running the ARM `lpatch` in tests and the mock head unit | `qemu-user-static` |
| Python 3 + `bsdiff4` | patch tools and tests | `pip install --require-hashes -r tools/requirements.txt` |
| `mksh` (recommended) | testing scripts in the head unit's own shell | `mksh` |
| `zip`, `unzip` | packages and kits | `zip unzip` |

## Layout

| Path | What |
|---|---|
| `packages/wireless-carplay-aa/` | The NEMESIS package: `scripts/` (install, uninstall, on-unit build), `comp/<part>/` (one folder per part). |
| `patches/` | Per-car patch sets that rebuild the projection apps from the car's own stock files, and `cars` (which product id uses which set). See [patches/README.md](patches/README.md). |
| `recipes/` | Byte-checked native-library patches applied by `lpatch`. |
| `tools/lpatch/` | `lpatch`, the small static ARM tool that patches on the head unit. |
| `src/ev6aac/` | `libev6aac.so`, the AAC/Opus audio converter for wireless CarPlay. |
| `kits/leafia/` | The read-only USB kit: compatibility report, problem summary, and private logs, stock files and keys. |
| `docs/` | The compatibility website (GitHub Pages). |
| `tools/` | Builders, the porting tool, and the mock head unit. |

## Build

```sh
tools/build-package.sh                       # dist/Evergreen_Wireless_CarPlay_AA.zip
tools/build-kit.sh [quick|standard|port|full]  # dist/leafia-kit*.zip (default: standard)
tools/lpatch/build.sh                        # lpatch (ARM) and lpatch-host
src/ev6aac/build.sh                          # libev6aac.so (CLANG=clang-18 for a byte-identical build)
tools/mkmenu.py <stock dir>                  # the Phone Projection menu fix for one car
```

Make a recipe from a stock/patched library pair:

```sh
tools/mkrecipe.py <id> /system/lib/libX.so stock.so patched.so --desc "what it does"
```

## Test

```sh
tools/lpatch/test.sh                         # lpatch: fresh vs committed build, recipes, deltas
tools/check-downloads.sh                     # the website's kit zips match kits/
```

**Mock head unit.** `tools/mock/install-test.sh` installs and uninstalls the package against a copy of a car's
stock `/system` on your computer, and passes only if uninstall restores it byte for byte. The kit's
`LEAFIA/private/stock/` folder works as the stock tree:

```sh
MOCK_SH=mksh MOCK_NEMESIS=1.15 tools/mock/install-test.sh dist/Evergreen_Wireless_CarPlay_AA.zip \
    CVEV.USA.0000.V015.012.260507 cvev_us /path/to/LEAFIA/private/stock
```

List your test cars in `tools/mock/cars.local` (git-ignored) and run them all with
`tools/mock/matrix.sh dist/Evergreen_Wireless_CarPlay_AA.zip`. Run the hooks with `MOCK_SH=mksh`: the head
unit's shell lacks commands your desktop shell has (`printf`, `tail`, ...).

## Adding a car

The full walkthrough is in [PORTING.md](PORTING.md).

Only a car's **newest firmware** is supported for its region (currently 260507 in the US, 260206 in Canada). A report from older firmware gets a request to update the head unit, not a port.

1. The owner runs the porting kit (`UWP-Porting-Kit.zip`), files a port request with its `attach-to-issue`
   report, and follows the [private file submission instructions](PORTING.md#send-private-files) if the
   `send-privately` folder is needed.
2. `tools/port.py` ports the app changes to it and writes `patches/<car>/` plus its `cars` line
   (`tools/port.py --help`).
3. Mock-test it with the owner's `share/` folder.
4. Add it to `docs/data/compat.json` with status `testing`, and move it to `supported` once an owner confirms
   it on a real car. Whenever you change the car table or patch manifests, regenerate the compatibility
   data with `python3 tools/compat-built.py`, verify it with `python3 tools/compat-built.py --check`, and
   commit the generated data with the port.

Cars without a patch set already get **basic mode** (wireless Android Auto only).

## Rules

These keep cars safe and the project legal:

- **No manufacturer files in the repo**: only recipes, patch sets (deltas that rebuild from the car's own
  files), checksums and our own code. Stock firmware, full modified apps and key files stay private.
- **Every write to `/system`** needs a stock-checksum check first, a backup, and an uninstall that restores
  the exact stock bytes. Prove it on the mock head unit.
- **Never** flash MICOM, bootloaders or modem firmware, or anything meant for another car.
- **No raw CAN frames.** Vehicle commands only through the stock services, each reviewed separately.
- **Kits are read-only**, and their `public` output must stay safe to post: no VINs, serial numbers, phone
  details or account data.
- **Package scripts run on the head unit's toolbox shell (mksh):** no `printf`, `awk`, `tail` or other
  commands it lacks (`tools/build-package.sh` refuses `printf`).

## Pull requests

- Branch from `main` and open a pull request against it; the maintainer reviews and merges.
- Describe the change in plain words, and say what you tested: which cars, mock or real.
- CI must pass. For a first-time contributor, a maintainer approves the workflow run.
- CI only runs the checks for what you changed (lpatch, `libev6aac.so`, the kit, the package); a docs-only change runs none. Changing a workflow runs them all.
- If you change the kit, rebuild every published size: `tools/check-downloads.sh --fix`.
- Don't put links to AI chat sessions in commits or PR descriptions.

## Releases

The release workflow runs the full CI suite, including the compatibility check. A standard release
tag on `main` must match `package-version` in `packages/wireless-carplay-aa/NEMESIS.data`.
For example, when that version is `1.3.0`, the standard tag is `v1.3.0`.

Standard package betas may use `v<package-version>-beta.<number>` on another branch. For a CarPlay
AR beta, use the `VERSION` in `tools/build-carplay-ar-installer.py` and include the tested snapshot
under `releases/carplay-ar/<version>/` in the tagged commit. The release workflow validates that
snapshot before packaging it.

After all checks pass, a standard release includes the installable package, the four Leafia kit
sizes, and `SHA256SUMS` built from the tagged commit.

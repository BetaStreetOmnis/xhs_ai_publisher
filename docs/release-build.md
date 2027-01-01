# Release Build

The release workflow uses Nuitka on Windows and Linux and PyInstaller on both macOS architectures. Run the native builds on their respective target systems.

## Supported Python

Use Python 3.10–3.12. Python 3.11 or 3.12 is recommended.

Python 3.13 is not currently recommended for this project because PyQt5 and the test environment can fail in that runtime.

## Windows and Linux build dependencies

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-build.txt
```

On Windows:

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -r requirements-build.txt
```

## Build Standalone

```bash
python scripts/build_nuitka.py --clean
```

Windows keeps the console hidden by default. To keep it visible while debugging:

```bash
python scripts/build_nuitka.py --clean --with-console
```

Print the command without running Nuitka:

```bash
python scripts/build_nuitka.py --dry-run
```

## macOS

Use a clean Python 3.11 environment on the target architecture. Intel macOS may need Rust, Xcode command line tools and OpenSSL development files for a source build of cryptography. The Intel CI job locates OpenSSL using Homebrew. Keep PyQt5 at the tested version in requirements.txt. The macOS spec uses the release number for CFBundleShortVersionString, the Apple candidate format for CFBundleVersion (for example, 2.0.0fc3) and the full project version in CFBundleGetInfoString.

```bash
python -m pip install -r requirements.txt -r requirements-macos.txt
bash scripts/package_macos.sh dist-macos
dist-macos/XHS-AI-Publisher.app/Contents/MacOS/XHS-AI-Publisher --smoke-test
```

A local review bundle is ad hoc signed. It can fail Gatekeeper. Use an isolated hosted runner for the production path. In the protected GitHub environment `macos-signing-release`, configure secrets `MAC_CERT_P12_BASE64`, `MAC_CERT_PASSWORD` and `APPLE_API_KEY_BASE64` (App Store Connect team API key in P8 format). Set variables `MAC_SIGN_IDENTITY` (full Developer ID Application identity), `APPLE_KEY_ID` and `APPLE_ISSUER_ID`. Keep private material out of git and logs. Require approval and restrict the environment to protected release tags.

On a version tag the build signs the application and nested code, waits for an accepted notarization result, staples the ticket and checks the extracted bundle with codesign, stapler and Gatekeeper. Both architectures must pass.

## Review and draft

Use **Desktop release candidate** on a branch, or push the designated `review/rc3-packages` branch for a review run. The `desktop-build` environment needs no secrets. The workflow runs offline regressions, smoke-tests the source and each extracted archive, requires all four package names and writes `SHA256SUMS.txt`. Branch runs only produce Actions artifacts.

For full local integration tests install the complete Playwright Chromium package with `python -m playwright install chromium` and set `PLAYWRIGHT_BROWSERS_PATH` consistently for installation and tests. The persistent profile test checks for the browser executable as well as the headless shell.

Only an exact version tag can open a new GitHub draft. First review [Windows signing](windows-signing.md), both Mac identities and the matching release notes. The draft job verifies checksums and the tag target. Publication stays manual. Never replace an existing public tag to retry a release.

## Runtime Data

Packaged builds keep runtime data outside the application directory. See:

```text
docs/runtime-config.md
```

## Desktop dependencies

The rc.3 standalone build includes the Playwright driver for optional desktop form filling. The build excludes browser downloads and checks for the driver executable and CLI. The packaged smoke check starts the driver without starting a browser. Authors can use an installed Chrome, Edge or compatible Chromium. Drafts, reminders, local layout, and export do not need Chromium. Run the packaged executable with `--smoke-test` before distributing it. Check the [Windows signing policy](windows-signing.md) before preparing Windows builds.

## Standalone preview installers

The release candidate archives already include the Python runtime. Package the exact archives that passed the desktop workflow and compare their hashes with its manifest. Leave the protected signed release workflow unchanged.

- For Windows, dispatch **Windows preview installer** on the default branch with the successful desktop run ID. The job matches its source commit to the preview tag, creates a per-user NSIS installer, tests both shortcuts, exports an edited note and checks that uninstall preserves a file in the data directory. The result is an unsigned preview artifact. No upload to Releases happens automatically.
- For macOS, use a Mac capable of running the target architecture. Run `bash scripts/make_preview_dmg.sh arm64 XHS-AI-Publisher-macos-arm64.tar.gz packages` and repeat with `x64` in both places for Intel. The script mounts the image read-only, copies the app into a temporary Applications folder and runs the export check after ejecting. It preserves the original ad hoc signature. Preview images do not carry Apple notarization.
- Publish the tested files alongside the source starter. Keep the original checksum file for existing downloads, add a combined checksum file, then verify the public asset hashes before linking them in both READMEs and the site.

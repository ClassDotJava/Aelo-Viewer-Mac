# Aurexa 0.65 — Mac deployment guide

Historical 0.65 notes. For this kit, follow [MAC_BUILD_0_83.md](MAC_BUILD_0_83.md) and `MACOS_START_HERE.txt`.

The download is a source kit, not a compiled Mac installer. You can start a Mac cloud build from Windows using the included GitHub Actions workflow. A Windows EXE cannot be converted into a Mac application by building another installer.

## Build from Windows

1. Extract the full 0.65 source ZIP. Keep your existing working kit as a backup.
2. Run `PREPARE_MAC_REPOSITORY.cmd` inside the extracted folder. You need Python 3.11 or newer. This creates a sibling folder named `Aurexa-Mac-Build-Repository`, excluding Windows builds, distribution outputs and the shop backend. It does not upload anything.
3. In GitHub Desktop, choose **File > Add local repository**, select the generated folder, and choose **create a repository here** if prompted. Confirm the local path is the generated folder, not a nested empty folder. Commit the files and publish the repository. Review the files before publishing; do not add credentials or signing certificates.
4. On GitHub, verify `build_macos.py`, `source-lock.json`, `source/` and `.github/workflows/build-macos.yml` are at the repository root. Enable Actions if prompted.
5. Open **Actions > Build Aurexa for macOS > Run workflow**. Choose the branch containing the kit. Start with **2** compiler jobs; use **1** if the runner runs out of memory. GitHub runner availability and usage limits apply.
6. After a successful run, download **Aurexa-macOS-test-build** under Artifacts. Extract that download to find the DMG, matching source ZIP, build report and checksums.
7. On a Mac, open the DMG and copy Aurexa Viewer to Applications. Test launch, login, themes, shop previews, inventory, sound and permissions. Test on both Intel and Apple Silicon before promising support for both.

If the preparation destination already exists, choose a new one from PowerShell in the kit folder:

```powershell
py -3 PREPARE_MAC_REPOSITORY.py --destination "C:\Users\ethan\Desktop\Aurexa-Mac-065"
```

The cloud workflow creates an **ad-hoc signed test build**, not an Apple-notarized public release. macOS can warn about or block it. For customers, use the signing process below; do not ask them to disable system security.

## Build directly on a Mac

Install full Xcode 26.3 or newer and Python 3.11 or newer. Open Xcode once and complete its first-launch prompts. Command Line Tools alone are insufficient. Aim for 40 GB free disk space; preflight stops below 20 GB.

In Terminal, change into the extracted kit folder and run:

```bash
bash BUILD_MACOS.command --check-only
bash BUILD_MACOS.command --jobs 2
```

For a custom Xcode location:

```bash
bash BUILD_MACOS.command --xcode "/Applications/Xcode.app" --jobs 2
```

The builder discovers a compatible installed full Xcode and prints its path. An existing `DEVELOPER_DIR` is respected; unset an obsolete value or pass `--xcode`.

The output is in the newest directory under `dist/`. Check `BUILD_REPORT.json` for the actual minimum macOS version derived from the built native dependencies. Do not promise older macOS support without checking that report and testing.

## Public signing and notarization

Use a Mac with your Apple Developer **Developer ID Application** identity and private key installed in Keychain. Set up a `notarytool` keychain profile using Apple's instructions. Keep credentials and signing files out of GitHub and the downloadable kit.

```bash
bash BUILD_MACOS.command --jobs 2 \
  --sign-identity "Developer ID Application: YOUR NAME (TEAMID)" \
  --notary-profile "aurexa-notary"
```

To sign/package an already completed, unchanged 0.65 Mac build on the same machine:

```bash
bash BUILD_MACOS.command --package-only \
  --sign-identity "Developer ID Application: YOUR NAME (TEAMID)" \
  --notary-profile "aurexa-notary"
```

Replace the example identity/profile with your own. Packaging checks architectures, dependencies and theme assets; signs nested components before the application; submits the DMG; and staples only after acceptance. Check the signature result in `BUILD_REPORT.json`. Test the delivered DMG on another Mac and distribute the matching source and license material with it.

## Troubleshooting

- **Workflow missing:** commit `.github/workflows/build-macos.yml` on the default branch; do not put another kit folder above it.
- **No supported Xcode:** install compatible full Xcode, use `--xcode` for a custom path, or check the cloud runner's current software list.
- **Build failed:** download **Aurexa-macOS-build-log** from the run and share the first compiler/configuration error. The final autobuild error alone does not explain the cause.
- **No completed build / changed source:** perform the full build before package-only. This guard prevents packaging an older binary as the updated viewer.
- **Conflicting build folder:** preserve it and use `bash BUILD_MACOS.command --work-dir "$HOME/Aurexa-build-065" --jobs 2`.
- **Shop preview still missing:** click Refresh; compare a bundled product with an uploaded product. Uploaded artwork requires a reachable shop asset endpoint. Send the affected theme/product and a screenshot if it persists.

## Windows update and shop changes

The small update merges into a complete 0.64 kit. Alternatively, use the full kit in a new folder. Close Aurexa, run `BUILD_AUREXA.cmd`, test with `START_AUREXA.cmd`, then run `BUILD_INSTALLER.cmd`. Building only the installer does not compile these C++ changes.

Shop specimen previews now have a consistent neutral backdrop while the surrounding shop keeps your theme. Card previews have stronger visibility, and loading/missing art has a status message. Reduced motion still allows loading progress. No Railway deployment is required; backend/payment behavior is unchanged.

## Verification limits

See `VALIDATION_0_65.txt` for the checks performed. This kit has not been compiled using Windows MSVC or Apple Xcode here, and the visual changes have not been tested in-world. No live signing, notarization or GitHub workflow execution was performed. A successful cloud build and Mac runtime test are still required.

Official references:

- https://docs.github.com/en/desktop/adding-and-cloning-repositories/adding-a-repository-from-your-local-computer-to-github-desktop
- https://github.com/actions/runner-images
- https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution

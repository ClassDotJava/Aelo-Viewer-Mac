# Build Aelo 0.83 for macOS

Builds one universal **Aelo Viewer.app** and DMG for Apple Silicon and Intel, including Moonveil and the current themes, chat directory, shape XML import, rigged shoe contact, Nearby zoom, the Snapshot/Photo Studio workspace, bulk mesh uploads, shop performance improvements and GUI spacing repairs. See [Camera and bulk mesh guide](CAMERA_PHOTO_AND_BULK_MESH_0_83.md) for the new workflows and runtime checks still needed. The [shop performance guide](SHOP_PERFORMANCE_0_83.md) explains the separate viewer and hosted storefront updates.

See [Roleplay and profile stickers](ROLEPLAY_AND_STICKERS_0_83.md) for the optional RP workspace, sticker packs and item-specific upload fees. The hosted shop needs its separate source update.

See the [Moonveil and Snapshot guide](MOONVEIL_AND_SNAPSHOT_0_83.md) for the new collection, flycam bindings, keep-list transparency and creator-store workflow.

See [Direct shop accounts and transparency](SHOP_CONNECTIONS_AND_TRANSPARENCY_0_83.md) for vendorless payment-service setup, OS-vault account linking, separate upload charges and empty-start transparency. The dedicated service avatar and backend must be configured separately; no viewer build was run for this source update.

See [Clean name-tag artwork](NAMETAG_ART_REPAIR_0_83.md) for the 17 repaired older sets and the single shop-database artwork import. The updated native fallback art is included here; existing current viewers can receive the in-world correction from the updated shop backend without a new build.

See [Website storefront and account fix](SHOP_WEBSITE_AND_ACCOUNT_FIX_0_83.md) for the restored website shop, visible Connect/Create flow and the chosen service avatar. This needs the matching website deployment and viewer source update; no build was run here.

See [Incremental builds](INCREMENTAL_BUILDS_0_83.md) to reuse local compiler output and the new Xcode compilation cache between GitHub runs. The first run still compiles from scratch; native cache performance has not been measured here.

## GitHub from Windows

1. Run `PREPARE_MAC_REPOSITORY.cmd` to create a clean sibling folder, `Aurexa-Mac-Build-Repository`. If it exists, choose a new destination:

   ```powershell
   py -3 PREPARE_MAC_REPOSITORY.py --destination "C:\Users\ethan\Desktop\Aurexa-Mac-083-GitHub"
   ```

2. In **GitHub Desktop > File > Add local repository**, select the generated folder and choose **create a repository here** if prompted. Commit and publish. For an existing repository, copy the generated folder's contents into your local clone, including `.github`, `.gitattributes` and `source`, then commit and push. The export excludes Windows builds, backups, distribution outputs and the shop backend.
3. Confirm `build_macos.py`, `source-lock.json`, `source/`, `tests/` and `.github/workflows/build-macos.yml` are at the repository root. Commit the workflow on the default branch so **Run workflow** appears.
4. Open **Actions > Build Aurexa for macOS > Run workflow**. Choose **macos-15-intel**, **2** jobs, mode **build**, rebuild **incremental**, and leave **compiler_cache** enabled. The Intel runner has more RAM; its output still contains both architectures. Use **1** job for memory failures. **configure-only** checks dependency downloads and Xcode configuration without compiling; choose **build** afterward to create the app. Choose rebuild **repair** when a full clean is needed.
5. The workflow validates the current source files and patches against `source-lock.json`, checks Xcode and disk space, runs orchestration tests, then builds. It needs no signing secrets for the test build. The build requires at least 20 GB of free disk space. Aim for 40 GB.
6. After success, download **Aurexa-macOS-test-build** from Artifacts. Extract it to find the DMG, matching source ZIP, `BUILD_REPORT.json` and `SHA256SUMS.txt`. **Aurexa-macOS-build-log** is uploaded even after a failed compile. Artifacts are kept for seven days.

The workflow runs manually; pushing does not start a build. Private repository builds use your GitHub Actions allowance. See [GitHub runner specifications](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) and the [runner software lists](https://github.com/actions/runner-images).

## Build directly on a Mac

Install full Xcode 26.3 or newer, complete its first-launch setup, and install Python 3.12 (3.11+ is supported). In Terminal inside the kit:

```bash
python3 build_macos.py --validate-kit
bash BUILD_MACOS.command --check-only
bash BUILD_MACOS.command --incremental --jobs 2
```

For a specific Xcode add `--xcode /Applications/Xcode_26.3.app`. Discovery chooses the oldest installed supported full Xcode, matching the pinned viewer's toolchain. An explicit `DEVELOPER_DIR` is respected; unset an obsolete override if necessary. Dependencies stay in `build-work-macos/`; finished packages go into `dist/`.

For future updates, bring the new kit's files, `source/` and `source-lock.json` into the same build folder, keep `build-work-macos/`, then run the incremental build command again. This picks up updated viewer code and generates a matching DMG.

Open the DMG, drag **Aelo Viewer.app** into Applications, eject it and launch the installed app. `BUILD_REPORT.json` records the actual minimum macOS derived from the SDK and native binaries; check it before promising support for older macOS.

## Public signing

The default workflow creates an **ad-hoc signed test build**, which Gatekeeper may block. For public distribution, build/sign on a Mac with your **Developer ID Application** identity and an existing `notarytool` keychain profile:

```bash
bash BUILD_MACOS.command --jobs 2 \
  --sign-identity "Developer ID Application: YOUR NAME (TEAMID)" \
  --notary-profile "aurexa-notary"
```

To sign/package a completed build from this exact source snapshot, use `--package-only` with those signing options. Older 0.83 snapshots and changed source are rejected. Keep credentials outside the repository. See [Apple's notarization instructions](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution).

## Troubleshooting

- **Workflow missing:** check the default branch and root `.github/workflows` location. Upload the extracted contents, not the ZIP or its enclosing folder.
- **Source/patch mismatch:** publish a fresh export. Keep `.gitattributes`; patch checksums depend on exact bytes.
- **Xcode missing:** inspect the runner software list or use a Mac with full Xcode 26.3+. Command Line Tools alone are insufficient.
- **Resources:** use a runner with at least 20 GB free; reduce jobs to 1 for memory failures. Preflight reports disk issues before compiling.
- **Build fails:** download the log artifact and provide the first compiler/configuration error with surrounding lines.
- **Repeated compilation:** keep the local `build-work-macos/` directory. On GitHub, enable **compiler_cache**; new hosted jobs start without the previous build directory. Cache hits reuse matching compilation inputs, while linking and packaging still run. See [incremental build details](INCREMENTAL_BUILDS_0_83.md).
- **Package-only rejects:** perform the full build using the current kit first.

## Checks performed here

The complete patch chain and latest overlay passed on a fresh pinned upstream checkout on Windows, without CMake, compilation or linking. Portable tests cover current-source packaging, failure stamps, bundle validation and signing/notarization orchestration using fake Apple tools. Unix symlink checks run on the Mac workflow.

The previous Mac source completed a native compile and DMG packaging. This kit includes the same build and packaging fixes with newer viewer source. Build this revision and test launch, login, Edit Studio, chat, themes, voice and embedded media on Intel and Apple Silicon before wider distribution.

The HUD, sticker studio, Creator mesh tab, voice scaling, premium login scenes and optional setup tour are included in the current overlay. See [implementation and runtime checklist](VIEWER_REDESIGN_IMPLEMENTATION_0_83.md). The workflow checks their portable policy/UI fixtures before building.

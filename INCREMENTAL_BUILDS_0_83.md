# Incremental viewer builds

For routine edits, keep your existing `build-work/` (Windows) or `build-work-macos/` (Mac). The compiler can reuse its earlier output and rebuild changed files and the files that depend on them. Linking and packaging may still run. A shared header or precompiled-header change can legitimately affect much of the viewer.

## Windows

Double-click **BUILD_AELO_INCREMENTAL.cmd**, or run:

```powershell
.\BUILD_AELO.cmd --incremental
```

For an installer and matching source archive after the incremental build:

```powershell
.\BUILD_INSTALLER.cmd --incremental
```

The launchers now pass options through to Python. Incremental mode lets MSBuild track header dependencies instead of forcing a clean merely because a tracked header changed. A missing, invalid or interrupted-clean build stamp still requires one clean build. An attempt that reached compilation can resume after a compiler failure, while remaining marked incomplete until compilation succeeds.

The original launcher keeps its conservative header-change repair behavior. For an explicit full repair:

```powershell
.\BUILD_AELO.cmd --clean-rebuild
```

Do not delete the working build folder between routine builds or choose a new working directory each time. Downloaded dependencies and compiler output live there. Source ZIPs and installers do not contain that local compilation history.

### If the build reports a locked compiler PDB

`C1041` for `secondlife-bin.dir/Release/vc143.pdb`, sometimes followed by
`D8050`, can mean a compiler from an earlier attempt still owns the symbol file.
The launcher now checks for those compilers before preparing source, and prevents
two launchers from using the same folder or checkout. Its `.aelo-build.lock` and
`.aelo-launcher.lock` files can remain after exit: only the OS leases matter, so
do not delete these files to unlock a running build.

Let an active build finish. If the earlier build has exited, inspect the PID in
the message and close only the verified abandoned build process. The launcher
does not terminate processes automatically. Retry **BUILD_AELO_INCREMENTAL.cmd**
after the lock is released; preserve the PDB, objects and downloaded dependencies.
The latest failure log is retained, and the next accepted build archives it.

MSVC also receives explicit `/FS` to serialize compiler PDB writes; this does not
replace the check for an abandoned process. See
[Microsoft's /FS documentation](https://learn.microsoft.com/en-us/cpp/build/reference/fs-force-synchronous-pdb-writes?view=msvc-170).

## Mac on GitHub Actions

Push the updated build scripts, tests and `.github/workflows/build-macos.yml` from your Mac repository. Under **Actions > Build Aurexa for macOS > Run workflow**, choose:

- **mode:** `build`
- **rebuild:** `incremental`
- **compiler_cache:** enabled

GitHub creates a fresh hosted VM for each job, so a previous run's build folder does not automatically survive. The workflow now restores and saves Xcode's native compilation cache, with separate namespaces for runner architecture, Xcode/SDK and pinned dependencies. Xcode checks compilation inputs before reusing a result. See [GitHub hosted runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) and [Apple's Xcode 26 compilation-cache release notes](https://developer.apple.com/documentation/xcode-release-notes/xcode-26-release-notes).

The first run is cold. Later runs can reuse cached compilation results, including work saved after a compiler failure. A `CompileC` entry in the log can still represent a cache hit; Xcode cache diagnostic remarks are enabled. Source preparation, configuration, linking, validation and packaging still run. A new toolchain, changed compiler inputs, unavailable cache or cache eviction can make a run slower.

Only `build-work-macos/compiler-cache` is cached. Source trees, Python environments, finished apps and signing data are excluded. Cache restore/save failures do not fail an otherwise valid build; empty caches and caches larger than 4 GiB are not saved. GitHub controls cache storage and eviction. Choose `repair` for a clean repair; disable **compiler_cache** too if investigating suspected cached compiler output.

## Build directly on a Mac

```bash
bash BUILD_MACOS.command --incremental --jobs 2
```

To also enable the Xcode 26 native compiler cache locally:

```bash
bash BUILD_MACOS.command --incremental --jobs 2 \
  --compiler-cache-dir "$PWD/build-work-macos/compiler-cache"
```

For a full repair, replace `--incremental` with `--clean-rebuild`. They are mutually exclusive. The current-source and completed-build requirements for `--package-only` remain in place.

## Validation

Portable tests exercise dependency-build selection, failed-compile retries, interrupted cleans, incomplete-package rejection, cache configuration, toolchain cache keys and workflow cache isolation using mocked build tools. No viewer compile, link, installer build or GitHub Actions run was performed for this update. Cache performance still needs measurement on a real Mac run.

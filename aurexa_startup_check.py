"""Aurexa startup diagnostic. Standard-library only; no uploads or settings reset."""
from pathlib import Path
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import uuid
import zipfile

ROOT = Path(__file__).resolve().parent
TEXT_EXTENSIONS = {'.cpp', '.h', '.xml', '.json', '.py', '.txt', '.cmake', '.md'}


def digest(path, data):
    if Path(path).suffix.lower() in TEXT_EXTENSIONS:
        data = data.replace(b'\r\n', b'\n')
    return hashlib.sha256(data).hexdigest()


def locate_runtime(root):
    start = root / 'START_AUREXA.cmd'
    if not start.is_file():
        raise RuntimeError('Copy all diagnostic files beside START_AUREXA.cmd in your existing Aurexa folder first.')
    text = start.read_text(encoding='utf-8-sig', errors='replace')
    directory = re.search(r'^\s*cd\s+/d\s+"([^"\r\n]+)"', text, re.I | re.M)
    executable = re.search(r'^\s*"([^"\r\n]*secondlife-bin\.exe)"\s+--channel\b', text, re.I | re.M)
    if not directory or not executable:
        raise RuntimeError('START_AUREXA.cmd has an unfamiliar format. It has not been changed.')
    cwd, exe = Path(directory.group(1)), Path(executable.group(1))
    if not cwd.is_dir() or not exe.is_file():
        raise RuntimeError('The viewer executable or source directory in START_AUREXA.cmd is missing.')
    return cwd, exe


def source_report(cwd, manifest):
    source = cwd.parent.parent  # viewer/indra/newview -> viewer
    scores = []
    lines = ['SOURCE CHECK (normalizes Windows text line endings):']
    for version, expected in manifest.items():
        problems = []
        for relative, checksum in expected.items():
            path = source / relative
            if not path.is_file():
                problems.append('Missing: ' + relative)
            elif digest(relative, path.read_bytes()) != checksum:
                problems.append('Different: ' + relative)
        scores.append((len(problems), version, problems))
        lines.append(f'  {version}: {len(expected) - len(problems)}/{len(expected)} files match')
    count, version, problems = min(scores)
    lines.append('Closest source checkpoint: ' + version + (' (exact)' if count == 0 else ' (not exact)'))
    lines += problems[:30]
    lines.append('Source matches do not prove which source built the executable.')
    return '\n'.join(lines)


def powershell(script, timeout=30):
    executable = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    return subprocess.run([str(executable), '-NoLogo', '-NoProfile', '-NonInteractive', '-Command',
                           '[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new(); ' + script],
                          capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)


def ensure_viewer_closed():
    # Query all processes: Get-Process -Name reports an error when no match
    # exists. No viewer is the normal success case, so exit explicitly.
    script = r"""
try {
    $processes = @(Get-Process -ErrorAction Stop)
    $viewers = @($processes | Where-Object { $_.ProcessName -eq 'secondlife-bin' })
    if ($viewers.Count -gt 0) { exit 11 }
    exit 0
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 12
}
"""
    try:
        result = powershell(script)
    except subprocess.TimeoutExpired as error:
        raise RuntimeError('Could not check running viewers: PowerShell timed out after 30 seconds.') from error
    except OSError as error:
        raise RuntimeError('Could not start PowerShell to check running viewers: ' + str(error)) from error
    if result.returncode == 11:
        raise RuntimeError('Close all Second Life/Aurexa viewer windows, then run this check again.')
    if result.returncode != 0:
        details = '\n'.join(part.strip() for part in (result.stderr, result.stdout) if part and part.strip())
        if not details:
            details = 'PowerShell returned no error text. Send this entire message in our chat.'
        raise RuntimeError(f'Could not check running viewers (PowerShell exit code {result.returncode}):\n' + details[-2000:])


def copy_log(logs, destination):
    current = logs / 'SecondLife.log'
    if current.is_file():
        shutil.copy2(current, destination)


def crash_events():
    # Read-only query. WER exclusions may mean Windows recorded no matching event.
    script = r"""
$ErrorActionPreference = 'Stop'
try {
    $events = Get-WinEvent -FilterHashtable @{LogName='Application'; Id=1000,1001; StartTime=(Get-Date).AddHours(-2)} -MaxEvents 200 -ErrorAction SilentlyContinue
    $matches = @($events | Where-Object { $_.Message -match 'secondlife-bin\.exe' } | Select-Object -First 6)
    if ($matches.Count -eq 0) { 'No recent Windows crash event for secondlife-bin.exe was available.' }
    foreach ($event in $matches) {
        'Time: ' + $event.TimeCreated.ToString('o')
        'Event ID: ' + $event.Id
        $event.Message
        ''
    }
} catch { 'Windows event query unavailable: ' + $_.Exception.Message }
"""
    try:
        result = powershell(script)
        return result.stdout.strip() or ('Event query returned no details. ' + result.stderr[-1000:])
    except (OSError, subprocess.TimeoutExpired) as error:
        return 'Event query unavailable: ' + str(error)


def launch_command(exe, profile):
    # A new settings filename isolates global viewer preferences. --set is
    # session-only; it prevents an automatic login while testing startup.
    return [str(exe), '--channel', 'Aurexa Alpha', '--settings', profile, '--set', 'AutoLogin', 'FALSE']


def main():
    if os.name != 'nt':
        raise RuntimeError('Run this diagnostic on the Windows computer where Aurexa crashes.')
    cwd, exe = locate_runtime(ROOT)
    ensure_viewer_closed()
    manifest = json.loads((ROOT / 'aurexa_startup_hashes.json').read_text(encoding='utf-8'))
    stamp = dt.datetime.now().strftime('%Y%m%d_%H%M%S') + '_' + uuid.uuid4().hex[:6]
    tracing = '--trace' in sys.argv[1:]
    output = ROOT / (('AUREXA_CRASH_TRACE_' if tracing else 'AUREXA_STARTUP_REPORT_') + stamp)
    output.mkdir()
    logs = Path(os.environ['APPDATA']) / 'SecondLife/logs'
    copy_log(logs, output / 'before_test_SecondLife.log')
    profile = 'settings_aurexa_startup_test_' + stamp + '.xml'
    lines = ['AUREXA STARTUP DIAGNOSTIC 1.2', 'Time: ' + dt.datetime.now().isoformat(),
             'Executable: ' + str(exe), 'Working directory: ' + str(cwd),
             'Executable modified: ' + dt.datetime.fromtimestamp(exe.stat().st_mtime).isoformat(),
             'Test settings: ' + profile,
             'Original settings_aurexa_alpha.xml is not reset or used for this launch.',
             'Skins, cache and account data are still shared with the existing viewer.', '',
             source_report(cwd, manifest), '']
    print('\nOpening Aurexa with a separate settings file. No rebuild is needed.')
    print('If the login screen opens, close it WITHOUT logging in so this check can finish.')
    print('Your normal launcher and settings are unchanged.\n', flush=True)
    if tracing:
        print('Crash tracing is enabled. Leave this window open until the report finishes.', flush=True)
    try:
        with (output / 'process_output.txt').open('w', encoding='utf-8') as console:
            if tracing:
                from aurexa_stack_trace import WindowsTracer
                with (output / 'crash_stack.txt').open('w', encoding='utf-8') as stack:
                    tracer = WindowsTracer(exe, stack)
                    code = tracer.run(launch_command(exe, profile), cwd, console)
            else:
                process = subprocess.Popen(launch_command(exe, profile), cwd=cwd, stdout=console, stderr=subprocess.STDOUT)
                code = process.wait()
        lines += [f'Exit code: {code} / 0x{code & 0xffffffff:08X}',
                  'An exit code alone does not establish the root cause.']
    except Exception as error:
        lines += ['Diagnostic could not complete: ' + str(error)]
        print('Diagnostic could not complete: ' + str(error), flush=True)
    finally:
        copy_log(logs, output / 'after_test_SecondLife.log')
        lines += ['', 'RECENT WINDOWS CRASH EVENTS:', crash_events()]
        (output / 'report.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
        archive = output.with_suffix('.zip')
        with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as zipped:
            for file in sorted(output.iterdir()):
                if file.is_file():
                    zipped.write(file, file.name)
        print('\nSend this report ZIP in our chat, and say whether the login screen appeared:')
        print(archive, flush=True)
        os.startfile(ROOT)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print('\nCheck stopped: ' + str(error), file=sys.stderr)
        sys.exit(1)

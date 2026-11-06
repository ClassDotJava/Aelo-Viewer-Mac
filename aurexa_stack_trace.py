"""Read-only x64 Windows crash tracing for the viewer launched by this check.

Uses Windows debug events and DbgHelp. No DLL injection, registry changes,
memory dumps, symbol downloads, settings replacement or automatic uploads.
"""
import bisect
from collections import deque
import ctypes as C
import os
from pathlib import Path
import re
import struct
import subprocess

DWORD, WORD, QWORD = C.c_uint32, C.c_uint16, C.c_uint64
BOOL, PTR = C.c_int32, C.c_void_p


class ExceptionRecord(C.Structure):
    _fields_ = [('code', DWORD), ('flags', DWORD), ('record', PTR),
                ('address', PTR), ('count', DWORD), ('parameters', QWORD * 15)]


class ExceptionInfo(C.Structure):
    _fields_ = [('record', ExceptionRecord), ('first_chance', DWORD)]


class CreateProcessInfo(C.Structure):
    _fields_ = [('file', PTR), ('process', PTR), ('thread', PTR), ('base', PTR),
                ('debug_offset', DWORD), ('debug_size', DWORD), ('tls', PTR),
                ('start', PTR), ('image_name', PTR), ('unicode', WORD)]


class LoadDllInfo(C.Structure):
    _fields_ = [('file', PTR), ('base', PTR), ('debug_offset', DWORD),
                ('debug_size', DWORD), ('image_name', PTR), ('unicode', WORD)]


class EventData(C.Union):
    _fields_ = [('exception', ExceptionInfo), ('created', CreateProcessInfo),
                ('loaded', LoadDllInfo), ('exit_code', DWORD)]


class DebugEvent(C.Structure):
    _fields_ = [('kind', DWORD), ('pid', DWORD), ('tid', DWORD), ('data', EventData)]


class Context64(C.Structure):
    _fields_ = ([('home', QWORD * 6), ('flags', DWORD), ('mxcsr', DWORD),
                 ('segments', WORD * 6), ('eflags', DWORD), ('debug', QWORD * 6)] +
                [(name, QWORD) for name in ('rax', 'rcx', 'rdx', 'rbx', 'rsp', 'rbp',
                 'rsi', 'rdi', 'r8', 'r9', 'r10', 'r11', 'r12', 'r13', 'r14', 'r15', 'rip')] +
                [('floating', C.c_byte * 512), ('vectors', C.c_byte * 416),
                 ('vector_control', QWORD), ('debug_control', QWORD), ('branches', QWORD * 4)])


class Address64(C.Structure):
    _fields_ = [('offset', QWORD), ('segment', WORD), ('mode', DWORD)]


class KdHelp64(C.Structure):
    _fields_ = [('thread', QWORD), ('callback_stack', DWORD), ('callback_bstore', DWORD),
                ('next_callback', DWORD), ('frame_pointer', DWORD),
                ('ki_call', QWORD), ('ke_callback', QWORD), ('system_start', QWORD),
                ('ki_exception', QWORD), ('stack_base', QWORD), ('stack_limit', QWORD),
                ('build', DWORD), ('retpoline_count', DWORD), ('retpoline_table', QWORD),
                ('retpoline_offset', DWORD), ('retpoline_size', DWORD), ('reserved', QWORD * 2)]


class StackFrame64(C.Structure):
    _fields_ = [('pc', Address64), ('return_address', Address64), ('frame', Address64),
                ('stack', Address64), ('bstore', Address64), ('function', PTR),
                ('params', QWORD * 4), ('far', BOOL), ('virtual', BOOL),
                ('reserved', QWORD * 3), ('kdhelp', KdHelp64)]


class SymbolInfo(C.Structure):
    _fields_ = [('size', DWORD), ('type_index', DWORD), ('reserved', QWORD * 2),
                ('index', DWORD), ('symbol_size', DWORD), ('module_base', QWORD),
                ('flags', DWORD), ('value', QWORD), ('address', QWORD),
                ('register', DWORD), ('scope', DWORD), ('tag', DWORD),
                ('name_length', DWORD), ('name_max', DWORD), ('name', C.c_char * 1)]


class SourceLine(C.Structure):
    _fields_ = [('size', DWORD), ('key', PTR), ('number', DWORD),
                ('filename', C.c_char_p), ('address', QWORD)]


def validate_layouts():
    expected = {ExceptionRecord: 152, ExceptionInfo: 160, CreateProcessInfo: 72,
                LoadDllInfo: 40, DebugEvent: 176, Context64: 1232, Address64: 16,
                KdHelp64: 112, StackFrame64: 264, SymbolInfo: 88, SourceLine: 40}
    if C.sizeof(PTR) != 8:
        raise RuntimeError('This check needs 64-bit Python. Use the supplied TRACE_AUREXA_CRASH.cmd.')
    for kind, size in expected.items():
        if C.sizeof(kind) != size:
            raise RuntimeError(f'Unsupported Windows structure layout: {kind.__name__}')
    assert Context64.rip.offset == 248 and Context64.rsp.offset == 152
    assert DebugEvent.data.offset == 16 and SymbolInfo.name.offset == 84


def aligned_context():
    storage = C.create_string_buffer(C.sizeof(Context64) + 15)
    address = (C.addressof(storage) + 15) & ~15
    return storage, Context64.from_address(address)


def api(dll, name, result, *arguments):
    function = getattr(dll, name)
    function.restype, function.argtypes = result, list(arguments)
    return function


def is_x64_executable(path):
    with Path(path).open('rb') as source:
        if source.read(2) != b'MZ':
            return False
        source.seek(0x3c)
        offset = struct.unpack('<I', source.read(4))[0]
        source.seek(offset)
        return source.read(6) == b'PE\x00\x00\x64\x86'


class MapSymbols:
    """Fallback: nearest LINK /MAP public symbol; not a confirmed function range."""
    def __init__(self, exe):
        self.entries, self.addresses = [], []
        self.note = 'No local LINK map found.'
        self.preferred_base = None
        for path in (exe.with_suffix('.MAP'), exe.parent.parent / 'secondlife-bin.MAP'):
            if not path.is_file():
                continue
            with path.open(encoding='utf-8', errors='replace') as source:
                for line in source:
                    base = re.search(r'Preferred load address is\s+([0-9a-fA-F]+)', line)
                    if base:
                        self.preferred_base = int(base.group(1), 16)
                    match = re.match(r'\s*[0-9a-fA-F]{4}:[0-9a-fA-F]+\s+(\S+)\s+([0-9a-fA-F]{8,16})\s+(.*)', line)
                    if match:
                        self.entries.append((int(match.group(2), 16), match.group(1), match.group(3).strip()))
            self.entries.sort()
            self.addresses = [entry[0] for entry in self.entries]
            self.note = f'LINK map: {path}; {len(self.entries)} public symbols; modified {path.stat().st_mtime}'
            break

    def describe(self, rva):
        if self.preferred_base is None:
            return ''
        address = self.preferred_base + rva
        index = bisect.bisect_right(self.addresses, address) - 1
        if index < 0:
            return ''
        start, name, owner = self.entries[index]
        return f' [nearest MAP public: {name}+0x{address-start:x} ({owner}); map match not verified]'


class WindowsTracer:
    def __init__(self, exe, report):
        validate_layouts()
        if os.name != 'nt' or not is_x64_executable(exe):
            raise RuntimeError('Crash tracing requires Windows and the x64 Aurexa executable.')
        system = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32'
        self.kernel = C.WinDLL(str(system / 'kernel32.dll'), use_last_error=True)
        self.dbg = C.WinDLL(str(system / 'dbghelp.dll'), use_last_error=True)
        self.exe, self.report = exe, report
        self.symbols_ready, self.image_base = False, 0
        self.maps = MapSymbols(exe)
        self.recent = deque(maxlen=8)
        self.first_chance_count = 0
        self.fatal_count = 0
        self.initial_breakpoint_seen = False
        api(self.kernel, 'WaitForDebugEvent', BOOL, C.POINTER(DebugEvent), DWORD)
        api(self.kernel, 'ContinueDebugEvent', BOOL, DWORD, DWORD, DWORD)
        api(self.kernel, 'DebugSetProcessKillOnExit', BOOL, BOOL)
        api(self.kernel, 'DebugActiveProcessStop', BOOL, DWORD)
        api(self.kernel, 'OpenThread', PTR, DWORD, BOOL, DWORD)
        api(self.kernel, 'CloseHandle', BOOL, PTR)
        api(self.kernel, 'GetThreadContext', BOOL, PTR, C.POINTER(Context64))
        # K32 name is exported directly by kernel32 on supported Windows builds.
        api(self.kernel, 'K32GetModuleFileNameExW', DWORD, PTR, PTR, C.c_wchar_p, DWORD)
        api(self.dbg, 'SymSetOptions', DWORD, DWORD)
        api(self.dbg, 'SymInitializeW', BOOL, PTR, C.c_wchar_p, BOOL)
        api(self.dbg, 'SymCleanup', BOOL, PTR)
        api(self.dbg, 'SymRefreshModuleList', BOOL, PTR)
        api(self.dbg, 'SymGetModuleBase64', QWORD, PTR, QWORD)
        api(self.dbg, 'SymFunctionTableAccess64', PTR, PTR, QWORD)
        api(self.dbg, 'SymFromAddr', BOOL, PTR, QWORD, C.POINTER(QWORD), C.POINTER(SymbolInfo))
        api(self.dbg, 'SymGetLineFromAddr64', BOOL, PTR, QWORD, C.POINTER(DWORD), C.POINTER(SourceLine))
        api(self.dbg, 'StackWalk64', BOOL, DWORD, PTR, PTR, C.POINTER(StackFrame64),
            PTR, PTR, PTR, PTR, PTR)

    def write(self, text):
        self.report.write(text + '\n')
        self.report.flush()

    def initialize_symbols(self, process):
        if self.symbols_ready:
            self.dbg.SymRefreshModuleList(process)
            return
        # UNDNAME, DEFERRED_LOADS, LOAD_LINES, FAIL_CRITICAL_ERRORS, NO_PROMPTS,
        # IGNORE_NT_SYMPATH and DISABLE_SYMSRV_AUTODETECT: local symbols only.
        self.dbg.SymSetOptions(0x2 | 0x4 | 0x10 | 0x200 | 0x80000 | 0x1000 | 0x02000000)
        search = str(self.exe.parent) + ';' + str(self.exe.parent.parent)
        if not self.dbg.SymInitializeW(process, search, True):
            raise C.WinError(C.get_last_error())
        self.symbols_ready = True

    def describe_address(self, process, address):
        base = self.dbg.SymGetModuleBase64(process, address)
        name = C.create_unicode_buffer(32768)
        module = '?'
        if base and self.kernel.K32GetModuleFileNameExW(process, base, name, len(name)):
            module = Path(name.value).name
        text = f'0x{address:016x} {module}+0x{address-base:x}' if base else f'0x{address:016x}'
        buffer = C.create_string_buffer(C.sizeof(SymbolInfo) + 2048)
        symbol = SymbolInfo.from_buffer(buffer)
        symbol.size, symbol.name_max = C.sizeof(SymbolInfo), 2048
        displacement = QWORD()
        if self.dbg.SymFromAddr(process, address, C.byref(displacement), C.byref(symbol)):
            symbol_name = C.string_at(C.addressof(buffer) + SymbolInfo.name.offset,
                                      min(symbol.name_length, 2047)).decode('utf-8', errors='replace')
            text += f' {symbol_name}+0x{displacement.value:x}'
        elif base and base == self.image_base:
            text += self.maps.describe(address - base)
        line, line_offset = SourceLine(), DWORD()
        line.size = C.sizeof(SourceLine)
        if self.dbg.SymGetLineFromAddr64(process, address, C.byref(line_offset), C.byref(line)):
            if line.filename:
                text += f' [{line.filename.decode("utf-8", errors="replace")}:{line.number}]'
        return text

    def capture_stack(self, process, tid):
        self.initialize_symbols(process)
        thread = self.kernel.OpenThread(0x0048, False, tid)  # GET_CONTEXT | QUERY_INFORMATION
        if not thread:
            raise C.WinError(C.get_last_error())
        try:
            storage, context = aligned_context()
            context.flags = 0x0010000B  # CONTEXT_FULL, AMD64
            if not self.kernel.GetThreadContext(thread, C.byref(context)):
                raise C.WinError(C.get_last_error())
            frame = StackFrame64()
            for address, value in ((frame.pc, context.rip), (frame.stack, context.rsp), (frame.frame, context.rbp)):
                address.offset, address.mode = value, 3  # AddrModeFlat
            lines = ['  exception IP: ' + self.describe_address(process, context.rip)]
            seen = set()
            for index in range(80):
                if not self.dbg.StackWalk64(0x8664, process, thread, C.byref(frame), C.byref(context), None,
                        C.cast(self.dbg.SymFunctionTableAccess64, PTR), C.cast(self.dbg.SymGetModuleBase64, PTR), None):
                    lines.append('  End of available stack (unwind stopped).')
                    break
                key = (frame.pc.offset, frame.stack.offset)
                if not frame.pc.offset or key in seen:
                    break
                seen.add(key)
                lines.append(f'  #{index:02d} ' + self.describe_address(process, frame.pc.offset))
            return '\n'.join(lines)
        finally:
            self.kernel.CloseHandle(thread)

    def exception(self, process, event):
        info = event.data.exception
        record = info.record
        # Handle only the initial loader breakpoint; let application exception
        # handlers see every other exception, and let fatal errors terminate.
        if record.code == 0x80000003 and info.first_chance and not self.initial_breakpoint_seen:
            self.initial_breakpoint_seen = True
            return 0x00010002
        fatal = not info.first_chance or record.code in (0xC0000409, 0xC0000602)
        interesting = record.code in (0xE06D7363, 0xC0000005, 0xC00000FD)
        if fatal or (interesting and self.first_chance_count < 64):
            title = (f'Exception 0x{record.code:08X}, first_chance={info.first_chance}, '
                     f'thread={event.tid}, address=0x{record.address or 0:x}')
            if record.code in (0xC0000409, 0xC0000602) and record.count:
                title += f', fast-fail subcode={record.parameters[0]}'
            try:
                trace = title + '\n' + self.capture_stack(process, event.tid)
            except Exception as error:
                trace = title + '\nStack unavailable: ' + str(error)
            if fatal:
                self.fatal_count += 1
                if self.recent:
                    self.write('\nRECENT FIRST-CHANCE EXCEPTIONS (may be handled normally):\n' + '\n\n'.join(self.recent))
                    self.recent.clear()
                self.write('\nFATAL EXCEPTION:\n' + trace)
                print('Captured the crash stack. Finishing the report...', flush=True)
            else:
                self.first_chance_count += 1
                self.recent.append(trace)
        return 0x80010001  # DBG_EXCEPTION_NOT_HANDLED

    def run(self, command, cwd, console):
        self.write('AUREXA X64 CRASH TRACE 1.0\n' + self.maps.note)
        self.write('Local PDB files: ' + ', '.join(p.name for p in self.exe.parent.glob('*.pdb')))
        self.write('No memory dumps or variable contents are saved. No symbol server is used.')
        # Only this newly launched viewer is debugged, not browser/media children
        # and not any existing process. Keep the launch and event loop on one thread.
        process = subprocess.Popen(command, cwd=cwd, stdout=console, stderr=subprocess.STDOUT,
                                   creationflags=0x00000002)
        handle = int(process._handle)
        attached = True
        try:
            if not self.kernel.DebugSetProcessKillOnExit(False):
                raise C.WinError(C.get_last_error())
            while True:
                event = DebugEvent()
                if not self.kernel.WaitForDebugEvent(C.byref(event), 1000):
                    error = C.get_last_error()
                    if error == 121:  # ERROR_SEM_TIMEOUT
                        continue
                    raise C.WinError(error)
                status = 0x00010002
                # Even if trace capture fails or is interrupted, release the
                # current debug event before detaching in the outer finally.
                if event.kind == 1:
                    status = 0x80010001
                try:
                    if event.kind == 3:
                        self.image_base = event.data.created.base or 0
                        if event.data.created.file:
                            self.kernel.CloseHandle(event.data.created.file)
                    elif event.kind == 6 and event.data.loaded.file:
                        self.kernel.CloseHandle(event.data.loaded.file)
                    elif event.kind == 1:
                        status = self.exception(handle, event)
                    elif event.kind == 5:
                        self.write(f'Process exit: 0x{event.data.exit_code:08X}; fatal events captured: {self.fatal_count}')
                finally:
                    if not self.kernel.ContinueDebugEvent(event.pid, event.tid, status):
                        raise C.WinError(C.get_last_error())
                if event.kind == 5:
                    attached = False
                    return process.wait(timeout=10)
        finally:
            if self.symbols_ready:
                self.dbg.SymCleanup(handle)
            if attached:
                if self.kernel.DebugActiveProcessStop(process.pid):
                    self.write('Debugger detached. If the viewer is still open, close it manually.')
                else:
                    self.write(f'Debugger detach returned Windows error {C.get_last_error()}.')

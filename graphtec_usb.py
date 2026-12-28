"""Direct access to Graphtec cutters through the Windows driver usbprint.sys.

No printer queue and no administrator rights are used.
"""
import ctypes
import re
import time
from ctypes import wintypes as w

VENDOR = "vid_0b4d"
ETX = b"\x03"
IOCTL_GET_1284_ID = 0x220034
WAIT_OBJECT_0, WAIT_TIMEOUT, ERROR_IO_PENDING = 0, 258, 997
INVALID = ctypes.c_void_p(-1).value


class Guid(ctypes.Structure):
    _fields_ = [("a", w.DWORD), ("b", w.WORD), ("c", w.WORD), ("d", ctypes.c_ubyte * 8)]


# GUID_DEVINTERFACE_USBPRINT {28d78fad-5a12-11d1-ae5b-0000f803a8c2}
USBPRINT = Guid(0x28D78FAD, 0x5A12, 0x11D1,
                (ctypes.c_ubyte * 8)(0xAE, 0x5B, 0, 0, 0xF8, 0x03, 0xA8, 0xC2))


class Overlapped(ctypes.Structure):
    _fields_ = [("internal", ctypes.c_size_t), ("high", ctypes.c_size_t),
                ("offset", w.DWORD), ("offset_high", w.DWORD), ("event", w.HANDLE)]


k32 = ctypes.WinDLL("kernel32", use_last_error=True)
cfg = ctypes.WinDLL("cfgmgr32")
k32.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE]
k32.CreateFileW.restype = w.HANDLE
k32.CreateEventW.argtypes = [w.LPVOID, w.BOOL, w.BOOL, w.LPCWSTR]
k32.CreateEventW.restype = w.HANDLE
k32.CloseHandle.argtypes = [w.HANDLE]
k32.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
k32.WaitForSingleObject.restype = w.DWORD
k32.CancelIoEx.argtypes = [w.HANDLE, ctypes.POINTER(Overlapped)]
k32.GetOverlappedResult.argtypes = [w.HANDLE, ctypes.POINTER(Overlapped),
                                    ctypes.POINTER(w.DWORD), w.BOOL]
for _f in (k32.ReadFile, k32.WriteFile):
    _f.argtypes = [w.HANDLE, w.LPVOID, w.DWORD, w.LPVOID, ctypes.POINTER(Overlapped)]
k32.DeviceIoControl.argtypes = [w.HANDLE, w.DWORD, w.LPVOID, w.DWORD, w.LPVOID, w.DWORD,
                                w.LPVOID, ctypes.POINTER(Overlapped)]
cfg.CM_Get_Device_Interface_List_SizeW.argtypes = [
    ctypes.POINTER(w.ULONG), ctypes.POINTER(Guid), w.LPCWSTR, w.ULONG]
cfg.CM_Get_Device_Interface_ListW.argtypes = [
    ctypes.POINTER(Guid), w.LPCWSTR, w.LPWSTR, w.ULONG, w.ULONG]


def find():
    """Return the paths of all Graphtec devices that are running on usbprint."""
    size = w.ULONG()
    if cfg.CM_Get_Device_Interface_List_SizeW(ctypes.byref(size), ctypes.byref(USBPRINT), None, 0):
        return []
    buf = ctypes.create_unicode_buffer(size.value)
    if cfg.CM_Get_Device_Interface_ListW(ctypes.byref(USBPRINT), None, buf, size.value, 0):
        return []
    return [p for p in buf[:].split("\0") if VENDOR in p.lower()]


class Device:
    def __init__(self, path):
        # read/write access, shared, existing, overlapped
        self.handle = k32.CreateFileW(path, 0xC0000000, 3, None, 3, 0x40000000, None)
        if self.handle in (None, INVALID):
            raise ctypes.WinError(ctypes.get_last_error())

    def __enter__(self):
        return self

    def __exit__(self, *_):
        k32.CloseHandle(self.handle)

    def _io(self, start, timeout):
        """Run one overlapped operation; return the byte count, None on timeout."""
        event = k32.CreateEventW(None, True, False, None)
        over, count = Overlapped(event=event), w.DWORD()
        try:
            if not start(ctypes.byref(over)):
                err = ctypes.get_last_error()
                if err != ERROR_IO_PENDING:
                    raise ctypes.WinError(err)
            expired = k32.WaitForSingleObject(event, timeout) != WAIT_OBJECT_0
            if expired:
                k32.CancelIoEx(self.handle, ctypes.byref(over))
            # waits until the operation is really over, so the buffer stays valid
            done = k32.GetOverlappedResult(self.handle, ctypes.byref(over), ctypes.byref(count), True)
            if not done:
                if expired:
                    return None
                raise ctypes.WinError(ctypes.get_last_error())
            return count.value
        finally:
            k32.CloseHandle(event)

    def write(self, data, timeout=5000):
        buf = ctypes.create_string_buffer(data, len(data))
        return self._io(lambda o: k32.WriteFile(self.handle, buf, len(data), None, o), timeout)

    def read(self, timeout=2000, size=64):
        buf = ctypes.create_string_buffer(size)
        n = self._io(lambda o: k32.ReadFile(self.handle, buf, size, None, o), timeout)
        return None if n is None else buf.raw[:n]

    def ident(self, timeout=2000):
        """IEEE 1284 identification string: maker, model, language."""
        buf = ctypes.create_string_buffer(1024)
        n = self._io(lambda o: k32.DeviceIoControl(
            self.handle, IOCTL_GET_1284_ID, None, 0, buf, 1024, None, o), timeout)
        return "" if not n else buf.raw[2:n].decode("ascii", "replace").rstrip("\0")

    def status(self, timeout=2000):
        """b'0' ready, b'1' moving, b'2' nothing loaded; None if no answer."""
        if self.write(b"\x1b\x05", timeout) != 2:
            return None
        answer = self.read(timeout)
        return None if answer is None else answer.rstrip(ETX)


# --- devices that are plugged in but not running (for example "code 10") ---

cfg.CM_Get_Device_ID_List_SizeW.argtypes = [ctypes.POINTER(w.ULONG), w.LPCWSTR, w.ULONG]
cfg.CM_Get_Device_ID_ListW.argtypes = [w.LPCWSTR, w.LPWSTR, w.ULONG, w.ULONG]
cfg.CM_Locate_DevNodeW.argtypes = [ctypes.POINTER(w.DWORD), w.LPCWSTR, w.ULONG]
cfg.CM_Get_DevNode_Status.argtypes = [ctypes.POINTER(w.ULONG), ctypes.POINTER(w.ULONG),
                                      w.DWORD, w.ULONG]
cfg.CM_Get_DevNode_Registry_PropertyW.argtypes = [
    w.DWORD, w.ULONG, w.LPVOID, w.LPVOID, ctypes.POINTER(w.ULONG), w.ULONG]
# This text goes into an elevated command line, so only plain characters may pass.
SAFE_ID = re.compile(r"USB\\VID_0B4D&PID_[0-9A-F]{4}\\[0-9A-Za-z&._-]{1,100}", re.I)


def plugged():
    """Return [(instance id, problem code, driver service)] of present Graphtec devices."""
    size, flags = w.ULONG(), 0x101  # filter by enumerator, present only
    if cfg.CM_Get_Device_ID_List_SizeW(ctypes.byref(size), "USB", flags):
        return []
    buf = ctypes.create_unicode_buffer(size.value)
    if cfg.CM_Get_Device_ID_ListW("USB", buf, size.value, flags):
        return []
    found = []
    for name in buf[:].split("\0"):
        node, status, problem = w.DWORD(), w.ULONG(), w.ULONG()
        if VENDOR not in name.lower() or cfg.CM_Locate_DevNodeW(ctypes.byref(node), name, 0):
            continue
        cfg.CM_Get_DevNode_Status(ctypes.byref(status), ctypes.byref(problem), node, 0)
        text, length = ctypes.create_unicode_buffer(256), w.ULONG(512)
        cfg.CM_Get_DevNode_Registry_PropertyW(node, 5, None, text, ctypes.byref(length), 0)
        found.append((name, problem.value, text.value.lower()))
    return found


class ShellInfo(ctypes.Structure):
    _fields_ = [("size", w.DWORD), ("mask", w.ULONG), ("hwnd", w.HWND), ("verb", w.LPCWSTR),
                ("file", w.LPCWSTR), ("params", w.LPCWSTR), ("dir", w.LPCWSTR),
                ("show", ctypes.c_int), ("inst", w.HINSTANCE), ("idlist", w.LPVOID),
                ("cls", w.LPCWSTR), ("key", w.HKEY), ("hotkey", w.DWORD), ("icon", w.HANDLE),
                ("process", w.HANDLE)]


def repair_command(instance):
    """Return (program, parameters) that set the device up again."""
    if not SAFE_ID.fullmatch(instance):
        raise ValueError("unexpected device id: " + instance)
    buf = ctypes.create_unicode_buffer(260)
    k32.GetSystemWindowsDirectoryW(buf, 260)
    # a 32-bit cmd.exe finds the 64-bit pnputil only under Sysnative
    native, normal = (rf"{buf.value}\{d}\pnputil.exe" for d in ("Sysnative", "System32"))
    both = '({0} /remove-device "{1}" & {0} /scan-devices)'
    return (rf"{buf.value}\System32\cmd.exe",
            f'/d /s /c "if exist {native} {both.format(native, instance)} '
            f'else {both.format(normal, instance)}"')


def repair(instance, wait=20):
    """Set the device up again after a UAC prompt. False if the user declined."""
    program, params = repair_command(instance)
    info = ShellInfo(mask=0x40, verb="runas", file=program, params=params, show=0)
    info.size = ctypes.sizeof(info)
    shell = ctypes.WinDLL("shell32", use_last_error=True)
    if not shell.ShellExecuteExW(ctypes.byref(info)):
        err = ctypes.get_last_error()
        if err == 1223:
            return False
        raise ctypes.WinError(err)
    if info.process:
        k32.WaitForSingleObject(info.process, 60000)
        k32.CloseHandle(info.process)
    end = time.monotonic() + wait
    while time.monotonic() < end and not find():
        time.sleep(0.5)
    return True

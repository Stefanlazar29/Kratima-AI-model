#!/usr/bin/env python3
"""Diez în bara de activități (system tray), Windows, fără dependențe.

- Pictogramă lângă ceas (Shell_NotifyIcon prin ctypes, librărie standard).
- Clic pe pictogramă: deschide fereastra Diez (http://127.0.0.1:11435).
- Motorul (fereastra_kratima.py) pornește o dată și rămâne pornit pentru
  VS Code chiar dacă închizi fereastra din browser — închiderea = ascundere
  în tray, nu oprire. Ieșirea reală e din meniul pictogramei.
- Meniu clic-dreapta: Deschide Diez / Pornire cu Windows (pornit/oprit) /
  Ieșire (oprește și motorul pornit de tray).
- Pe alt sistem decât Windows: spune cinstit și deschide doar browserul
  dacă motorul răspunde deja.
"""
import os, subprocess, sys, urllib.request, webbrowser

AICI = os.path.dirname(os.path.abspath(__file__))
PORT = 11435
URL = f"http://127.0.0.1:{PORT}"
REG_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
NUME_RUN = "Diez"


def motorul_raspunde():
    try:
        with urllib.request.urlopen(URL + "/api/version", timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def porneste_motorul():
    """Pornește fereastra_kratima.py ascuns, dacă nu răspunde deja."""
    if motorul_raspunde():
        return None
    kw = {}
    if sys.platform == "win32":
        kw["creationflags"] = 0x08000000  # CREATE_NO_WINDOW
    return subprocess.Popen(
        [sys.executable, os.path.join(AICI, "fereastra_kratima.py")],
        cwd=AICI, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)


def pornire_cu_windows():
    if sys.platform != "win32":
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_RUN) as k:
            winreg.QueryValueEx(k, NUME_RUN)
            return True
    except OSError:
        return False


def seteaza_pornire_cu_windows(pornit):
    if sys.platform != "win32":
        return False
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, REG_RUN) as k:
        if pornit:
            comanda = f'"{sys.executable}" "{os.path.join(AICI, "diez_tray.py")}"'
            winreg.SetValueEx(k, NUME_RUN, 0, winreg.REG_SZ, comanda)
        else:
            try:
                winreg.DeleteValue(k, NUME_RUN)
            except OSError:
                pass
    return True


def ruleaza_tray():
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    shell32 = ctypes.windll.shell32
    kernel32 = ctypes.windll.kernel32

    WM_TRAY = 0x0400 + 1          # WM_USER + 1
    WM_LBUTTONUP = 0x0202
    WM_RBUTTONUP = 0x0205
    NIM_ADD, NIM_DELETE = 0, 2
    NIF_MESSAGE, NIF_ICON, NIF_TIP = 1, 2, 4
    ID_DESCHIDE, ID_PORNIRE, ID_IESIRE = 1001, 1002, 1003

    class NOTIFYICONDATA(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND),
                    ("uID", wintypes.UINT), ("uFlags", wintypes.UINT),
                    ("uCallbackMessage", wintypes.UINT),
                    ("hIcon", wintypes.HICON), ("szTip", ctypes.c_wchar * 128)]

    motor = porneste_motorul()

    LRESULT = ctypes.c_longlong
    WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT,
                                 wintypes.WPARAM, wintypes.LPARAM)

    class WNDCLASS(ctypes.Structure):
        _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", WNDPROC),
                    ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                    ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON),
                    ("hCursor", wintypes.HICON),
                    ("hbrBackground", wintypes.HBRUSH),
                    ("lpszMenuName", wintypes.LPCWSTR),
                    ("lpszClassName", wintypes.LPCWSTR)]

    def deschide():
        porneste_motorul()
        webbrowser.open(URL)

    def meniu(hwnd):
        hmenu = user32.CreatePopupMenu()
        user32.AppendMenuW(hmenu, 0, ID_DESCHIDE, "Deschide Diez")
        stare = 0x0008 if pornire_cu_windows() else 0  # MF_CHECKED
        user32.AppendMenuW(hmenu, stare, ID_PORNIRE, "Pornire cu Windows")
        user32.AppendMenuW(hmenu, 0x0800, 0, None)     # MF_SEPARATOR
        user32.AppendMenuW(hmenu, 0, ID_IESIRE, "Ieșire")
        pt = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        user32.SetForegroundWindow(hwnd)
        cmd = user32.TrackPopupMenu(hmenu, 0x0100 | 0x0002, pt.x, pt.y,
                                    0, hwnd, None)  # TPM_RETURNCMD|RIGHTBUTTON
        user32.DestroyMenu(hmenu)
        if cmd == ID_DESCHIDE:
            deschide()
        elif cmd == ID_PORNIRE:
            seteaza_pornire_cu_windows(not pornire_cu_windows())
        elif cmd == ID_IESIRE:
            user32.PostQuitMessage(0)

    def wndproc(hwnd, msg, wparam, lparam):
        if msg == WM_TRAY:
            if lparam == WM_LBUTTONUP:
                deschide()
            elif lparam == WM_RBUTTONUP:
                meniu(hwnd)
            return 0
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    proc = WNDPROC(wndproc)
    hinst = kernel32.GetModuleHandleW(None)
    wc = WNDCLASS(0, proc, 0, 0, hinst, None, None, None, None, "DiezTray")
    user32.RegisterClassW(ctypes.byref(wc))
    hwnd = user32.CreateWindowExW(0, "DiezTray", "Diez", 0, 0, 0, 0, 0,
                                  None, None, hinst, None)

    ico = os.path.join(AICI, "diez.ico")
    hicon = user32.LoadImageW(None, ico, 1, 16, 16, 0x0010)  # IMAGE_ICON|LR_LOADFROMFILE
    if not hicon:
        hicon = user32.LoadIconW(None, 32512)  # IDI_APPLICATION

    nid = NOTIFYICONDATA()
    nid.cbSize = ctypes.sizeof(NOTIFYICONDATA)
    nid.hWnd = hwnd
    nid.uID = 1
    nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
    nid.uCallbackMessage = WM_TRAY
    nid.hIcon = hicon
    nid.szTip = "Diez v1.0 — clic: deschide fereastra"
    shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))

    deschide()  # prima pornire arată fereastra; după aceea stă în tray

    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))

    shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))
    if motor is not None and motor.poll() is None:
        motor.terminate()
    return 0


def main():
    if sys.platform != "win32":
        print("Tray-ul Diez e pentru Windows. Motorul răspunde:"
              f" {motorul_raspunde()} ({URL})")
        if motorul_raspunde():
            webbrowser.open(URL)
        return 0
    return ruleaza_tray()


if __name__ == "__main__":
    sys.exit(main())

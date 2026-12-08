"""Windows activation with a verified, bounded manual fallback."""
import time


def focus_windows_game(window_name, *, gui=None, timeout=20, clock=time.monotonic,
                       sleep=time.sleep, announce=print):
    if gui is None:
        import win32gui as gui
    candidates = []

    def collect(hwnd, _):
        if not gui.IsWindowVisible(hwnd):
            return True
        # Exact title avoids Explorer folders, terminals and browser pages.
        if gui.GetWindowText(hwnd).strip().casefold() == window_name.casefold():
            if window_name.casefold() != 'besiege' or gui.GetClassName(hwnd) == 'UnityWndClass':
                candidates.append(hwnd)
        return True

    gui.EnumWindows(collect, None)
    if not candidates:
        raise RuntimeError(f"No visible game window '{window_name}' found. Open Besiege and enter Barren Expanse, then retry Simulate.")
    foreground = gui.GetForegroundWindow()
    if foreground in candidates:
        return True
    if len(candidates) != 1:
        raise RuntimeError(f"Multiple game windows named '{window_name}' found. Close extra game instances and retry Simulate.")
    target = candidates[0]
    if gui.IsIconic(target):
        gui.ShowWindow(target, 9)  # SW_RESTORE; preserve layout unless minimized.
    activation_error = None
    try:
        gui.SetForegroundWindow(target)
    except Exception as exc:
        activation_error = str(exc)
    sleep(0.2)
    if gui.GetForegroundWindow() == target:
        return True
    announce(f"Windows blocked automatic focus. Within {timeout} seconds, use Alt+Tab to select {window_name}. Leave it foreground; automation resumes after focus is verified.", flush=True)
    deadline = clock() + timeout
    while clock() < deadline:
        if gui.GetForegroundWindow() == target:
            announce('Besiege focus verified. Starting simulation controls.', flush=True)
            return True
        sleep(0.1)
    detail = f" Last activation error: {activation_error}" if activation_error else ''
    raise RuntimeError(f"Could not verify '{window_name}' foreground focus; no simulation clicks were sent. Retry Simulate and Alt+Tab to the game when prompted.{detail}")

"""Keep the screen awake for exactly one visible Besiege process on Windows."""
import ctypes
from ctypes import wintypes
from pathlib import Path
import sys

def run(pid,window):
    user=ctypes.WinDLL('user32',use_last_error=True)
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
    kernel.OpenProcess.restype=wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD]
    kernel.WaitForSingleObject.restype=wintypes.DWORD
    kernel.CloseHandle.argtypes=[wintypes.HANDLE]
    state=kernel.SetThreadExecutionState
    state.argtypes=[wintypes.DWORD]
    state.restype=wintypes.DWORD
    user.GetWindowThreadProcessId.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)]
    user.GetWindowTextW.argtypes=[wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
    handle=kernel.OpenProcess(0x00100000,False,pid) # synchronize only
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    previous=0
    try:
        owner=wintypes.DWORD()
        title=ctypes.create_unicode_buffer(128)
        user.GetWindowThreadProcessId(window,ctypes.byref(owner))
        user.GetWindowTextW(window,title,len(title))
        if owner.value!=pid or title.value.strip().casefold()!='besiege':
            raise RuntimeError('No matching game window')
        stop=Path(__file__).resolve().parents[2]/'outputs'/'STOP_BESIEGE_AWAKE'
        if stop.exists():
            raise RuntimeError('Stop file present')
        previous=state(0x80000003)  # Continuous, display required, system required.
        if not previous:
            raise ctypes.WinError(ctypes.get_last_error())
        print('ACTIVE game',pid,flush=True)
        while not stop.exists():
            result=kernel.WaitForSingleObject(handle,3000)
            if result==0:
                break
            if result!=258:
                raise ctypes.WinError(ctypes.get_last_error())
    finally:
        if previous:
            state(previous)
        kernel.CloseHandle(handle)
        print('RELEASED',flush=True)


if __name__=='__main__':
    run(int(sys.argv[1]),int(sys.argv[2]))

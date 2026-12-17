# 安全啟動 Blender：python bl.py <log 檔> <blender 參數…>
# 一次只准一個；Blender 用超過 70 GB、或系統剩不到 6 GB 可用記憶體時，只停掉自己開的這一個，避免整台電腦或 Claude 被拖垮
import sys, subprocess, time, ctypes as C
from ctypes import wintypes as W
EXE = r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'; CAP, LOW = 70, 6; GB = 2 ** 30
class MS(C.Structure): _fields_ = [('n', W.DWORD), ('load', W.DWORD)] + [(k, C.c_ulonglong) for k in ('tp', 'ap', 'tpf', 'apf', 'tv', 'av', 'ave')]
class PM(C.Structure): _fields_ = [('cb', W.DWORD), ('pf', W.DWORD)] + [(k, C.c_size_t) for k in ('pws', 'ws', 'a', 'b', 'c', 'd', 'commit', 'peak')]
def avail(): m = MS(); m.n = C.sizeof(m); C.windll.kernel32.GlobalMemoryStatusEx(C.byref(m)); return m.apf / GB
gp = C.windll.psapi.GetProcessMemoryInfo; gp.argtypes = [W.HANDLE, C.c_void_p, W.DWORD]
def used(p): m = PM(); m.cb = C.sizeof(m); return (m.commit / GB, m.peak / GB) if gp(int(p._handle), C.byref(m), m.cb) else (0, 0)
if b'blender.exe' in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq blender.exe'], capture_output=True).stdout: sys.exit('GUARD 已經有一個 Blender 在跑，先不開第二個')
with open(sys.argv[1], 'wb') as f:
    p = subprocess.Popen([EXE] + sys.argv[2:], stdout=f, stderr=subprocess.STDOUT, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS); pk = 0; lo = 1e9
    while p.poll() is None:
        u, q = used(p); a = avail(); pk = max(pk, q); lo = min(lo, a)
        if u > CAP or a < LOW: p.kill(); p.wait(); print(f'GUARD 停掉：Blender 用了 {u:.0f} GB，系統剩 {a:.0f} GB', flush=True); sys.exit(3)
        time.sleep(.4)
print(f'GUARD 結束碼 {p.returncode}，最高用 {pk:.1f} GB，系統最低剩 {lo:.1f} GB')

"""Do the new guard tests actually fail against the OLD implementations? If not, they prove nothing."""
import os, subprocess, sys, tempfile, textwrap, time, pathlib

def old_rss_gib_tree(pid):
    total = 0
    try:
        out = subprocess.run(["ps", "-o", "rss=", "--ppid", str(pid)], capture_output=True,
                             text=True, timeout=10).stdout.split()
        total += sum(int(x) for x in out if x.isdigit())
        with open(f"/proc/{pid}/statm") as fh:
            total += int(fh.read().split()[1]) * (os.sysconf("SC_PAGE_SIZE") // 1024)
    except Exception:
        return 0.0
    return total / (1024.0 * 1024.0)

sys.path.insert(0, "/data/rtxw01/nbak/robot_intel/kztrgg/projs/code/adaptive-rehab-agent-benchmark")
from evidence_audit import guards

d = pathlib.Path(tempfile.mkdtemp())
script = d / "child.py"
inner = ("import subprocess, sys, time; "
         "p = subprocess.Popen([sys.executable, '-c', "
         "\"x = bytearray(220*1024*1024); import time; time.sleep(10)\"]); "
         "time.sleep(10); p.kill()")
script.write_text("import subprocess, sys, time\n"
                  f"p = subprocess.Popen([sys.executable, '-c', {inner!r}])\n"
                  "time.sleep(10)\np.kill()\n")
proc = subprocess.Popen([sys.executable, str(script)])
try:
    old_peak = new_peak = 0.0
    for _ in range(60):
        old_peak = max(old_peak, old_rss_gib_tree(proc.pid))
        new_peak = max(new_peak, guards._rss_gib_tree(proc.pid))
        time.sleep(0.25)
finally:
    proc.kill(); proc.wait(timeout=10)

print(f"old (ps --ppid, direct children only): peak {old_peak:.3f} GiB")
print(f"new (full descendant walk):            peak {new_peak:.3f} GiB")
print()
print("test threshold is 0.15 GiB")
print(f"  old implementation would {'PASS (test has NO power)' if old_peak > 0.15 else 'FAIL -> the test detects the bug'}")
print(f"  new implementation      {'PASSES' if new_peak > 0.15 else 'FAILS (regression!)'}")

# --- and the setdefault bug
os.environ["CUDA_VISIBLE_DEVICES"] = "0"
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
print(f"\\nold setdefault with inherited '0' -> {os.environ['CUDA_VISIBLE_DEVICES']!r} "
      f"({'test detects the bug' if os.environ['CUDA_VISIBLE_DEVICES'] == '0' else 'no power'})")
os.environ["CUDA_VISIBLE_DEVICES"] = "0"
guards.apply_single_thread()
print(f"new assignment                    -> {os.environ['CUDA_VISIBLE_DEVICES']!r}")

# --- and the missing-policy bug
class OldGuard:
    @staticmethod
    def assert_cpu_only(policy_path=None):
        if policy_path and pathlib.Path(policy_path).exists():
            raise RuntimeError("would have checked")
        return True
print(f"\\nold assert_cpu_only(missing path) -> {OldGuard.assert_cpu_only(d/'nope.json')} "
      "(passes silently -> test detects the bug)")

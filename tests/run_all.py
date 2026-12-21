# Runs every test_*.py in this folder and says whether they all passed.
import glob, os, subprocess, sys
env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
failed = []
for path in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_*.py"))):
    print(f"\n{os.path.basename(path)}", flush=True)
    if subprocess.run([sys.executable, path], env=env).returncode: failed.append(os.path.basename(path))
print("\nFAILED: " + ", ".join(failed) if failed else "\nALL TESTS PASSED")
sys.exit(1 if failed else 0)

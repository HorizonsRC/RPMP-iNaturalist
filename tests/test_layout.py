# Checks the scripts are valid Python and can find config.py from src/. config.py is located, never opened.
import ast, glob, importlib.util, json, os, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
results = []
def check(name, ok):
    results.append(ok); print("PASS" if ok else "FAIL", "-", name)

for path in sorted(glob.glob(os.path.join(root, "src", "*.py"))):
    lines = ast.parse(open(path, encoding="utf-8").read()).body
    # Run only the script's own "find the repo root" line, then ask Python where config.py is
    setup = [n for n in lines if isinstance(n, ast.Expr) and ast.unparse(n).startswith("sys.path.insert(")]
    saved = sys.path[:]
    sys.path[:] = [p for p in saved if os.path.abspath(p or ".") != root]
    for n in setup: exec(compile(ast.Module([n], []), path, "exec"), dict(os=os, sys=sys, __file__=path))
    found = sys.path[0] == root
    if os.path.exists(os.path.join(root, "config.py")):
        spec = importlib.util.find_spec("config")
        found = found and spec is not None and os.path.samefile(spec.origin, os.path.join(root, "config.py"))
    sys.path[:] = saved
    check(f"{os.path.basename(path)} finds config.py", len(setup) == 1 and found)

nb = json.load(open(os.path.join(root, "src", "RPMP_iNat.ipynb"), encoding="utf-8"))
code = [c for c in nb["cells"] if c["cell_type"] == "code"]
check("notebook has no saved outputs", not any(c["outputs"] for c in code))
sys.exit(0 if all(results) else 1)

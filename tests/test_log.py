# Writes logs using the pipeline's OWN logger lines, then reads them with the export's parse_log.
import ast, datetime, logging, os, re, sys, tempfile
src_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
pipe = open(os.path.join(src_dir, "RPMP_iNat_PROD.py"), encoding="utf-8").read()
exp = open(os.path.join(src_dir, "iNat_Dashboard_Export.py"), encoding="utf-8").read()

# parse_log only, so the real config is never loaded
fn = next(n for n in ast.parse(exp).body if isinstance(n, ast.FunctionDef) and n.name == "parse_log")
quiet = logging.getLogger("quiet"); quiet.disabled = True
ns = dict(re=re, os=os, logger=quiet)
exec(compile(ast.Module([fn], []), "parse_log", "exec"), ns)

def line(marker):
    """The one pipeline logger call containing marker."""
    calls = [ast.get_source_segment(pipe, n) for n in ast.walk(ast.parse(pipe))
             if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
             and getattr(n.func.value, "id", "") == "logger"]
    hits = [c for c in calls if marker in c]
    assert len(hits) == 1, (marker, len(hits))
    return hits[0]

LINES = dict(new=line("Previous: {len(previous"), smu=line("without SMU layer"), none=line("No pending notifications"),
             layers=line("successful, {fail} failed"), done=line("COMPLETE — {elapsed"), crit=line("staff NOT notified"),
             final=line("| Email: "))
tmp = os.path.join(tempfile.mkdtemp(), "x.log")
def parse(keys, **v):
    log = logging.getLogger("pipe"); log.setLevel(logging.INFO); log.propagate = False
    h = logging.FileHandler(tmp, "w", encoding="utf-8"); log.handlers = [h]
    h.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
    env = dict(logger=log, datetime=datetime, elapsed=170.0, previous_obs_ids=range(583), current_obs_ids=range(584),
               prog_name="Exclusion", no_smu=range(2), layer_mapping=range(4), gdf_all_export=1)
    env.update(v)
    env["new_obs_ids"] = range(v.get("new", 0)); env["fail"] = 4 - v.get("ok", 4); env.setdefault("ok", 4)
    for k in keys: exec(LINES[k], env)
    h.close()
    return ns["parse_log"](tmp)

results = []
def check(name, r, **want):
    got = {k: r[k] for k in want}; results.append(got == want)
    print("PASS" if got == want else f"FAIL got {got}", "-", name)
ok = dict(email_success=True, agol_success=True)
r = parse(["smu", "new", "layers", "done", "final"], new=1, **ok)
check("1 new sighting, staff emailed", r, new_obs_count=1, agol_status="success", email_status="success",
      warnings=["Exclusion: 2 observations without SMU layer"])
check("run time is read", dict(t=bool(re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", r["run_timestamp"] or ""))), t=True)
check("nothing new", parse(["new", "layers", "none", "done", "final"], **ok), new_obs_count=0, agol_status="success", email_status="none_needed")
check("online update failed", parse(["new", "layers", "none", "final"], ok=0, email_success=True, agol_success=False), agol_status="failed", email_status="none_needed")
check("online update refused before starting", parse(["new", "none", "final"], email_success=True, agol_success=False), agol_status="failed")
check("online update half worked", parse(["new", "layers", "none", "final"], ok=2, email_success=True, agol_success=False), agol_status="partial")
check("staff email failed", parse(["new", "layers", "done", "crit", "final"], new=2, email_success=False, agol_success=True), new_obs_count=2, email_status="failed",
      warnings=["Staff notification email failed — new observations unnotified"])
check("run stopped early", parse([]), new_obs_count=0, agol_status="unknown", email_status="unknown", run_timestamp=None)
sys.exit(0 if all(results) else 1)

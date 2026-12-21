# Runs the pipeline's tracking + email sections against fake settings, temp files and a fake mailer.
import ast, contextlib, datetime, io, json, logging, os, sys, tempfile, traceback, types
import pandas as pd
sys.dont_write_bytecode = True
src_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
tmp = tempfile.mkdtemp()
cfg = types.ModuleType("config")   # stands in for the real config.py, which is never opened
cfg.SMTP_SERVER = cfg.SENDER_EMAIL = cfg.SENDER_NAME = cfg.ADMIN_EMAIL = "fake"
cfg.STAFF_EMAILS = {"A": "a", "B": "b"}
cfg.AREA_TO_STAFF = {"AA": "A", "BB": "B"}
cfg.TRACKING_FILE = os.path.join(tmp, "tracking.json")
cfg.NOTIFICATION_FILE = os.path.join(tmp, "pending.json")
sys.modules["config"] = cfg
sys.path.insert(0, src_dir)
import inat_email_notifications as mail

src = open(os.path.join(src_dir, "RPMP_iNat_PROD.py"), encoding="utf-8").read()
ast.parse(src)
def section(a, b):
    i = src.index(a); return src[i:src.index(b, i)]
track = compile(section("tracking_file = config.TRACKING_FILE", "# ====="), "track", "exec")
email = compile(section('logger.info("="*70 + "\\nSENDING EMAIL', "# ====="), "email", "exec")

logger = logging.getLogger("quiet"); logger.disabled = True
broken = set()      # addresses the fake mailer fails for
sent = []
def fake_send(to, subject, html):
    if to in broken: return False
    if subject.startswith("URGENT"): sent.append(to)
    return True
mail.send_email = fake_send

def obs(id, prog, area):
    return dict(id=id, programme=prog, operatingArea=area, taxon_name="t", speciesName="s", observed_on="2026-01-01",
                latitude=0.0, longitude=0.0, quality_grade="q", user_name="u")
def run(rows):
    sent.clear()
    env = dict(config=cfg, gdf_all=pd.DataFrame(rows), logger=logger, os=os, sys=sys, json=json, pd=pd,
               datetime=datetime, traceback=traceback, inat_email_notifications=mail, email_success=False)
    with contextlib.redirect_stdout(io.StringIO()):
        exec(track, env); exec(email, env)
    ids = set(json.load(open(cfg.TRACKING_FILE))["observation_ids"])
    return sorted(sent), ids, env["email_success"]
def reset(ids):
    broken.clear(); json.dump({"observation_ids": ids}, open(cfg.TRACKING_FILE, "w"))
    if os.path.exists(cfg.NOTIFICATION_FILE): os.remove(cfg.NOTIFICATION_FILE)

E, X, P = "Eradication", "Exclusion", "Progressive Containment"
results = []
def check(name, got, want):
    results.append(got == want); print("PASS" if got == want else f"FAIL got {got} want {want}", "-", name)

base = [obs(1, P, "AA")]
# These sections know nothing about ArcGIS Online, so this also covers a failed update.
two = base + [obs(2, E, "AA"), obs(3, X, "BB")]
reset([1]); check("new sightings: both staff alerted, all remembered", run(two), (["a", "b"], {1, 2, 3}, True))
check("next run: no repeat alerts", run(two), ([], {1, 2, 3}, True))
reset([1]); broken.add("b")
check("one email fails: only that sighting left for retry", run(two), (["a"], {1, 2}, False))
broken.clear()
check("next run: only the failed alert is resent", run(two), (["b"], {1, 2, 3}, True))
reset([1]); broken.update("ab")
check("all emails fail: nothing marked as alerted", run(two), ([], {1}, False))
un = base + [obs(2, E, "AA"), obs(4, E, "ZZ")]
reset([1]); check("area with no staff: reported as failed, kept for retry", run(un), (["a"], {1, 2}, False))
check("next run: mapped staff not re-alerted", run(un), ([], {1, 2}, False))
reset([1, 2, 3]); json.dump({"notifications": [dict(observation_id=2, staff_member="A", programme=E)]}, open(cfg.NOTIFICATION_FILE, "w"))
check("leftover alert file is not resent", run(two), ([], {1, 2, 3}, True))
pc = base + [obs(5, P, "AA")]
reset([1]); check("new Progressive Containment only: no alert, remembered", run(pc), ([], {1, 5}, True))
reset([1]); good = cfg.NOTIFICATION_FILE; cfg.NOTIFICATION_FILE = os.path.join(tmp, "missing", "x.json")
check("alert file can't be written: kept for retry", run(two), ([], {1}, False))
cfg.NOTIFICATION_FILE = good
reset([1]); mail.TESTING_MODE = True; mail.TEST_EMAIL = "test"
check("testing mode: real staff still alerted later", run(two)[1], {1})
sys.exit(0 if all(results) else 1)

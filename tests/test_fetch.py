# Runs only the download block from the pipeline, with a fake iNaturalist and fake email.
import ast, json, logging, os, sys, types, traceback, requests

source = open(os.path.join(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"), "RPMP_iNat_PROD.py"), encoding="utf-8").read()
ast.parse(source)  # whole pipeline file is valid Python
start = source.index("project_id = config.INAT_PROJECT_ID")
end = source.index("# ====", start)
block = compile(source[start:end], "download_block", "exec")

def reply(status, body=None):
    r = requests.Response()
    r.status_code = status
    r._content = json.dumps(body or {}).encode()
    return r

def page(n, total):
    return reply(200, {"total_results": total, "results": [{"id": i} for i in range(n)]})

def run(name, replies, want_stop, want_count=None, want_emails=0):
    queue, emails = list(replies), []
    def get(*a, **k):
        item = queue.pop(0)
        if isinstance(item, Exception): raise item
        return item
    logger = logging.getLogger("quiet"); logger.disabled = True
    env = dict(config=types.SimpleNamespace(INAT_PROJECT_ID=1, ADMIN_EMAIL="x"), API_BASE_URL="fake",
               logger=logger, session=types.SimpleNamespace(get=get), requests=requests, sys=sys,
               time=types.SimpleNamespace(sleep=lambda s: None), traceback=traceback, log_filename="log",
               inat_email_notifications=types.SimpleNamespace(send_email=lambda *a: emails.append(a)))
    stopped = False
    try: exec(block, env)
    except SystemExit as e: stopped = e.code == 1
    ok = (stopped == want_stop and len(emails) == want_emails and not queue
          and (want_count is None or len(env["observations"]) == want_count))
    print("PASS" if ok else "FAIL", "-", name)
    return ok

down, drop = reply(503), requests.exceptions.ConnectionError("drop")
results = [
    run("normal 3-page download", [page(200, 450), page(200, 450), page(50, 450)], False, 450),
    run("exactly full last page", [page(200, 400), page(200, 400)], False, 400),
    run("brief server error, then recovers", [page(200, 250), down, page(50, 250)], False, 250),
    run("short middle page keeps going", [page(199, 450), page(200, 450), page(50, 450)], False, 449),
    run("page 2 keeps failing: stops + emails", [page(200, 450), down, down, down], True, None, 1),
    run("connection keeps dropping: stops + emails", [drop, drop, drop], True, None, 1),
    run("empty page partway: stops + emails", [page(200, 450), page(0, 450)], True, None, 1),
    run("nothing returned at all: stops + emails", [page(0, 0)], True, None, 1),
]
sys.exit(0 if all(results) else 1)

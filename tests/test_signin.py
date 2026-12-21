# Runs only the pipeline's sign-in section, with a made-up token file, fake iNaturalist and fake email.
import ast, json, logging, os, sys, tempfile, time, types
import requests
from requests_oauthlib import OAuth2Session
from oauthlib.oauth2 import TokenExpiredError
src = open(os.path.join(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"), "RPMP_iNat_PROD.py"), encoding="utf-8").read()
ast.parse(src)
i = src.index("CLIENT_ID     = config.INAT_CLIENT_ID")
block = compile(src[i:src.index("# ====", i)], "signin", "exec")
tokfile = os.path.join(tempfile.mkdtemp(), "t.json")
logger = logging.getLogger("quiet"); logger.disabled = True
results = []

def run(name, contents, answer, want_stop, want_text=None):
    if os.path.exists(tokfile): os.remove(tokfile)
    if contents is not None: open(tokfile, "w").write(contents)
    emails = []
    class Session(OAuth2Session):          # real token handling, but never touches the network
        def send(self, request, **k):
            if isinstance(answer, Exception): raise answer
            r = requests.Response(); r.status_code = answer; r._content = b'{"login": "x"}'; r.request = request; r.url = request.url
            return r
    env = dict(config=types.SimpleNamespace(INAT_CLIENT_ID="c", INAT_CLIENT_SECRET="s", INAT_TOKEN_FILE=tokfile, ADMIN_EMAIL="admin"),
               OAuth2Session=Session, TokenExpiredError=TokenExpiredError, requests=requests, json=json, os=os, sys=sys, time=time,
               logger=logger, log_filename="log", inat_email_notifications=types.SimpleNamespace(send_email=lambda *a: emails.append(a)))
    stopped = False
    try: exec(block, env)
    except SystemExit as e: stopped = e.code == 1
    ok = stopped == want_stop and len(emails) == int(want_stop) and (not want_text or want_text in emails[0][2])
    results.append(ok); print("PASS" if ok else "FAIL", "-", name)

good = json.dumps({"access_token": "made-up", "token_type": "Bearer"})
old = json.dumps({"access_token": "made-up", "token_type": "Bearer", "expires_at": time.time() - 60})
run("working sign-in: carries on, no email", good, 200, False)
run("iNaturalist rejects sign-in: stops + emails", good, 401, True, "expired or is no longer accepted")
run("sign-in past its expiry date: stops + emails", old, 200, True, "expired or is no longer accepted")
run("sign-in file missing: stops + emails", None, 200, True, "missing")
run("sign-in file damaged: stops + emails", "{oops", 200, True, "could not be read")
run("iNaturalist briefly unreachable: carries on to the download retries", good, requests.exceptions.ConnectionError("x"), False)
run("iNaturalist server error: carries on to the download retries", good, 503, False)
sys.exit(0 if all(results) else 1)

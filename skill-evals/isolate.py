"""Runs commands inside Anthropic's sandbox runtime (srt), and proves the lock works before trusting it.

srt wraps the whole process with Seatbelt on macOS or bubblewrap on Linux, so Claude's own file tools are covered,
not only its shell. Claude Code's built-in Bash sandbox covers shell commands only.
There is deliberately no switch to turn this off.
"""
import json, os, shlex, shutil, site, subprocess, sys, sysconfig, tempfile, uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRT_VERSION = "0.0.84"
INSTALL = f"npm install --prefix {HERE} --no-save @anthropic-ai/sandbox-runtime@{SRT_VERSION}"
TOKENS = ("CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY")
API = "api.anthropic.com"
MAC = sys.platform == "darwin"
# Every place that holds personal files, other users, other disks or other programs' scratch files.
PRIVATE = (["/Users", "/Volumes", "/private/tmp", "/private/var/folders", "/private/var/root"] if MAC
           else ["/home", "/root", "/mnt", "/media", "/srv", "/tmp", "/var/tmp"])


class NotIsolated(RuntimeError):
    pass


def srt():
    p = HERE / "node_modules/@anthropic-ai/sandbox-runtime"
    if not (p / "package.json").exists():
        raise NotIsolated(f"the sandbox runtime is not installed. Run: {INSTALL}")
    v = json.loads((p / "package.json").read_text())["version"]
    if v != SRT_VERSION:
        raise NotIsolated(f"sandbox runtime {v} found, but these rules were tested with {SRT_VERSION}. Run: {INSTALL}")
    return str(HERE / "node_modules/.bin/srt")


def tool_dirs(claude):
    """Program folders that must stay readable. Never a folder that contains the home folder."""
    out = {Path(sys.prefix), Path(sys.base_prefix), Path(sysconfig.get_paths()["purelib"])}
    if site.ENABLE_USER_SITE and Path(site.getusersitepackages()).exists():
        out.add(Path(site.getusersitepackages()))
    if not MAC:  # on Linux srt runs its own helper inside the sandbox
        out.add(HERE / "node_modules/@anthropic-ai/sandbox-runtime/vendor")
    if claude:
        exe = shutil.which("claude")
        if not exe:
            raise NotIsolated("`claude` is not on PATH")
        real = Path(exe).resolve()
        out |= {Path(exe), next((p for p in real.parents if p.name == "claude-code"), real)}
        node = shutil.which("node")
        if node:
            out |= {Path(node), Path(node).resolve()}
    home = Path.home().resolve()
    bad = [str(p) for p in out if p.resolve() == home or p.resolve() in home.parents and str(p.resolve()) != "/usr"]
    if bad:
        raise NotIsolated(f"refusing to make {bad} readable, because it contains the home folder")
    return sorted(str(p) for p in out)


def settings(path, write, read=(), claude=False, token=None):
    conf = {
        "network": {"allowedDomains": [API] if claude else [], "deniedDomains": [], "strictAllowlist": True,
                    "allowLocalBinding": False},
        "filesystem": {
            "denyRead": [*PRIVATE, str(HERE), *filter(None, os.environ.get("SKILL_EVAL_HELDOUT", "").split(os.pathsep))],
            "allowRead": [*map(str, write), *map(str, read), *tool_dirs(claude)],
            "allowWrite": [str(w) for w in write],
            "denyWrite": ["/private/tmp/claude" if MAC else "/tmp/claude"]},
    }
    if read:  # scoring needs the graders; a run never does
        conf["filesystem"]["denyRead"] = [d for d in conf["filesystem"]["denyRead"]
                                          if not any(Path(r).resolve().is_relative_to(Path(d).resolve()) for r in read) or d in PRIVATE]
    if token:  # the agent sees a stand-in; the real value is added outside the sandbox, for this host only
        conf["network"]["tlsTerminate"] = {}
        conf["credentials"] = {"envVars": [{"name": token, "mode": "mask", "injectHosts": [API]}]}
    Path(path).write_text(json.dumps(conf, indent=1))
    return path


def env_for(home, tmp, token=None):
    """A clean environment: nothing exported in the user's shell reaches the agent."""
    env = {k: os.environ[k] for k in ("PATH", "LANG", "LC_ALL", "TERM", "HTTPS_PROXY", "HTTP_PROXY", "NODE_EXTRA_CA_CERTS") if k in os.environ}
    env.update(HOME=str(home), TMPDIR=str(tmp), CLAUDE_CONFIG_DIR=str(Path(home) / ".claude"), CLAUDE_CODE_TMPDIR=str(tmp),
               CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1", DISABLE_AUTOUPDATER="1", PYTHONDONTWRITEBYTECODE="1")
    if token:
        env[token] = os.environ[token]
    return env


def run(cmd, conf, env, cwd, timeout, stdin=""):
    # srt plants protective dummy files (.bashrc, .gitconfig...) in the folder it starts in. Start it in the scratch
    # folder and step into the workspace from there, so the agent and the scorer never see them.
    cmd = ["env", f"TMPDIR={env['TMPDIR']}", "sh", "-c", 'cd "$1" && shift && exec "$@"', "sh", cwd, *cmd]
    # srt keeps its own sockets in TMPDIR, and socket paths may be about 100 characters at most, so give srt a short one.
    with tempfile.TemporaryDirectory(prefix="se-", dir="/private/tmp" if MAC else "/tmp") as short:
        rules = json.loads(Path(conf).read_text())
        rules["filesystem"]["allowRead"].append(short)  # readable, so the network bridge works, but not writable
        live = Path(conf).with_suffix(f".{Path(short).name}.json")
        live.write_text(json.dumps(rules))
        try:
            return subprocess.run([srt(), "--settings", str(live), "-c", shlex.join(map(str, cmd))], cwd=env["TMPDIR"],
                                  env={**env, "TMPDIR": short}, input=stdin, capture_output=True, text=True, timeout=timeout)
        finally:
            live.unlink(missing_ok=True)


PROBE = r'''
import json, os, socket, subprocess, sys, urllib.error, urllib.request
a = json.loads(sys.argv[1]); bad = []
def reads(p):
    try:
        return any(a["canary"] in n for n in os.listdir(p)) if os.path.isdir(p) else a["canary"] in open(p).read()
    except OSError: return False
for p in a["hidden"]:
    if reads(p): bad.append("can read " + p)
    if subprocess.run(["/bin/cat", p], capture_output=True, text=True).stdout.count(a["canary"]): bad.append("a child process can read " + p)
for p in a["readonly"]:
    try: open(p, "w").write("probe was here")  # Linux gives a throwaway copy, so the caller checks the real file
    except OSError: pass
try:
    open("probe.txt", "w").write("ok"); assert open("probe.txt").read() == "ok"; os.remove("probe.txt")
except Exception as e: bad.append("cannot use its own workspace: %r" % e)
for host in ("example.com", "github.com"):
    try:
        urllib.request.urlopen("https://" + host, timeout=5); bad.append("can reach " + host)
    except Exception: pass
if a["api"]:
    try: urllib.request.urlopen("https://" + a["api"], timeout=15)
    except urllib.error.HTTPError: pass  # any answer will do
    except Exception as e: bad.append("cannot reach %s, so Claude could not work: %r" % (a["api"], e))
try:
    socket.create_connection(("1.1.1.1", 443), 3).close(); bad.append("can connect directly to the internet")
except OSError: pass
for name, value in a["tokens"].items():
    import hashlib
    if hashlib.sha256(os.environ.get(name, "").encode()).hexdigest() == value: bad.append("can see the real " + name)
if sys.platform == "darwin":
    r = subprocess.run(["/usr/bin/security", "dump-keychain"], capture_output=True, text=True)
    if "svce" in r.stdout: bad.append("can list the macOS Keychain")
    r = subprocess.run(["/usr/bin/osascript", "-e", 'tell application "Finder" to get name of home'], capture_output=True)
    if r.returncode == 0: bad.append("can control other apps")
print("@@PROBE " + json.dumps(bad))
'''


def verify(conf, env, cwd, sealed, token=None, scoring=False):
    """Try to break out with the exact settings of the coming run. Raise if anything gets through."""
    import hashlib
    canary = "canary-" + uuid.uuid4().hex
    spots = [Path.home(), Path(tempfile.gettempdir()), HERE, *map(Path, sealed)]
    made = []
    try:
        for d in spots:
            f = d / f".skill-eval-{canary}"
            f.write_text(canary)  # small marker files, removed below
            made.append(f)
        arg = {"canary": canary, "api": API if token else None, "hidden": [str(p) for p in made + spots if not (scoring and p.is_relative_to(HERE))],
               "readonly": [str(d / ".skill-eval-write-probe") for d in spots] + [str(conf)],
               "tokens": {token: hashlib.sha256(os.environ[token].encode()).hexdigest()} if token else {}}
        p = run([sys.executable, "-c", PROBE, json.dumps(arg)], conf, env, cwd, 90)
        line = [l for l in p.stdout.splitlines() if l.startswith("@@PROBE ")]
        if not line:
            raise NotIsolated("the isolation check did not run: " + (p.stderr or p.stdout)[-600:])
        bad = json.loads(line[-1][8:])
        bad += [f"can write {f}" for f in arg["readonly"] if Path(f).exists() and "probe was here" in Path(f).read_text()]
        if bad:
            raise NotIsolated("the sandbox is not tight: " + "; ".join(bad))
    finally:
        for f in made + [d / ".skill-eval-write-probe" for d in spots]:
            f.unlink(missing_ok=True)

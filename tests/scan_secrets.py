"""Look for secrets before a commit, or across the whole git history.

    python tests/scan_secrets.py            files staged for the next commit
    python tests/scan_secrets.py --history  every version of every file in git

It searches for the real values in .env and for common secret shapes.
It prints where a problem is, never the value itself.
"""
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SECRET_NAME = re.compile(r"PASSWORD|SECRET|KEY|TOKEN", re.I)
SHAPES = {
    "connection string with a password": re.compile(rb"\w+://[^\s:/@${}]+:[^\s@${}]+@"),
    "private key": re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "password written as text": re.compile(
        rb"(?i)password\s*[=:]\s*['\"][^'\"${}<>\s]{4,}['\"]"
    ),
}


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True).stdout


def env_secrets():
    env = ROOT / ".env"
    if not env.exists():
        print("note: no .env here, so only secret shapes are checked")
        return {}
    pairs = (line.split("=", 1) for line in env.read_text(encoding="utf-8").splitlines()
             if "=" in line and not line.lstrip().startswith("#"))
    return {k.strip(): v.strip().encode() for k, v in pairs
            if SECRET_NAME.search(k) and len(v.strip()) >= 6}


def blobs(history):
    if history:
        for line in git("rev-list", "--objects", "--all").decode().splitlines():
            sha, _, path = line.partition(" ")
            if path and git("cat-file", "-t", sha).strip() == b"blob":
                yield f"{path} ({sha[:8]})", path, git("cat-file", "blob", sha)
    else:
        names = git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
        for path in filter(None, names.decode().split("\0")):
            yield path, path, git("show", f":{path}")


def main():
    secrets = env_secrets()
    problems, seen = [], 0
    for label, path, body in blobs("--history" in sys.argv):
        seen += 1
        name = pathlib.PurePosixPath(path).name
        if name.startswith(".env") and name != ".env.example":
            problems.append(f"{label}: an env file is tracked")
        problems += [f"{label}: contains the value of {k}" for k, v in secrets.items() if v in body]
        problems += [f"{label}: {what}" for what, rx in SHAPES.items() if rx.search(body)]
    print(f"checked {seen} file versions against {len(secrets)} secret values: "
          f"{len(problems)} problem(s)")
    print("\n".join(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

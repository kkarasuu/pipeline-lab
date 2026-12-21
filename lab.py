"""Run from the repository root with Python 3.10+."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
from urllib.request import urlopen


def run(*args, capture=False, env=None):
    print(">", *args, flush=True)
    return subprocess.run(args, check=True, text=True, env=env,
                          stdout=subprocess.PIPE if capture else None).stdout


def check(port, version):
    base = f"http://127.0.0.1:{port}"
    for attempt in range(16):
        try:
            with urlopen(base + "/health", timeout=3) as resp:
                health = json.load(resp)
            break
        except OSError:
            if attempt == 15:
                raise
            time.sleep(1)
    with urlopen(base + "/", timeout=3) as resp:
        info = json.load(resp)
    print(health, info)
    if health != {"status": "ok"} or info.get("version") != version:
        raise RuntimeError("Unexpected health or version")


def promote(owner, version):
    jf = shutil.which("jf") or str(Path(__file__).resolve().parents[1] / "tools/jf.exe")
    source = f"localhost:8081/docker/{owner.lower()}/pipeline-lab:{version}"
    stage = f"localhost:8081/docker-staging-local/pipeline-lab:{version}"
    run("docker", "pull", source)
    run("docker", "tag", source, stage)
    run("docker", "push", stage)
    run("docker", "pull", stage)
    cid = run("docker", "run", "-d", "-p", "127.0.0.1:18080:8000",
              stage, capture=True).strip()
    try:
        check(18080, version)
    finally:
        run("docker", "rm", "-f", cid)
    run(jf, "rt", "docker-promote", "pipeline-lab", "docker-staging-local",
        "docker-release-local", "--source-tag=" + version, "--copy=true",
        "--server-id=lab")
    run(jf, "rt", "s", f"docker-release-local/pipeline-lab/{version}/*",
        "--server-id=lab")


def deploy(version):
    env = dict(os.environ, RELEASE_VERSION=version)
    compose = ["docker", "compose", "-f", "docker-compose.deploy.yml"]
    run(*compose, "pull", env=env)
    run(*compose, "up", "-d", "--no-build", env=env)
    run(*compose, "ps", env=env)
    check(8080, version)



if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["promote", "deploy", "release", "check"])
    parser.add_argument("version")
    parser.add_argument("--owner")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", args.version):
        parser.error("Use a version like 1.0.0")
    start = time.monotonic()
    if args.action in ("promote", "release"):
        if not args.owner or not re.fullmatch("[a-zA-Z0-9-]+", args.owner):
            parser.error("Provide --owner GITHUB_LOGIN")
        promote(args.owner, args.version)
    if args.action in ("deploy", "release"):
        deploy(args.version)
    if args.action == "check":
        check(8080, args.version)
    print(f"{args.action} {args.version}: {time.monotonic() - start:.2f} s")

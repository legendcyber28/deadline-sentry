#!/usr/bin/env python3
"""Run shell commands in a pty and record every chunk of output with its timestamp."""
import json, os, pty, select, subprocess, sys, time

def run(cmd, env=None, timeout=180):
    start = time.time()
    master, slave = pty.openpty()
    p = subprocess.Popen(cmd, shell=True, stdin=slave, stdout=slave, stderr=slave,
                         env={**os.environ, **(env or {})}, close_fds=True)
    os.close(slave)
    chunks = []
    while True:
        r, _, _ = select.select([master], [], [], 0.2)
        if master in r:
            try:
                data = os.read(master, 65536)
            except OSError:
                data = b""
            if data:
                chunks.append({"t": round(time.time() - start, 3),
                               "s": data.decode("utf-8", "replace")})
        if p.poll() is not None:
            while True:
                try:
                    data = os.read(master, 65536)
                except OSError:
                    break
                if not data:
                    break
                chunks.append({"t": round(time.time() - start, 3),
                               "s": data.decode("utf-8", "replace")})
            break
        if time.time() - start > timeout:
            p.kill()
            break
    os.close(master)
    return chunks

if __name__ == "__main__":
    out = sys.argv[1]
    steps = json.load(open(sys.argv[2]))
    result = []
    for step in steps:
        print(f"running: {step['label']}", file=sys.stderr)
        chunks = run(step["cmd"], env=step.get("env"), timeout=step.get("timeout", 180))
        result.append({"label": step["label"], "cmd": step["cmd"], "chunks": chunks})
    json.dump(result, open(out, "w"), indent=1)
    print("captured ->", out, file=sys.stderr)

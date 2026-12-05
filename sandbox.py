from pathlib import Path
from subprocess import Popen, PIPE
from uuid import uuid4
import os
import sys
import shutil

BWRAP_OPTIONS = [
    "--unshare-all",
    "--share-net",
    "--new-session",
    "--die-with-parent",
    "--ro-bind", "/usr", "/usr",
    "--ro-bind", "/etc", "/etc",
    "--ro-bind-try", "/lib64", "/lib64",
    "--ro-bind", "/lib", "/lib",
    "--ro-bind", "/run/systemd/resolve", "/run/systemd/resolve",  # Fix DNS issues
    "--dev", "/dev",
    "--proc", "/proc",
    "--tmpfs", "/tmp",
    "--dir", "/work",
    "--chdir", "/work"
]


def run_sandboxed(filename, *args, timeout=7):
    tmp_dir = Path("tmp/atlas-sb-" + str(uuid4()))
    tmp_dir.mkdir(parents=True, exist_ok=True)
    stdout, stderr = None, None
    shutil.copy(filename, tmp_dir)
    try:
        cmd = (["bwrap", "--ro-bind", str(tmp_dir), "/work"] + BWRAP_OPTIONS
               + [os.path.realpath(sys.base_prefix + "/bin/python3"), Path(filename).name, *map(str, args)])
        print(*cmd)
        p = Popen(cmd, stdout=PIPE, stderr=PIPE, text=True)
        stdout, stderr = p.communicate(timeout=timeout)
        stdout = stdout
        stderr = stderr
    finally:
        shutil.rmtree(tmp_dir)

    return stdout, stderr


if __name__ == "__main__":
    print(run_sandboxed(sys.argv[1]))

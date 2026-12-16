"""Run trusted C lecture examples in a temporary build directory."""
import argparse
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def run(topic, cc, candidate=None):
    md = (ROOT / f"{topic}.md").read_text()
    if md.count("<details>") != md.count("</details>") or md.count("```") % 2:
        raise ValueError(f"Unbalanced markup in {topic}")
    for link in re.findall(r'\]\(([^)]+)\)', md):
        if not link.startswith(("http:", "https:", "#")):
            if not (ROOT / link.partition("#")[0]).is_file():
                raise ValueError(f"{topic} missing link {link}")
    blocks = re.findall(r"^```c\n(.*?)^```$", md, re.M | re.S)
    if not blocks:
        raise ValueError(f"Missing C example in {topic}")
    with TemporaryDirectory(prefix="c-course-") as tmp:
        p = Path(tmp)
        if topic == "C120":
            api = ROOT / "examples" / topic
            for name in ("archive.h", "client.c"):
                (p / name).write_bytes((api / name).read_bytes())
        if topic == "C123":
            fixture = ROOT / "examples" / topic / "pipeline.c"
            (p / "pipeline.c").write_bytes(fixture.read_bytes())
        src = candidate.read_text() if candidate else "\n".join(blocks)
        (p / "answer.c").write_text(src + "\n")
        (p / "test.c").write_text((ROOT / "checks" / f"{topic}.c").read_text())
        cmd = [cc, "-std=c17", "-O1", "-g", "-Wall", "-Wextra", "-Wpedantic",
               "-Werror", "-pthread", "test.c", "-o", "probe"]
        subprocess.run(cmd, cwd=p, check=True, timeout=20)
        subprocess.run(["./probe"], cwd=p, stdin=subprocess.DEVNULL, timeout=6, check=True)
        if topic == "C120":
            # Link the actual public client in a separate translation unit.
            jobs = [
                [cc, "-std=c17", "-fPIC", "-c", "answer.c"],
                ["ar", "rcs", "libarchive_demo.a", "answer.o"],
                [cc, "client.c", "./libarchive_demo.a", "-o", "fixed"],
                [cc, "-shared", "answer.o", "-o", "libarchive_demo.so"],
                [cc, "client.c", "-L.", "-larchive_demo", "-Wl,-rpath,$ORIGIN",
                 "-o", "dynamic"],
                ["./fixed"], ["./dynamic"],
            ]
            for job in jobs:
                subprocess.run(job, cwd=p, check=True, timeout=10)
    print(f"{topic} · PASS · {candidate or 'worked example'}", flush=True)


def main():
    topics = sorted(p.stem for p in ROOT.glob("C[0-9][0-9][0-9].md"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topic", choices=topics, nargs="?")
    parser.add_argument("--cc", default="cc")
    parser.add_argument("--mine", type=Path,
                        help="substitute your own trusted answer file (no main)")
    args = parser.parse_args()
    if args.mine and not args.topic:
        parser.error("--mine requires a topic")
    for topic in ([args.topic] if args.topic else topics):
        run(topic, args.cc, args.mine)


if __name__ == "__main__":
    main()

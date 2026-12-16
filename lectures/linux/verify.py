"""Check lesson structure and a whitelist of tiny, ordinary-user Linux probes."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
examples = here / "examples"


def require(ok, problem):
    if not ok:
        raise RuntimeError(problem)


def structure():
    units = sorted(here.glob("L[0-9][0-9][0-9].md"))
    table = (here / "README.md").read_text()
    skills = json.loads((here / "../../map/ids.json").read_text())
    linux = {k: v["name"] for k, v in skills.items() if k.startswith("L")}
    expected = {k.split(".")[0] for k in linux}
    require({u.stem for u in units} == expected, "lecture files disagree with Linux map")
    for unit in expected:
        rows = [line for line in table.splitlines() if line.startswith(f"| [{unit} ·")]
        require(len(rows) == 1, f"missing or repeated table row for {unit}")
        for key, name in linux.items():
            topic, index = key.split(".")
            if topic == unit:
                require(f"{index}. {name}" in rows[0], f"missing map skill {key}")
    for page in units + [here / "README.md"]:
        body = page.read_text()
        require(body.count("```") % 2 == 0, f"{page} broken fence")
        require(body.count("<details>") == body.count("</details>") ==
                body.count("<summary>"), f"{page} broken answer folds")
        if page in units:
            require(f"]({page.name})" in table, f"{page} unlisted")
            require(body.startswith("# " + page.stem), f"{page} wrong title")
            require("## Surprise round" in body, f"{page} missing return check")
            cold = body.split("## Surprise round", 1)[1]
            require("<details>" in cold and "3. " in cold, f"{page} incomplete cold check")
            require("https://" in body, f"{page} missing references")
        for name in re.findall(r"\]\(([^)]+)\)", body):
            if name.startswith(("https:", "http:", "#")):
                continue
            require((here / name.split("#")[0]).is_file(), f"{page} missing {name}")
    print(f"{len(units)} lecture files, {len(linux)} mapped skills: structure and local links OK")


def probes(directory):
    def run(*args, **kwargs):
        return subprocess.run(
            args, cwd=directory, timeout=8, text=True, check=True,
            env={**os.environ, "LC_ALL": "C", "TMPDIR": str(directory)},
            stdout=subprocess.PIPE, **kwargs
        ).stdout

    flags = "-std=c17 -Wall -Wextra -Werror -Wpedantic -O2 -pthread".split()
    for program in ("L105", "L106", "L106_copy", "L107", "L108", "L109", "L111", "L112", "L116",
                    "L120", "L121", "L122", "L125", "L127", "L128", "L131", "L132", "L134"):
        run("cc", *flags, examples / f"{program}.c", "-o", program)
    for program in ("L110", "L113"):
        run("cc", *flags, "-fsyntax-only", examples / f"{program}.c")
    run("bash", "-n", examples / "L101.sh")
    a = run("bash", examples / "L101.sh", "two words", "", "*")
    require("arg[1]=two\\ words" in a and "arg[2]=''" in a and "arg[3]=\\*" in a, a)
    a = run("env", "-i", "PATH=/missing", "/bin/bash", examples / "L101.sh")
    require("topology=?" in a and "child=?" in a, a)
    run("bash", "-ec", """
        printf 'old' >book
        ln book twin
        cp book copy
        [[ book -ef twin && ! book -ef copy ]]
        exec 8<book
        unlink book
        unlink twin
        printf 'new' >book
        [[ $(cat <&8) = old && $(cat book) = new ]]
        printf X | dd of=far bs=1 seek=1048576 status=none
        [[ $(stat -c '%s' far) = 1048577 ]]
    """)
    require((directory / "far").read_bytes()[-4:] == b"\0\0\0X", "L102 sparse data")
    for args in ([], ["flush"]):
        a = run("./L105", *args, stderr=subprocess.PIPE)
        require(a == "A\nB\nC\n", a)
    (directory / "letters").write_bytes(b"ABCDEFG")
    a = run("./L106", "letters")
    rows = [line.split()[-4:] for line in a.splitlines()[1:7]]
    expected = "A110 B220 A221 F221 C331 B332".split()
    require(["".join(row) for row in rows] == expected and
            "old slot reads C, b reads D" in a, a)
    a = run("./L106_copy")
    require("copied 8 bytes" in a and "ENOSPC after 2 bytes" in a, a)
    for arg, err, c in (("good", 0, "D"), ("missing", 2, "C")):
        a = run("./L107", arg)
        require("Z (zombie)" in a and f"exec_errno={err} exit=127 private=11 byte={c}" in a, a)
    a = run("./L108")
    require("X, EAGAIN, EOF" in a and "packet first read=2" in a and
            "level second poll=1 remaining=B" in a and "edge second poll=0 remaining=B" in a, a)
    a = run("./L109")
    require("sent=3 received=1" in a, a)
    for n in range(4):
        a = run("./L111", str(n))
        require(f"joined={n} descriptor closed by " + ("worker" if n == 3 else "parent") in a, a)
    a = run("./L112")
    require("stale expectation: EAGAIN" in a and "payload=83" in a, a)
    a = run("./L116")
    require("relative phase error" in a and "absolute phase error" in a and
            int(a.split("expirations=")[1]) >= 5, a)
    a = run("./L120")
    require("parent=P child=C" in a and "parent=C child=C" in a, a)
    a = run("./L121")
    require("alignment=" in a and "occupied=" in a, a)
    a = run("./L122")
    require("order 1 fails" in a and "all 16 pages recovered" in a, a)
    run("bash", "-ec", """
        mkdir -p root/inner
        printf X > root/item
        ln root/item root/inner/twin
        ln -s .. root/inner/back
    """)
    a = run("./L125", "root")
    rows = {line.split()[0]: line.split()[1:] for line in a.splitlines()}
    require(len(a.splitlines()) == 4 and rows["twin"] == rows["item"] and
            rows["back"][-1] == "link", a)
    a = run("./L127")
    require("logical reads=3 complete=3 live=0 prefix=ABCDEF" in a, a)
    a = run("./L128")
    require("hole, unwritten, data and rejection cases OK" in a, a)
    a = run("./L131")
    require("accepted=7 delivered=6 dropped=1 pending=0" in a, a)
    a = run("./L132")
    require("retired=196608 index wraps=3" in a, a)
    a = run("./L134")
    require("partitions=512 complete=2 truncated=1" in a, a)
    print("L101, L102, L105–109, L111–112, L116, L120–122, L125, L127–128, L131–132, L134: local probes OK. Guest labs excluded.")


if __name__ == "__main__":
    structure()
    if sys.argv[1:] == ["--probes"]:
        require(os.geteuid() != 0, "Run probes as an ordinary user.")
        with tempfile.TemporaryDirectory(prefix="lab space ", dir=here) as temp:
            probes(Path(temp))
    elif sys.argv[1:]:
        sys.exit("usage: python3 verify.py [--probes]")

#!/usr/bin/env python3
"""Turn a unibench program, already built by its own build system, into a libFuzzer target:
the program's main source is compiled again with main renamed (-Dmain=NAME; with
-fno-strict-return, as a C++ main may end without a return, which only main may), then the
program's own link command is replayed with that object in place of the original, the
project's fuzz target object and $LIB_FUZZING_ENGINE added, and $OUT/<fuzzer> as output.

    ub_relink.py cmake BUILD_DIR TARGET MAIN_SRC NAME FUZZER_OBJ OUTPUT
    ub_relink.py make  MAKE_DIR  BINARY OBJECT MAIN_SRC NAME FUZZER_OBJ OUTPUT

cmake: the compile command comes from BUILD_DIR/compile_commands.json (configure with
-DCMAKE_EXPORT_COMPILE_COMMANDS=ON), the link command from TARGET's link.txt.
make (automake/libtool or plain make): OBJECT is the main source's object as the Makefile
names it; it is rebuilt with CFLAGS/CXXFLAGS += -Dmain=NAME, then `make -n BINARY` prints the
link command.

Used by the ub-* projects' build.sh (OSS-Fuzz-gen fork, arm L of UnitFuzz); the same script
runs in OSS-Fuzz's image and in UnitFuzz's host build."""
import json, os, re, shlex, subprocess, sys
from pathlib import Path


def sh(cmd, cwd):
    print("+ (cd %s && %s)" % (cwd, cmd), flush=True)
    subprocess.run(cmd, shell=True, cwd=cwd, check=True)


def engine():
    return os.environ.get("LIB_FUZZING_ENGINE", "-fsanitize=fuzzer")


def cxx():
    return os.environ.get("CXX", "clang++")


def cmake(build, target, main_src, name, fz, out):
    build = Path(build).resolve()
    main_src = str(Path(main_src).resolve())
    cc = json.loads((build / "compile_commands.json").read_text())
    ent = [e for e in cc if str(Path(e["directory"], e["file"]).resolve()) == main_src]
    # one source can be compiled for several targets (fastText: fasttext-shared, -static, -bin)
    mine = [e for e in ent if f"CMakeFiles/{target}.dir/" in (e.get("output") or e.get("command", ""))]
    ent = mine or ent
    if not ent:
        sys.exit(f"ub_relink: {main_src} not in compile_commands.json")
    e = ent[0]
    args = e.get("arguments") or shlex.split(e["command"])
    i = args.index("-o")
    obj = args[i + 1]
    newobj = obj + ".ubmain.o"
    args[i + 1] = newobj
    args[1:1] = [f"-Dmain={name}", "-fno-strict-return"]
    sh(shlex.join(args), e["directory"])
    lt = [p for p in build.rglob(f"CMakeFiles/{target}.dir/link.txt")]
    if not lt:
        sys.exit(f"ub_relink: no link.txt for {target}")
    d = lt[0].parent.parent.parent
    link = shlex.split(lt[0].read_text().strip())
    # the main object as link.txt names it (relative to the link directory)
    rel = os.path.relpath(Path(e["directory"], obj).resolve(), d)
    # the renamed object by absolute path (Yosys links its driver's object library from another
    # directory), followed at once by the fuzz target and the engine: a library that also holds
    # the main object (fastText's libfasttext.a has main.cc.o) is then not searched for `main`
    absobj = str(Path(e["directory"], newobj).resolve())
    fzs = [str(Path(fz).resolve())] + shlex.split(engine())
    new = []
    for a in link:
        if a == rel or a == obj or (a.endswith("/" + Path(obj).name) and Path(d, a).resolve() == Path(e["directory"], obj).resolve()):
            new += [absobj] + fzs
        else:
            new.append(a)
    if absobj not in new:
        sys.exit(f"ub_relink: {obj} not on {target}'s link line")
    link = new
    j = link.index("-o")
    link[j + 1] = out
    link[0] = cxx()
    sh(shlex.join(link), d)


def make(mdir, binary, obj, main_src, name, fz, out):
    mdir = Path(mdir).resolve()
    o = mdir / obj
    for p in (o, o.with_suffix(".lo")):
        if p.exists():
            p.unlink()
    fl = f"-Dmain={name} -fno-strict-return"
    env = os.environ
    # UB_MAKE_ARGS: the variables the program's own build was made with (eprover: CC, OPTFLAGS,
    # BUILDFLAGS); UB_MAIN_VARS: the variables the rename goes into (default CFLAGS CXXFLAGS),
    # each given as its value in UB_MAKE_ARGS / the environment plus -Dmain=NAME.
    margs = shlex.split(env.get("UB_MAKE_ARGS", ""))
    given = dict(a.split("=", 1) for a in margs if "=" in a)
    mv = [f"{v}={given.get(v, env.get(v, ''))} {fl}" for v in env.get("UB_MAIN_VARS", "CFLAGS CXXFLAGS").split()]
    sh(shlex.join(["make", "V=1", obj] + [a for a in margs if a.split("=", 1)[0] not in
                                    env.get("UB_MAIN_VARS", "CFLAGS CXXFLAGS").split()] + mv), mdir)
    b = mdir / binary
    if b.exists():
        b.unlink()
    n = subprocess.run(["make", "-n", "V=1", binary] + margs, cwd=mdir, capture_output=True, text=True, check=True).stdout
    # the link command: the line that writes -o BINARY
    lines = [l for l in n.replace("\\\n", " ").splitlines() if re.search(r"(^|\s)-o\s+%s(\s|$)" % re.escape(binary), l)]
    if not lines:
        sys.exit(f"ub_relink: no link command for {binary} in `make -n`:\n{n}")
    link = shlex.split(lines[-1].strip().lstrip("@"))
    j = link.index("-o")
    link[j + 1] = out
    lt = "--mode=link" in link
    if lt:
        k = link.index("--mode=link")
        link = [a.replace("--tag=CC", "--tag=CXX") for a in link]
        link[k + 1] = cxx()
    else:
        link[0] = cxx()
    # the fuzz target and the engine right after the main object (see cmake); libtool passes -f
    # flags it knows, -Wc, passes the engine through as is
    fzs = [str(Path(fz).resolve())] + ["-Wc," + x if lt and x.startswith("-f") else x for x in shlex.split(engine())]
    names = {obj, Path(obj).name, str(o), Path(obj).with_suffix(".lo").name, str(Path(obj).with_suffix(".lo"))}
    i = next((i for i, a in enumerate(link) if a in names), None)
    link = link + fzs if i is None else link[:i + 1] + fzs + link[i + 1:]
    sh(shlex.join(link), mdir)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "cmake" and len(a) == 7:
        cmake(*a[1:])
    elif a[0] == "make" and len(a) == 8:
        make(*a[1:])
    else:
        sys.exit(__doc__)

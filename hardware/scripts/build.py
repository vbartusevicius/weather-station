"""Unified hardware & mechanical build, route, render, release and test pipeline."""

import argparse
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ALL_VARIANTS = ("v1",)


def has_module(name):
    try:
        __import__(name)
        return True
    except ImportError:
        return False


def run_eda(boards, *, fresh=False, do_release=False, do_test=False):
    sys.path.insert(0, str(REPO / "hardware/scripts"))
    import gen_circuits
    import pcbnew
    import release
    import render_board

    import layout

    if gen_circuits.main():
        sys.exit(1)
    os.chdir(REPO)
    variant = layout.VARIANT
    v = layout.SPEC["variants"][variant]
    target_boards = boards or (*v["boards"], *v.get("legacy_boards", ()))
    for b in target_boards:
        pcb_path = layout.stored_board_path(b)
        if fresh and pcb_path.exists():
            pcb_path.unlink()
        layout.sync(b)
        board = pcbnew.LoadBoard(str(pcb_path))
        if len(list(board.GetTracks())) == 0 or fresh:
            layout.route(b)
        layout.tidy_silk(b)
        render_board.render(b, "routed", placement=False)
    if do_release and release.main(target_boards):
        sys.exit(1)
    if do_test:
        subprocess.run([
            sys.executable, "-m", "pytest",
            "hardware/tests", "mechanical/tests/test_fit.py",
            "-q", "-p", "no:cacheprovider",
        ], cwd=REPO, check=True)


def run_cad(*, do_test=False):
    sys.path.insert(0, str(REPO / "mechanical/scripts"))
    import build_enclosure
    import drawings
    import fit_drawing
    import front_legend
    import render_assembly3d

    build_enclosure.export_parts(REPO / "mechanical/build" / build_enclosure.VARIANT)
    drawings.export_drawings(REPO / "mechanical/build" / build_enclosure.VARIANT)
    fit_drawing.main()
    front_legend.main()
    render_assembly3d.main()
    if do_test:
        subprocess.run([
            sys.executable, "-m", "pytest",
            "mechanical/tests/test_enclosure_probe.py", "mechanical/tests/test_print_rules.py", "mechanical/tests/test_print_meshes.py",
            "-q", "-p", "no:cacheprovider",
        ], cwd=REPO, check=True)


def docker_run(variant, service, cmd):
    # CI (GitHub sets CI=true): part checks use the committed JLCPCB snapshot instead of live requests (release.py)
    ci = ["-e", "JLC_LIVE=0"] if os.environ.get("CI") else []
    full = ["docker", "compose", "--profile", "hardware", "run", "--rm", "-T",
            "-e", f"HARDWARE_VARIANT={variant}", *ci, service, cmd]
    proc = subprocess.run(full, cwd=REPO, text=True, capture_output=True, check=False)
    for line in (proc.stdout + proc.stderr).splitlines():
        if not any(skip in line for skip in ("Container ", "platform (", "Debug: ", 'assert "Pgm')):
            print(f"[{variant} {service}] {line}")
    if proc.returncode != 0:
        raise RuntimeError(f"{variant} {service} failed (exit {proc.returncode})")


def run_variant_on_host(variant, args):
    run_all = not (args.eda or args.cad or args.release or args.test)
    board_arg = " ".join(args.boards)
    fresh_flag = " --fresh" if args.fresh else ""
    if args.eda or run_all:
        docker_run(variant, "eda", f"python3 hardware/scripts/build.py --in-eda{fresh_flag} {board_arg}".strip())
    if args.cad or run_all:
        docker_run(variant, "cad", "python3 hardware/scripts/build.py --in-cad")
    if args.release or run_all:
        docker_run(variant, "eda", f"python3 hardware/scripts/release.py {variant} {board_arg}".strip())
    if args.test or run_all:
        docker_run(variant, "eda",
                   "python3 -m pytest hardware/tests mechanical/tests/test_fit.py -q -p no:cacheprovider --tb=short")
        docker_run(variant, "cad",
                   "python3 -m pytest mechanical/tests/test_enclosure_probe.py mechanical/tests/test_print_rules.py mechanical/tests/test_print_meshes.py -q -p no:cacheprovider --tb=short")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("variants", nargs="*", help="v1 (or board names when inside a container)")
    parser.add_argument("--boards", nargs="*", default=[], help="subset of boards (e.g. main crown probe)")
    parser.add_argument("--eda", action="store_true", help="run circuit generation + layout/routing + board renders")
    parser.add_argument("--cad", action="store_true", help="run enclosure + drawings + 3D renders")
    parser.add_argument("--release", action="store_true", help="run release.py")
    parser.add_argument("--test", action="store_true", help="run EDA + CAD pytest suites")
    parser.add_argument("--firmware", action="store_true",
                        help="build the station firmware release (firmware.bin + usb-flash-firmware.bin)")
    parser.add_argument("--package", action="store_true",
                        help="package GitHub Release assets into dist/ via scripts/package_release.py")
    parser.add_argument("--fresh", action="store_true", help="re-place and re-route boards from scratch")
    parser.add_argument("--in-eda", action="store_true", help="run EDA steps directly inside the eda container")
    parser.add_argument("--in-cad", action="store_true", help="run CAD steps directly inside the cad container")
    args = parser.parse_args()

    if args.in_eda or has_module("pcbnew"):
        boards = [v for v in args.variants if v not in ALL_VARIANTS] or args.boards
        run_eda(boards, fresh=args.fresh, do_release=args.release, do_test=args.test)
        return
    if args.in_cad or has_module("cadquery"):
        run_cad(do_test=args.test)
        return

    only_non_hw = (args.firmware or args.package) and not (args.eda or args.cad or args.release or args.test)
    variants = [] if only_non_hw else ([v for v in args.variants if v in ALL_VARIANTS] or list(ALL_VARIANTS))
    if variants:
        with ThreadPoolExecutor(max_workers=len(variants)) as pool:
            futures = [pool.submit(run_variant_on_host, v, args) for v in variants]
            for f in futures:
                f.result()

    full = not (args.eda or args.cad or args.release or args.test or args.firmware or args.package)
    if args.firmware or full:
        subprocess.run([sys.executable, str(REPO / "station/scripts/release_firmware.py")], cwd=REPO, check=True)
    if args.package or full:
        subprocess.run([sys.executable, str(REPO / "scripts/package_release.py"), "--output", str(REPO / "dist")],
                       cwd=REPO, check=True)
    if args.test or full:
        subprocess.run(["docker", "compose", "--profile", "lint", "run", "--rm", "-T", "lint", "check", "."],
                       cwd=REPO, check=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Require the crash-safe Rust/LLVM branch coverage command shape."""

from __future__ import annotations

import argparse
import pathlib
import sys

DEFAULT_PATHS = (
    pathlib.Path(".github/workflows/coverage.yml"),
    pathlib.Path(".github/workflows/reborn-tests.yml"),
    pathlib.Path("scripts/ci/reborn-coverage-lane-run.sh"),
)
PINNED_BRANCH_TOOLCHAIN = "nightly-2026-10-07"
LLVM_VERSION = "23.1.3"
CARGO_LLVM_COV_VERSION = "0.9.4"
OBSOLETE_FLAGS = ("--ignore-rust-version", "RUSTC_BOOTSTRAP", "-Zcrate-attr=")


def logical_lines(text: str) -> list[str]:
    return text.replace("\\\n", " ").splitlines()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="*", type=pathlib.Path)
    args = parser.parse_args()
    paths = tuple(args.paths) or DEFAULT_PATHS
    exports: list[tuple[pathlib.Path, int, str]] = []
    toolchains: list[tuple[pathlib.Path, int, str]] = []
    installers: list[tuple[pathlib.Path, int]] = []
    failures: list[str] = []
    for path in paths:
        if not path.is_file():
            failures.append(f"branch coverage source is missing: {path}")
            continue
        source = path.read_text()
        if path.as_posix().endswith(".github/workflows/coverage.yml"):
            shipping_markers = (
                "cargo build --locked -p ironclaw --bin ironclaw",
                "cargo llvm-cov clean --profraw-only",
                'pytest "${reborn_e2e_tests[@]}"',
                "profraw_count=$(find target/ -name '*.profraw'",
            )
            marker_positions = [source.find(marker) for marker in shipping_markers]
            if any(position < 0 for position in marker_positions):
                failures.append(
                    f"{path}: shipping E2E coverage must build, clear build-time "
                    "profiles, run pytest, and then verify profraw discovery"
                )
            elif marker_positions != sorted(marker_positions):
                failures.append(
                    f"{path}: shipping E2E coverage must clear build-time profiles "
                    "after build and verify new profiles only after pytest"
                )
        for line_number, line in enumerate(logical_lines(source), start=1):
            stripped = line.strip()
            if stripped.startswith("toolchain: nightly-"):
                toolchain = stripped.removeprefix("toolchain: ")
                toolchains.append((path, line_number, toolchain))
                if toolchain != PINNED_BRANCH_TOOLCHAIN:
                    failures.append(
                        f"{path}:{line_number}: branch coverage must pin "
                        f"{PINNED_BRANCH_TOOLCHAIN} (LLVM {LLVM_VERSION}) for "
                        "Wasmtime and async generic branch mappings"
                    )
            if stripped == f"tool: cargo-llvm-cov@{CARGO_LLVM_COV_VERSION}":
                installers.append((path, line_number))
            for flag in OBSOLETE_FLAGS:
                if flag in stripped.split("#", 1)[0]:
                    failures.append(
                        f"{path}:{line_number}: remove obsolete compiler "
                        f"workaround {flag} and enforce dependency MSRVs"
                    )
            if (
                "cargo llvm-cov" in line
                and "--branch" in line
                and "--lcov" in line
            ):
                exports.append((path, line_number, line.strip()))
                if "--skip-functions" not in line:
                    failures.append(
                        f"{path}:{line_number}: branch LCOV export must use "
                        "--skip-functions because the gate consumes only line "
                        "and branch records"
                    )
                if "llvm-cov report" not in line:
                    _, _, test_args = line.partition(" test ")
                    cargo_args = test_args.partition(" -- ")[0].split()
                    if "--locked" not in cargo_args:
                        failures.append(
                            f"{path}:{line_number}: branch coverage must pass "
                            "--locked to the test subcommand"
                        )
    if not exports:
        failures.append("no branch LCOV exports discovered")
    if len(exports) != 4:
        failures.append(f"expected 4 branch LCOV exports, found {len(exports)}")
    if len(toolchains) != 4:
        failures.append(
            f"expected 4 pinned branch coverage toolchains, found {len(toolchains)}"
        )
    if len(installers) != 4:
        failures.append(
            f"expected 4 cargo-llvm-cov@{CARGO_LLVM_COV_VERSION} installer inputs, "
            f"found {len(installers)}"
        )
    if failures:
        print("\n".join(failures), file=sys.stderr)
        return 1
    print(
        f"Reborn branch coverage export check passed "
        f"({len(exports)} exports, {len(toolchains)} LLVM {LLVM_VERSION} toolchains, "
        f"{len(installers)} cargo-llvm-cov {CARGO_LLVM_COV_VERSION} installs)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

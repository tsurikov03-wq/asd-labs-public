"""Run the course benchmark and save every timed pass as JSON."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

SEED = 61483
SIZES = (4096, 8192, 16384, 32768, 65536, 131072)
METHODS = ("sort", "heap", "select")
WARMUPS = 3
RUNS = 7


def generate(generator, path, n, k, queries):
    utf8_env = dict(os.environ, PYTHONIOENCODING="utf-8")
    with path.open("wb") as stream:
        subprocess.run(
            [sys.executable, generator, str(n), str(SEED), "--queries",
             str(queries), "--k", str(k)],
            stdout=stream, env=utf8_env, check=True,
        )


def samples(solution, source, output, method, first_pivot=False, batch=True):
    def run(repeat):
        cmd = [sys.executable, solution]
        cmd.extend(["--bench", "--repeat", str(repeat)])
        if first_pivot:
            cmd.append("--first-pivot")
        cmd.extend(["--method", method, source, output])
        completed = subprocess.run(cmd, check=True, capture_output=True, text=True)
        return dict(pair.split("=", 1) for pair in completed.stderr.split())

    # Each observation measures a batch for better timer resolution.
    # Candidate restoration happens before the selection timer starts.
    repeat = 1
    while batch and float(run(repeat)["selection_ms"]) < 20.0:
        repeat *= 2

    for _ in range(WARMUPS):
        run(repeat)
    result = []
    for _ in range(RUNS):
        row = run(repeat)
        for key in row:
            row[key] = (float(row[key]) if key.endswith("_ms") or
                        key in ("load", "mean_chain") else int(row[key]))
        row["selection_per_query_ms"] = row["selection_ms"] / row["selections"]
        row["repeat"] = repeat
        result.append(row)
    return result


def measure_phases(solution, generator, source, output):
    results = []
    n = SIZES[-1]
    for k in (10, n // 10):
        generate(generator, source, n, k, 20)
        for method in METHODS:
            results.append({
                "n": n, "k": k, "method": method,
                "samples": samples(solution, source, output, method, batch=False),
            })
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("solution", type=Path)
    parser.add_argument("generator", type=Path)
    parser.add_argument("output_json", type=Path)
    args = parser.parse_args()
    solution = args.solution.resolve()
    generator = args.generator.resolve()

    results = {"seed": SEED, "warmups": WARMUPS, "runs": RUNS, "normal": [], "worst": []}
    with tempfile.TemporaryDirectory() as work:
        source = Path(work) / "bench.in"
        output = Path(work) / "bench.out"
        for n in SIZES:
            for series, k in (("fixed", 10), ("growing", n // 10)):
                generate(generator, source, n, k, 20)
                for method in METHODS:
                    row = {"series": series, "n": n, "k": k, "method": method}
                    row["samples"] = samples(solution, source, output, method)
                    results["normal"].append(row)
                print(f"{series} n={n} complete", flush=True)

        for n in (2048, 4096, 8192, 16384):
            k = n // 2
            for kind in ("ordinary", "equal"):
                if kind == "ordinary":
                    generate(generator, source, n, k, 1)
                else:
                    source.write_text(
                        f"K {k}\nTRAIN\n" + "ham || a b\n" * n + "QUERY\na b\n",
                        encoding="utf-8",
                    )
                for pivot in ("first", "median"):
                    row = {"kind": kind, "pivot": pivot, "n": n, "k": k}
                    row["samples"] = samples(
                        solution, source, output, "select", first_pivot=pivot == "first"
                    )
                    results["worst"].append(row)
            print(f"worst case n={n} complete", flush=True)

        results["phases"] = measure_phases(solution, generator, source, output)

    args.output_json.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

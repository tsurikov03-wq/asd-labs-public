"""Measure insertion followed by successful lookup on each dictionary."""
import argparse
import json
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter_ns

HW1 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HW1 / "src"))
from containers import ChainedHashTable, make_dictionary

SEED = 61483
SIZES = (1000, 2000, 4000, 8000, 16000, 32000, 64000, 100000)
IMPLEMENTATIONS = ("hash", "bst", "tree")
WARMUPS = 3
RUNS = 7
TIME_LIMIT_NS = 2_500_000_000


def keys(n):
    command = [sys.executable, HW1 / "keygen.py", "random", str(n), str(SEED)]
    return subprocess.check_output(command).splitlines()


def controlled_hash(_key):
    return 0


def measure_cycle(implementation, workload, entries):
    if workload == "bucket" and implementation == "hash":
        dictionary = ChainedHashTable(controlled_hash)
    else:
        dictionary = make_dictionary(implementation)
    insert = dictionary.insert
    find = dictionary.find
    clock = perf_counter_ns

    start = clock()
    for i, key in enumerate(entries):
        insert(key, i)
        if i % 128 == 0 and clock() - start > TIME_LIMIT_NS:
            return None
    insertion_done = clock()
    checksum = 0
    for i, key in enumerate(entries):
        checksum += find(key)
        if i % 128 == 0 and clock() - start > TIME_LIMIT_NS:
            return None
    end = clock()
    if checksum != len(entries) * (len(entries) - 1) // 2:
        raise RuntimeError("Unexpected checksum")
    if end - start > TIME_LIMIT_NS:
        return None
    if dictionary.size() != len(entries):
        raise RuntimeError("The generator did not produce distinct keys")
    return (insertion_done - start, end - insertion_done)


def measure(implementation, workload, entries):
    def batch(repeat):
        inserts = searches = 0
        for _ in range(repeat):
            result = measure_cycle(implementation, workload, entries)
            if result is None:
                return None
            insert, search = result
            inserts += insert
            searches += search
        return inserts, searches

    repeats = 1
    while True:
        probe = batch(repeats)
        if probe is None:
            return None
        if sum(probe) >= 20_000_000:
            break
        repeats *= 2

    for _ in range(WARMUPS):
        if batch(repeats) is None:
            return None

    samples = []
    for _ in range(RUNS):
        result = batch(repeats)
        if result is None:
            return None
        insert, search = result
        samples.append({
            "insert_ms": insert / repeats / 1e6,
            "find_ms": search / repeats / 1e6,
            "total_ms": (insert + search) / repeats / 1e6,
            "batch_ms": (insert + search) / 1e6,
        })
    return {"repeats_per_sample": repeats, "samples": samples}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = {
        "python": platform.python_version(),
        "seed": SEED,
        "warmups": WARMUPS,
        "runs": RUNS,
        "cutoff_ms": TIME_LIMIT_NS / 1e6,
        "rows": [],
    }
    stopped = []
    for n in SIZES:
        random_keys = keys(n)
        ordered_keys = sorted(random_keys)
        for workload, entries in (("random", random_keys), ("sorted", ordered_keys),
                                  ("bucket", random_keys)):
            for implementation in IMPLEMENTATIONS:
                label = (workload, implementation)
                row = {"workload": workload, "implementation": implementation, "n": n}
                if label in stopped:
                    row["status"] = "skipped"
                else:
                    measurements = measure(implementation, workload, entries)
                    if measurements is None:
                        stopped.append(label)
                        row["status"] = "cutoff"
                    else:
                        row.update(measurements)
                        row["status"] = "complete"
                data["rows"].append(row)
                print(workload, implementation, n, row["status"], flush=True)
        args.output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

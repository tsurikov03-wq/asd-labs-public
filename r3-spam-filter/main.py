import argparse
from pathlib import Path
import re
import sys
from time import perf_counter_ns

from hash_table import HashTable, djb2
from neighbors import choose_neighbors


WORDS = re.compile(rb"(?:[a-zA-Z0-9]|\xd0[\x81\x90-\xbf]|\xd1[\x80-\x8f\x91])+")
HEADER = re.compile(rb"K[ \t\r\v\f]+([0-9]+)")
EDGE = b" \t\r\n"


def words(text):
    for match in WORDS.finditer(text):
        word = match[0]
        if word.isascii():
            yield word.lower()
        else:
            yield word.decode("utf-8").lower().encode("utf-8")


def sorted_unique(ids):
    ids.sort()
    if not ids:
        return ids
    write = 1
    for read in range(1, len(ids)):
        if ids[read] != ids[write - 1]:
            ids[write] = ids[read]
            write += 1
    del ids[write:]
    return ids


def query_words(text, dictionary):
    known = []
    unknown = HashTable(djb2)
    for word in words(text):
        index = dictionary.find(word)
        if index is None:
            unknown.get_or_add(word)
        else:
            known.append(index)
    sorted_unique(known)
    return known, len(known) + unknown.size


def distance(train, query, query_size):
    train_count = len(train)
    known_count = len(query)
    i = j = 0
    result = train_count + query_size
    while i < train_count and j < known_count:
        a, b = train[i], query[j]
        if a < b:
            i += 1
        elif a > b:
            j += 1
        else:
            i += 1
            j += 1
            result -= 2
    return result


def error(output, number, name):
    output.write(b"ERROR %d %s\n" % (number, name))


def read_header(lines, output):
    number = k = 0
    for number, line in lines:
        if not line:
            continue
        if k:
            if line == b"TRAIN":
                return k
        else:
            header = HEADER.fullmatch(line)
            if header:
                digits = header[1].lstrip(b"0")
                if 1 <= len(digits) <= 10:
                    k = int(digits)
                    if k <= 1_000_000_000:
                        continue
        error(output, number, b"bad_header")
        return 0
    error(output, number + 1, b"bad_header")
    return 0


def write_prediction(output, number, neighbors, labels, votes):
    if not neighbors:
        output.write(b"Q %d -\n" % number)
        return
    for _, _, label in neighbors:
        votes[label] += 1
    # max returns the first matching item in case of a tie.
    winner = max((label for _, _, label in neighbors), key=votes.__getitem__)
    parts = [b"Q %d %s" % (number, labels[winner])]
    for dist, line, label in neighbors:
        votes[label] = 0
        parts.append(b"%d:%d" % (line, dist))
    output.write(b" ".join(parts) + b"\n")


def number_lines(source, diagnostics):
    if not diagnostics:
        for i, line in enumerate(source, 1):
            yield i, line.strip(EDGE)
        return

    i = 0
    while True:
        start = perf_counter_ns()
        line = source.readline()
        diagnostics["read_ms"] += perf_counter_ns() - start
        if not line:
            break
        i += 1
        yield i, line.strip(EDGE)


def solve(source, output, args):
    diagnostics = None
    if args.bench:
        diagnostics = dict.fromkeys(
            ("read_ms", "dictionary_ms", "query_words_ms", "distances_ms", "selection_ms"),
            0,
        )
        total_start = perf_counter_ns()
    lines = number_lines(source, diagnostics)
    k = read_header(lines, output)
    if not k:
        return

    dictionary = HashTable(djb2)
    training = []
    labels = []
    label_ids = {}

    for number, line in lines:
        if not line:
            continue
        if line == b"QUERY":
            break
        label, separator, text = line.partition(b"||")
        label = label.strip(EDGE)
        if not separator or not label or b" " in label or b"\t" in label:
            error(output, number, b"bad_train_line")
            continue
        start = perf_counter_ns() if diagnostics is not None else 0
        label_id = label_ids.get(label)
        if label_id is None:
            label_id = len(labels)
            label_ids[label] = label_id
            labels.append(label)
        indices = sorted_unique([dictionary.get_or_add(word) for word in words(text)])
        training.append((number, indices, label_id))
        if diagnostics is not None:
            diagnostics["dictionary_ms"] += perf_counter_ns() - start

    votes = [0] * len(labels)
    checksum = selections = 0
    for query_number, line in enumerate((line for _, line in lines if line), 1):
        start = perf_counter_ns() if diagnostics is not None else 0
        query, size = query_words(line, dictionary)
        if diagnostics is not None:
            diagnostics["query_words_ms"] += perf_counter_ns() - start
            start = perf_counter_ns()
        candidates = []
        previous = None
        previous_distance = 0
        for number, indices, label in training:
            if indices != previous:
                previous = indices
                previous_distance = distance(indices, query, size)
            candidates.append((previous_distance, number, label))
        if diagnostics is not None:
            diagnostics["distances_ms"] += perf_counter_ns() - start
            for _ in range(args.repeat):
                state = candidates.copy() if args.repeat > 1 else candidates
                start = perf_counter_ns()
                neighbors = choose_neighbors(state, k, args.method, args.first_pivot)
                diagnostics["selection_ms"] += perf_counter_ns() - start
                selections += 1
                if neighbors:
                    checksum += neighbors[0][1] + neighbors[-1][0]
        else:
            neighbors = choose_neighbors(candidates, k, args.method)
        write_prediction(output, query_number, neighbors, labels, votes)

    if diagnostics is not None:
        output.flush()
        diagnostics["total_ms"] = perf_counter_ns() - total_start
        times = {key: value / 1e6 for key, value in diagnostics.items()}
        stats = dictionary.stats()
        stats["checksum"] = checksum
        stats["selections"] = selections
        stats["train"] = len(training)
        stats["train_bytes"] = sys.getsizeof(training) + sum(
            sys.getsizeof(row) + sys.getsizeof(row[1]) for row in training
        )
        print(" ".join(f"{key}={value}" for key, value in (times | stats).items()), file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description="k-nearest-neighbor spam filter")
    parser.add_argument("--method", choices=("sort", "heap", "select"), required=True)
    parser.add_argument("--bench", action="store_true")
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--first-pivot", action="store_true")
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.repeat < 1 or (args.repeat != 1 and not args.bench):
        parser.error("--repeat requires --bench and a positive integer")
    if args.first_pivot and (not args.bench or args.method != "select"):
        parser.error("--first-pivot requires --bench --method select")
    try:
        if args.output.exists() and args.input.samefile(args.output):
            parser.error("input and output refer to the same file")
        with args.input.open("rb") as source, args.output.open("wb") as output:
            solve(source, output, args)
    except (OSError, MemoryError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

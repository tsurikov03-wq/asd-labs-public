import argparse
from pathlib import Path
import sys

from containers import make_dictionary


def valid_key(key):
    return 1 <= len(key) <= 256 and all(byte > 0x20 and byte != 0x7F for byte in key)


def parse_value(token):
    negative = token.startswith(b"-")
    digits = token[1:] if negative else token
    if not digits.isdigit():
        return None
    digits = digits.lstrip(b"0") or b"0"
    if len(digits) > 19:
        return None
    value = int(digits)
    if value > (1 << 63) - (not negative):
        return None
    return -value if negative else value


def execute(lines, output, dictionary):
    for line in lines:
        tokens = line.split(None, 3)
        if not tokens:
            continue
        command = tokens[0]
        if len(tokens) == 1:
            if command == b"SIZE":
                output.write(b"%d\n" % dictionary.size())
                continue
            if command == b"DUMP":
                output.write(b"DUMP %d\n" % dictionary.size())
                for key, value in dictionary.items():
                    output.write(b"%s %d\n" % (key, value))
                continue

        if len(tokens) in (2, 3) and valid_key(tokens[1]):
            key = tokens[1]
            if len(tokens) == 3 and command == b"INSERT":
                value = parse_value(tokens[2])
                if value is not None:
                    output.write(b"NEW\n" if dictionary.insert(key, value) else b"UPDATED\n")
                    continue
            if len(tokens) == 2 and command == b"FIND":
                value = dictionary.find(key)
                output.write(b"NOT_FOUND\n" if value is None else b"%d\n" % value)
                continue
            if len(tokens) == 2 and command == b"ERASE":
                output.write(b"ERASED\n" if dictionary.erase(key) else b"ABSENT\n")
                continue
        output.write(b"BAD\n")


def main():
    parser = argparse.ArgumentParser(description="Three implementations of a dictionary")
    parser.add_argument("--impl", required=True, choices=("hash", "bst", "tree"))
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.output.exists() and args.input.samefile(args.output):
            parser.error("input and output refer to the same file")
        with args.input.open("rb") as source, args.output.open("wb") as output:
            execute(source, output, make_dictionary(args.impl))
    except (OSError, MemoryError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

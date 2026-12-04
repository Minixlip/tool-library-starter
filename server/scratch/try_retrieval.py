"""Print the best matching catalogue records for each command-line question."""

import argparse

from dotenv import load_dotenv

from retrieval import build_store, retrieve


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("questions", nargs="+")
    args = parser.parse_args()
    load_dotenv()
    build_store()
    for question in args.questions:
        matches = retrieve(question)
        ranking = " | ".join(f'{entry["tool"]["name"]} {entry["score"]:.3f}' for entry in matches)
        print(f"\n{question}\n  -> {ranking}")


if __name__ == "__main__":
    main()

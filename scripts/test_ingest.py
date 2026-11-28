"""Quickly inspect extracted PDF chunks."""
import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.ingest import load_chunks


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path, help="Path to a PDF file")
    args = parser.parse_args()

    chunks = load_chunks(args.pdf)
    print(f"Chunks: {len(chunks)}")
    for index, chunk in enumerate(chunks[:5], start=1):
        print(f"\nChunk {index} (page {chunk['page']}):")
        print(chunk["text"])


if __name__ == "__main__":
    main()

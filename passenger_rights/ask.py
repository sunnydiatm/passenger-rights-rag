"""Ask a question: uv run -m passenger_rights.ask "Can I get a refund?" """

import sys

from passenger_rights.answer import answer
from passenger_rights.model import openrouter
from passenger_rights.search import load_search


def main() -> None:
    """Print the answer and its citations."""
    result = answer(" ".join(sys.argv[1:]), load_search(), openrouter)
    print(f"\n{result.text}\n")
    for piece in result.citations:
        print(f"§ {piece.section} {piece.title}\n{piece.url}\n")


if __name__ == "__main__":
    main()

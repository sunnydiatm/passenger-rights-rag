"""Ask a question: uv run -m passenger_rights.ask "Can I get a refund?" """

import sys

from passenger_rights.answer import answer
from passenger_rights.model import ask_model
from passenger_rights.search import load_search


def main() -> None:
    """Print the answer and its citations."""
    question = " ".join(sys.argv[1:])
    result = answer(question, load_search(), ask_model, fall_back=True)
    print(f"\n{result.text}\n")
    for piece in result.citations:
        print(f"§ {piece.section} {piece.title}\n{piece.url}\n")


if __name__ == "__main__":
    main()

"""Save a dated copy of the rules from the official eCFR site."""

import httpx

from passenger_rights.rules import AS_OF, PARTS, RULES


def main() -> None:
    """Download each part as XML."""
    for part in PARTS:
        response = httpx.get(
            f"https://www.ecfr.gov/api/versioner/v1/full/{AS_OF}/title-14.xml",
            params={"part": part},
            timeout=60,
        )
        response.raise_for_status()
        (RULES / f"{part}.xml").write_bytes(response.content)
        print(f"Saved part {part}")


if __name__ == "__main__":
    main()

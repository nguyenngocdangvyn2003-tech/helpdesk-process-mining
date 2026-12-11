"""Download the Helpdesk event log from 4TU.ResearchData and verify its checksum.

Source: Polato, M. (2017). Dataset belonging to the help desk log of an Italian Company.
University of Padova. https://doi.org/10.4121/uuid:0c60edf1-6f83-4e75-9367-4c63b3e9d5bb

The raw file is not committed to this repository (4TU terms of use); run
    python data/download_data.py
to fetch it into data/raw/.
"""
import hashlib
import urllib.request
from pathlib import Path

BASE = "https://data.4tu.nl/file/94ee26c8-78f6-4387-b32b-f028f2103a2c/"
FILES = {
    "finale.csv": ("697ff9af-fca0-4363-bd84-e81735d27e9f", "a91d74377c55be5cbdfda05dae69db30"),
    "readme.txt": ("f54cfe15-8a07-4b02-8ea9-b0c88091e5f9", "7bac3ba6d5b06e851e65a9072d38dace"),
}
RAW = Path(__file__).resolve().parent / "raw"


def md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for name, (file_id, checksum) in FILES.items():
        target = RAW / name
        if target.exists() and md5(target) == checksum:
            print(f"✓ {name} already present")
            continue
        print(f"↓ downloading {name} …")
        urllib.request.urlretrieve(BASE + file_id, target)
        if md5(target) != checksum:
            target.unlink()
            raise SystemExit(f"Checksum mismatch for {name}, file removed.")
        print(f"✓ {name} verified")


if __name__ == "__main__":
    main()

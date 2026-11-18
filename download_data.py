"""Download and verify the seven Enterprise ATT&CK snapshots."""
import argparse
import hashlib
import shutil
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen


SHA256 = {
    "8.2": "8af8ba82d52c2735b1ae6804ab4f2cb8812121d8cdc37e5523ffba671d9ea69b",
    "10.1": "0a999035f26f4326ad670ec51727014fd42c21fca4bda4be784ac6ad0510fcb6",
    "12.1": "e84679af4bc46bba2ba92f60182101f146d5b966898e47924de7321e6bffeaa1",
    "14.1": "13af7514ad1bcb59deba6b6b46571168544bbe674eb52f41361916bb1cd9c3d6",
    "16.1": "8423d8dac3fc2feb825bb07d26e5f5d905e08a88f6fe4652cc20834cbe982813",
    "18.1": "f857d8f78f2f0c0b7db321a711a39fba98546c1e3076a657684850c83d0962fb",
    "20.0": "2339a3c36353d5ee2c07e98af3fafbf00761e0e3979ede06402657445b7b4278",
}
VERSIONS = tuple(SHA256)
RAW_DIR = Path("data/raw")
BASE_URL = "https://raw.githubusercontent.com/mitre-attack/attack-stix-data/master/enterprise-attack/"


def snapshot_name(version):
    return f"enterprise-attack-{version}.json"


def verify_snapshot(path, version):
    with path.open("rb") as source:
        observed = hashlib.file_digest(source, "sha256").hexdigest()
    if observed != SHA256[version]:
        raise ValueError(f"{path.name} SHA-256 mismatch (got {observed})")
    return observed


def download_snapshot(directory, version):
    destination = directory / snapshot_name(version)
    if destination.is_file():
        try:
            verify_snapshot(destination, version)
        except ValueError:
            print(f"Re-downloading {destination.name} after checksum mismatch.")
        else:
            print(f"Verified cached {destination.name}")
            return

    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=directory, suffix=".part", delete=False) as output:
            temporary = Path(output.name)
            with urlopen(BASE_URL + destination.name, timeout=120) as response:
                shutil.copyfileobj(response, output)
        verify_snapshot(temporary, version)
        temporary.replace(destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    print(f"Downloaded and verified {destination.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=RAW_DIR)
    parser.add_argument("--versions", nargs="+", choices=VERSIONS, default=VERSIONS)
    args = parser.parse_args()
    args.raw.mkdir(parents=True, exist_ok=True)
    failed = []
    for version in args.versions:
        try:
            download_snapshot(args.raw, version)
        except (OSError, ValueError) as error:
            failed.append(version)
            print(f"ATT&CK {version}: {error}", file=sys.stderr)
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())

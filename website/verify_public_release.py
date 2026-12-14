"""Verify the reviewed public releases against the approved Pages source."""
import argparse
import subprocess
from urllib.error import URLError

from catalog import VerificationError, load_inventory, verify_downloads, verify_inventory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("website_source", help="Exact SHA of current protected main")
    parser.add_argument("--verify-artifacts", action="store_true", help="Also verify downloaded bytes and attestations")
    args = parser.parse_args()
    try:
        releases = load_inventory()
        verify_inventory(args.website_source, releases)
        if args.verify_artifacts:
            verify_downloads(releases)
    except (VerificationError, URLError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Release verification failed: {error}\n")
    print(f"Verified website source {args.website_source} and {len(releases)} published release records")
    for row in releases:
        print(f"{row['tag']} {row['commit']} ({len(row['assets'])} assets)")
    if args.verify_artifacts:
        print("Verified current Kezunor download bytes, manifests and GitHub attestations")


if __name__ == "__main__":
    main()

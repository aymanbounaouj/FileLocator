"""Smoke-test the real update feed before or after a repository rename."""
import argparse
import json
from time import monotonic

from filelocator import updates
from filelocator.identity import __version__


def verify(slug):
    expected_url = f"https://github.com/{updates.REPOSITORY_OWNER}/{slug}"
    repo = updates.request_json(updates.REPOSITORY_API, lambda: False, monotonic() + updates.CHECK_TIMEOUT)
    assert updates._repository_route(repo) == expected_url, "Repository ID resolves to an unexpected slug"

    receipts = {}
    for system, machine, kinds in (
        ("Windows", "AMD64", ["installer", "portable"]),
        ("Linux", "x86_64", ["package"]),
        ("Darwin", "arm64", ["package"]),
    ):
        target = updates.platform_assets(system, machine)
        result = updates.check_updates("preview", installed="0.3.0rc1", target=target)
        assert result.state == "available", (system, result.state)
        assert result.release.page == f"{expected_url}/releases/tag/v0.3.0-rc.2"
        assert str(result.release.version) == "0.3.0rc2"
        assert [asset.kind for asset in result.release.assets] == kinds
        assert all(asset.name.startswith("FileLocator-") for asset in result.release.assets)
        receipts[system] = [asset.name for asset in result.release.assets]

    target = updates.platform_assets("Windows", "AMD64")
    stable = updates.check_updates("stable", installed="0.3.0rc1", target=target)
    current = updates.check_updates("preview", installed=__version__, target=target)
    assert stable.state == current.state == "up_to_date"
    print(json.dumps({"repository_id": repo["id"], "repository": repo["full_name"], "preview_rc2": receipts,
                      "stable_from_rc1": stable.state, "preview_from_candidate": current.state}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expect-slug", required=True, choices=("FileLocator", "Dossavio"))
    verify(parser.parse_args().expect_slug)

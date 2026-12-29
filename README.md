# sekoia-automation-models

Standalone Pydantic models shared across Sekoia services and the `sekoia-automation-sdk`.

The package currently exposes the OCSF asset-connector models under
`sekoia_automation_models.ocsf`. Its only runtime dependency is `pydantic`, so
services can consume the models without pulling the full automation SDK.

## Install

```bash
pip install sekoia-automation-models
```

## Usage

```python
from sekoia_automation_models.ocsf.software import SoftwareEnrichmentObject
```

## Asset identifiers

`sekoia_automation_models.identifiers` writes a raw value as the identifiers of a machine or an
account, the same way for every source. Each function returns a list, strongest first, and an
empty list when the value identifies nothing (a placeholder such as `unknown`, a loopback name,
an IP address, a machine account, a shared account without its domain or machine, a well-known
SID).

```python
from sekoia_automation_models.identifiers import (
    account_identifiers,
    host_identifiers,
    sid_identifiers,
    upn_identifiers,
)
from sekoia_automation_models.ocsf.user import AccountTypeId

host_identifiers("SRV-01.corp.local")
# [Identifier("fqdn", "srv-01.corp.local"), Identifier("hostname", "srv-01"),
#  Identifier("hostname", "srv-01.corp.local", legacy=True)]

host_identifiers("srv-01", "corp.example")
# [Identifier("fqdn", "srv-01.corp.example"), Identifier("hostname", "srv-01")]

account_identifiers("CORP\\JDoe")
# [Identifier("username", "jdoe"), Identifier("username", "corp\\jdoe", legacy=True)]

account_identifiers("root", host="SRV-01.corp.example")
# [Identifier("username", "srv-01\\root")]

account_identifiers("support@corp.example")
# [Identifier("email", "support@corp.example", generic=True)]

sid_identifiers("S-1-5-21-1500703765-3354019915-535386580-1662")
# [Identifier("sid", "s-1-5-21-1500703765-3354019915-535386580-1662")]

upn_identifiers("JDoe@corp.local", AccountTypeId.LDAP_ACCOUNT)
# [Identifier("upn", "jdoe@corp.local")]
```

An identifier marked `legacy` is the form the value had before these rules: look it up after the
others, to find assets stored under it. One marked `generic` is real but shared by many objects.
`CATALOG` describes each type: its asset type, whether it is strong evidence, whether an event may
create an asset from it, and the OCSF and ECS fields it is read from.

`split_hostname`, `build_fqdn` and `normalize_sid` are unchanged.

## Development

```bash
uv sync
uv run ruff check .
uv run mypy
uv run pytest
```

## Releasing

Every pull request that changes the package is released once merged. A change to the package is a
change to any file in `sekoia_automation_models/`, or to the package metadata in `pyproject.toml`
(the `[project]` table, e.g. the dependencies, `[build-system]` or `[tool.hatch]`). Such a pull
request must:

1. bump `version` in `pyproject.toml`, following [Semantic Versioning](https://semver.org/spec/v2.0.0.html),
   and run `uv lock` to update `uv.lock`;
2. add a `## X.Y.Z` section for this version to `CHANGELOG.md` (optionally `## X.Y.Z - YYYY-MM-DD`),
   describing the changes.

The `Check version bump` job fails until both are done. Pull requests that only change tests, CI,
documentation or tooling configuration don't need a new version.

When a pull request is merged to `main` with a new version, the `Release` workflow publishes the
version to PyPI, then creates the `vX.Y.Z` tag and the GitHub release, with the changelog section
as release notes. If a release fails, re-run the failed jobs of its `Release` run.

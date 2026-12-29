# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased

## 1.12.0

### Added

- `cloud_instance_identifiers` writes the ID of an AWS, Azure or GCP instance as a `cloud_instance_id` identifier, in lower case, and returns nothing for a value that has none of their forms. `cloud_instance_id` joins `CATALOG` as a strong host identifier, read from `device.instance_uid`, that never creates an asset on its own.

## 1.11.0

### Added

- `upn_identifiers` writes the user principal name (UPN) of a directory account as a `upn` identifier, in lower case, and returns nothing for an account outside a directory or for a name that is a plain login. `upn` joins `CATALOG` as a strong account identifier, read from `user.account.name`, that never creates an asset on its own. The documentation of `Account` tells connectors to send the UPN there.

## 1.10.0

### Added

- `serial_identifiers` writes the serial number of a machine as a `serial` identifier, in lower case, and returns nothing for a placeholder firmware writes (`To Be Filled By O.E.M.`, `Default string`, `0`...), a value shorter than four characters or one that repeats a single character. `serial` joins `CATALOG` as a strong host identifier, read from `device.hw_info.serial_number`, that never creates an asset on its own.
- `Cloud`, the OCSF cloud object (provider, account, region, zone, project), and an optional `cloud` on `DeviceOCSFModel` and `VulnerabilityOCSFModel`, so connectors can send the cloud account a cloud instance ID belongs to.

## 1.9.0

### Added

- `Device` takes the `hw_info` object of OCSF (`DeviceHardwareInfo`, with the `serial_number` of the device) and `instance_uid`, the ID of a cloud instance, so connectors can send the serial number and the instance ID asset merging matches on.

## 1.8.0

### Added

- `account_identifiers` takes the `domain` and the `host` of an account and gives a shared account, such as `administrator`, `postgres` or `test`, a username written `scope\name`, where the scope is the prefix of its login, else its domain, else the short name of its machine. A prefix or a domain that names the machine is written as its short name, and a login that says it is local (`.`, `BUILTIN`, `NT SERVICE`…) takes the machine. Without a scope it still gives nothing, and so does an identity of the system such as `SYSTEM`. `CORP\administrator`, which gave nothing, now gives `corp\administrator`.
- `account_type` returns `UserTypeId.SYSTEM` for a built-in account or the account of a daemon. `BUILT_IN_ACCOUNTS`, `DAEMON_ACCOUNTS`, `SYSTEM_IDENTITIES` and `PSEUDO_SCOPES` list the names behind these rules.
- `identifiers` module: `host_identifiers`, `account_identifiers`, `email_identifiers` and `sid_identifiers` write a raw value as the asset identifiers every source should agree on, in lower case and strongest first, and return nothing for a placeholder, a loopback name, an IP address, a machine account or a well-known SID. A dotted host name gives its short name and its full name, whatever its suffix. The previous form of a value comes last, marked `legacy`, so assets stored under it are still found. `CATALOG` describes the five identifier types.

## 1.7.0

### Added

- `build_fqdn` returns the FQDN of a device from its hostname and domain in lower case, keeps a hostname that already ends with the domain, and returns `None` for a NetBIOS domain, a hostname qualified with another domain or an invalid name, so connectors and the asset management API build the same FQDN.
- `split_hostname` returns `(None, None)` for a placeholder hostname such as `unknown` or `localhost`, which unrelated devices share.

## 1.6.0

### Added

- `normalize_sid` returns the SID of a domain account or an Entra ID object in upper case, and `None` for a placeholder, a GUID, a well-known SID or a built-in account, so connectors and the asset management API keep the same SIDs.

## 1.5.0

### Added

- `split_hostname` returns the `(hostname, domain)` pair the asset management API accepts: a fully qualified name is split on its first label, an unusable name gives `(None, None)`.

## 1.4.0

### Added

- Add `batch_push_interval` to `DefaultAssetConnectorConfiguration` to configure the delay between consecutive asset batch pushes; it defaults to `0` (no delay).
- Add `max_assets_per_cycle` to `DefaultAssetConnectorConfiguration` so asset connectors can declare a per-cycle asset cap. `0` (the default) declares an unlimited cap; enforcement requires SDK support.
- `last_used_file_name` on `SoftwareEnrichmentObject`: the name of the application's binary that ran last, reported by the endpoint agent together with its hashes.

## 1.3.0

### Added

- `purl` (Package URL) on `SoftwarePackage`, as in the OCSF `package` object, and on `SoftwareEnrichmentObject` so the endpoint agent can report it.

## 1.2.0

### Added

- Improve ocsf models (`User`, `Vulnerability`) with new fields.
- Add unit test to validate the models (`User`, `Vulnerability`).
- Add instructions for PR review to validate the models against the OCSF JSON schemas.

## 1.1.0

### Added

- `connector` module with the asset-connector models (`AssetItem`, `AssetList`, `DefaultAssetConnectorConfiguration`) extracted from `sekoia-automation-sdk`.

## 1.0.0

### Added

- Initial package with the OCSF asset-connector Pydantic models extracted from `sekoia-automation-sdk`.

"""
Asset identifiers: one way to write a raw value as the identifier of a machine or an
account.

Every function returns the identifiers of a value, strongest first, and an empty list
when the value identifies nothing, except `account_type`, which tells the type of an
account from its login. None raises, whatever the type of the value.
Values are in lower case and in their Unicode compatibility form (NFKC), without
invisible format characters; a value holding a control character is refused. An
identifier marked `legacy` is the form the value had before these rules: it is only
there to find assets stored under it.
"""

import ipaddress
import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal

from sekoia_automation_models.ocsf.user import AccountTypeId, UserTypeId
from sekoia_automation_models.sid import normalize_sid

PLACEHOLDERS = frozenset(
    {
        "not-found",
        "not-available",
        "not available",
        "none",
        "<unknown>",
        "unknown",
        "unset",
        "n/a",
        "nan",
        "null",
        "(null)",
        "undefined",
        "empty",
        "-",
    }
)

# Values firmware writes in place of a serial number it does not know, in lower case
PLACEHOLDER_SERIAL_NUMBERS = frozenset(
    {
        "0123456789",
        "123456789",
        "chassis serial number",
        "default string",
        "invalid",
        "none",
        "not applicable",
        "not specified",
        "o.e.m.",
        "oem",
        "serial number",
        "system serial number",
        "to be filled by o.e.m.",
        "to be filled by oem",
    }
)
_MIN_SERIAL_LENGTH = 4

LOOPBACK_HOSTNAMES = frozenset(
    {
        "localhost",
        "localhost.localdomain",
        "localhost4",
        "localhost4.localdomain4",
        "localhost6",
        "localhost6.localdomain6",
        "ip6-localhost",
        "ip6-loopback",
    }
)

PSEUDO_DOMAINS = frozenset({"local", "localdomain", "lan", "home"})

GENERIC_MAILBOXES = frozenset(
    {
        "admin",
        "administrator",
        "contact",
        "helpdesk",
        "info",
        "it",
        "no-reply",
        "noreply",
        "postmaster",
        "root",
        "security",
        "support",
    }
)

BUILT_IN_ACCOUNTS = frozenset(
    {
        "root",
        "admin",
        "administrator",
        "administrateur",
        "guest",
        "invité",
        "defaultaccount",
        "wdagutilityaccount",
        "krbtgt",
    }
)

DAEMON_ACCOUNTS = frozenset(
    {
        "defaultapppool",
        "www-data",
        "postgres",
        "nobody",
        "mysql",
        "backup",
        "iusr",
        "mail",
        "postfix",
        "oracle",
        "sshd",
        "mssqlserver",
        "ftp",
    }
)

SYSTEM_IDENTITIES = frozenset(
    {
        "system",
        "système",
        "service local",
        "local service",
        "service réseau",
        "network service",
        "anonymous logon",
    }
)

SHARED_USERNAMES = (
    BUILT_IN_ACCOUNTS
    | DAEMON_ACCOUNTS
    | SYSTEM_IDENTITIES
    | frozenset(
        {
            "anonymous",
            "app",
            "application",
            "centos",
            "debian",
            "info",
            "linux",
            "noreply",
            "redhat",
            "scanner",
            "service",
            "test",
            "ubuntu",
            "user",
            "windows",
        }
    )
)

PSEUDO_SCOPES = frozenset(
    {
        "nt authority",
        "autorite nt",
        "autorité nt",
        "builtin",
        "nt service",
        "iis apppool",
        "window manager",
        "font driver host",
        "nt virtual machine",
        "workgroup",
    }
)

_SCOPED_USERNAMES = SHARED_USERNAMES - SYSTEM_IDENTITIES
_SYSTEM_ACCOUNTS = BUILT_IN_ACCOUNTS | DAEMON_ACCOUNTS

USER_FIELD_GROUPS = (
    "user",
    "client.user",
    "destination.user",
    "process.attested_user",
    "process.real_user",
    "process.saved_user",
    "process.user",
    "server.user",
    "source.user",
    "user.changes",
    "user.effective",
    "user.target",
)

# The accounts whose OCSF name is their UPN: OCSF has no field for it, and the name of
# any other account is a login or an email
UPN_ACCOUNT_TYPES = (
    AccountTypeId.LDAP_ACCOUNT,
    AccountTypeId.WINDOWS_ACCOUNT,
    AccountTypeId.AZURE_AD_ACCOUNT,
)

_MAX_RAW_LENGTH = 2048
_MAX_NAME_BYTES = 255
_MAX_FQDN_LENGTH = 253
_MAX_EMAIL_LENGTH = 254
_NETBIOS_NAME_LENGTH = 15

_REFUSED_CATEGORIES = frozenset({"Cc", "Cs", "Co", "Cn"})
_IDEOGRAPHIC_STOP = "\u3002"
_MAILBOX_FORBIDDEN = frozenset('\\:/<>()[],;"')

_EMAIL = re.compile(r"[^@\s]+(?<!\$)@[^@\s]+\.\w[\w-]+")
_CLOUD_SERVICE_ACCOUNT = re.compile(
    r"(service-\d+@gcp-sa-[a-z0-9-]+\.iam|[^@]+@system)\.gserviceaccount\.com"
)
_HOSTNAME = re.compile(rb"[a-z0-9-_.]+")
_LABEL = rb"[a-z0-9]([a-z0-9-]*[a-z0-9])?"
_FQDN = re.compile(rb"%s(\.%s)+" % (_LABEL, _LABEL))
_MACHINE_ACCOUNT = re.compile(r"\$(@.*)?$")
_EPHEMERAL_ACCOUNT = re.compile(
    r"dwm-\d+|umfd-\d+|sshd_\d+|lenovo_tmp_.*|defaultuser\d+|s-1-\d+(-\d+)+"
    r"|urn:forms:(anonymous|external|coauthor)#.*"
)
# An AWS EC2 instance, an Azure virtual machine and a GCP instance. The IDs AWS gave
# before 2016 have 8 characters and may come back
_CLOUD_INSTANCE_ID = re.compile(
    r"i-[0-9a-f]{17}"
    r"|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
    r"|[1-9][0-9]{14,19}"
)
# GCP numbers its instances on 64 bits
_MAX_GCP_INSTANCE_ID = 2**64 - 1
_TIME_OR_IP = re.compile(r"\d{2}:\d{2}:\d{2}|\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}")


IdentifierName = Literal[
    "hostname",
    "fqdn",
    "username",
    "email",
    "sid",
    "upn",
    "serial",
    "cloud_instance_id",
]


@dataclass(frozen=True)
class Identifier:
    """
    One identifier of an asset.

    `generic` marks a real value shared by many objects, such as the `support`
    mailbox: it never proves that two assets are the same. `legacy` marks the previous
    form of a value.
    """

    type: IdentifierName
    value: str
    generic: bool = False
    legacy: bool = False


@dataclass(frozen=True)
class IdentifierType:
    """
    What a type of identifier is: the asset it belongs to, whether it is strong
    evidence, whether an event may create an asset from it, and the connector (OCSF)
    and event (ECS) fields it is read from.
    """

    name: IdentifierName
    asset_type: Literal["host", "account"]
    strong: bool
    creates_asset: bool
    ocsf_fields: tuple[str, ...]
    ecs_fields: tuple[str, ...]


def _user_fields(*names: str) -> tuple[str, ...]:
    return tuple(f"{group}.{name}" for name in names for group in USER_FIELD_GROUPS)


CATALOG: Mapping[str, IdentifierType] = MappingProxyType(
    {
        kind.name: kind
        for kind in (
            IdentifierType(
                name="hostname",
                asset_type="host",
                strong=False,
                creates_asset=True,
                ocsf_fields=("device.hostname",),
                ecs_fields=("host.name", "host.hostname"),
            ),
            IdentifierType(
                name="fqdn",
                asset_type="host",
                strong=True,
                creates_asset=False,
                ocsf_fields=("device.hostname", "device.domain"),
                ecs_fields=("host.name", "host.hostname"),
            ),
            IdentifierType(
                name="username",
                asset_type="account",
                strong=False,
                creates_asset=True,
                ocsf_fields=("user.name",),
                ecs_fields=_user_fields("name", "full_name"),
            ),
            IdentifierType(
                name="email",
                asset_type="account",
                strong=True,
                creates_asset=True,
                ocsf_fields=("user.email_addr", "user.name"),
                ecs_fields=_user_fields("email", "name", "full_name"),
            ),
            IdentifierType(
                name="sid",
                asset_type="account",
                strong=True,
                creates_asset=False,
                ocsf_fields=("user.account.uid",),
                ecs_fields=_user_fields("id"),
            ),
            IdentifierType(
                name="upn",
                asset_type="account",
                strong=True,
                creates_asset=False,
                ocsf_fields=("user.account.name",),
                ecs_fields=(),
            ),
            IdentifierType(
                name="serial",
                asset_type="host",
                strong=True,
                creates_asset=False,
                ocsf_fields=("device.hw_info.serial_number",),
                ecs_fields=(),
            ),
            IdentifierType(
                name="cloud_instance_id",
                asset_type="host",
                strong=True,
                creates_asset=False,
                ocsf_fields=("device.instance_uid",),
                ecs_fields=(),
            ),
        )
    }
)


def _normalized(value: object) -> str | None:
    """
    The text of a value in lower case and in its NFKC form, without surrounding spaces
    or invisible format characters, or None when it is not one text: an empty value, a
    list of several values, a value over 2,048 characters or one holding a control
    character. A list of one value is read as that value.
    """
    if isinstance(value, list | tuple):
        if len(value) != 1:
            return None
        value = value[0]
    if not isinstance(value, str) or len(value) > _MAX_RAW_LENGTH:
        return None
    text = unicodedata.normalize("NFKC", value)
    categories = {unicodedata.category(character) for character in text}
    if categories & _REFUSED_CATEGORIES:
        return None
    if "Cf" in categories:
        text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    return unicodedata.normalize("NFKC", text.strip().lower()) or None


def _is_ip_address(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
    except ValueError:
        return False
    return True


def _with_ascii_dots(name: str) -> str:
    return name.replace(_IDEOGRAPHIC_STOP, ".")


def _without_root_dot(name: str) -> str:
    return _with_ascii_dots(name).removesuffix(".")


def _dns_form(name: str) -> str | None:
    """The name as its labels are compared in DNS, or None when a label is not valid."""
    name = _with_ascii_dots(name)
    if "" in name.split("."):
        return None
    try:
        encoded = name.encode("idna")
        if not _HOSTNAME.fullmatch(encoded):
            return None
        return encoded.decode("idna")
    except UnicodeError:
        return None


def _is_short_hostname(label: str) -> bool:
    return (
        label not in PLACEHOLDERS
        and label not in LOOPBACK_HOSTNAMES
        and any(character.isalpha() for character in label)
    )


def _is_dns_name(name: str) -> bool:
    try:
        encoded = name.encode("idna")
    except UnicodeError:
        return False
    return (
        len(encoded) <= _MAX_FQDN_LENGTH
        and bool(_FQDN.fullmatch(encoded))
        and not name.rpartition(".")[2].isdigit()
    )


def _is_fqdn(name: str) -> bool:
    return _is_dns_name(name) and name.partition(".")[2] not in PSEUDO_DOMAINS


def _qualified(hostname: str, domain: object) -> str | None:
    cleaned = _normalized(domain)
    if cleaned is None:
        return None
    suffix = _dns_form(_without_root_dot(cleaned))
    if suffix is None or "." not in suffix:
        return None
    fqdn = f"{hostname}.{suffix}"
    if not _is_fqdn(fqdn) or len(fqdn.encode()) > _MAX_NAME_BYTES:
        return None
    return fqdn


def _previous_forms(
    hostname: str, fqdn: str | None, names: tuple[str, ...]
) -> list[Identifier]:
    """The forms a name had before these rules: the `xn--` FQDN, then the hostnames."""
    found = []
    if fqdn and (encoded := fqdn.encode("idna").decode()) != fqdn:
        found.append(Identifier("fqdn", encoded, legacy=True))
    found.extend(
        Identifier("hostname", name, legacy=True)
        for name in dict.fromkeys(names)
        if name != hostname
    )
    return found


def host_identifiers(name: object, domain: object = None) -> list[Identifier]:
    """
    Return the identifiers of a machine from its name, and from its domain when the
    name is short.

    A dotted name is split at its first dot, whatever its suffix: `SRV-01.corp.local`
    gives the FQDN `srv-01.corp.local`, the hostname `srv-01`, then the whole name as
    the legacy hostname. A short name gives its hostname, and its FQDN when `domain`
    is a DNS domain (`CORP` is not). A one-label pseudo domain such as `.local` gives
    no FQDN.

    The name is returned as DNS compares it: `Straße-PC` gives `strasse-pc`, then
    `straße-pc` as the legacy hostname. A FQDN that is not in ASCII also gives its
    `xn--` form as the legacy FQDN. Another spelling of the same name, such as
    full-width letters, has no legacy form.

    Returns an empty list for a placeholder such as `unknown`, a loopback name, an IP
    address, a name over 255 bytes as given or as returned, a name with an empty label
    or without a letter in its first label, or a name holding anything but letters,
    digits, `-`, `_` and `.`.
    """
    cleaned = _normalized(name)
    if cleaned is None:
        return []
    cleaned = _without_root_dot(cleaned)
    if (
        len(cleaned.encode()) > _MAX_NAME_BYTES
        or cleaned in PLACEHOLDERS
        or cleaned in LOOPBACK_HOSTNAMES
        or _is_ip_address(cleaned)
    ):
        return []
    value = _dns_form(cleaned)
    if value is None or len(value.encode()) > _MAX_NAME_BYTES:
        return []
    hostname, _, rest = value.partition(".")
    if not _is_short_hostname(hostname):
        return []
    names: tuple[str, ...]
    if rest:
        fqdn = value if _is_fqdn(value) else None
        names = (value, cleaned.partition(".")[0], cleaned)
    else:
        fqdn = _qualified(hostname, domain)
        names = (cleaned,)
    return [
        *([Identifier("fqdn", fqdn)] if fqdn else []),
        Identifier("hostname", hostname),
        *_previous_forms(hostname, fqdn, names),
    ]


def _ascii_dots_in_domain(address: str) -> str:
    mailbox, at, domain = address.partition("@")
    return f"{mailbox}{at}{_with_ascii_dots(domain)}"


def email_identifiers(value: object) -> list[Identifier]:
    """
    Return the email of a person or of a shared mailbox, generic for a shared one
    (`support@…`).

    Returns an empty list for anything that is not a mailbox and a DNS domain around
    one `@`, a machine account (`name$@domain`), a service agent of Google Cloud (a
    service account of the customer is kept), a mailbox holding one of
    `\\ : / < > ( ) [ ] , ; "`, or an address over 254 characters.
    """
    cleaned = _normalized(value)
    if cleaned is None:
        return []
    email = _ascii_dots_in_domain(cleaned)
    if len(email) > _MAX_EMAIL_LENGTH or not _EMAIL.fullmatch(email):
        return []
    mailbox, _, domain = email.partition("@")
    if (
        _CLOUD_SERVICE_ACCOUNT.fullmatch(email)
        or not _MAILBOX_FORBIDDEN.isdisjoint(mailbox)
        or not _is_dns_name(domain)
    ):
        return []
    return [
        Identifier("email", email, generic=email.partition("@")[0] in GENERIC_MAILBOXES)
    ]


def _is_local_scope(scope: str) -> bool:
    return scope == "." or scope in PSEUDO_SCOPES or scope in LOOPBACK_HOSTNAMES


def _names_machine(scope: str, machine: str, names: frozenset[str]) -> bool:
    netbios = len(scope) == _NETBIOS_NAME_LENGTH and machine.startswith(scope)
    return scope in names or netbios


def _account_scope(prefix: str, domain: object, host: object) -> str | None:
    identifiers = host_identifiers(host)
    names = frozenset(identifier.value for identifier in identifiers)
    machine = next(
        (
            identifier.value
            for identifier in identifiers
            if identifier.type == "hostname"
            and not identifier.legacy
            and identifier.value not in PSEUDO_SCOPES
        ),
        None,
    )
    for candidate in (prefix, _normalized(domain)):
        written = candidate.strip() if candidate else ""
        if not written:
            continue
        if _is_local_scope(written):
            return machine
        scope = _dns_form(_without_root_dot(written))
        if not scope or scope in PLACEHOLDERS or _is_ip_address(scope):
            continue
        if _is_local_scope(scope):
            return machine
        if not any(character.isalpha() for character in scope):
            continue
        if machine and _names_machine(scope, machine, names):
            return machine
        return scope
    return machine


def account_identifiers(
    name: object, *, domain: object = None, host: object = None
) -> list[Identifier]:
    """
    Return the identifiers of an account from its login.

    The `DOMAIN\\` prefix is removed first. An email-shaped login then gives an email
    and no username. Any other login gives a username, then the whole value as the
    legacy username when a prefix was removed.

    A shared account, such as `administrator`, `postgres` or `test`, exists under the
    same name on every machine: it gives a username only with the place where that
    name is unique, written `scope\\name`. The scope is the prefix of the login, else
    `domain`, the domain of the account, else the short name of `host`, the machine
    the account was seen on. A prefix or a domain that names this machine, by its
    short name, its full name or its NetBIOS name of 15 characters, is written as its
    short name: `SRV-01\\root`, `srv-01.corp.example\\root` and `root` on the host
    `srv-01.corp.example` all give `srv-01\\root`. Without `host`, a full name in the
    prefix is kept whole. A login that says it is local, with `.`, `localhost` or a
    pseudo domain such as `NT AUTHORITY`, `BUILTIN` or `WORKGROUP`, takes the machine
    and never `domain`. A scope is written as DNS compares it, and a domain is not
    resolved: `CORP` and `corp.example` give two usernames. `domain` and `host` are
    not used for any other account.

    Returns an empty list for a placeholder, a machine account (`NAME$`), a shared
    account without a scope, an identity of the system such as `SYSTEM` or
    `LOCAL SERVICE`, a temporary account such as `sshd_1234`, a SID, a value without a
    letter, over 255 bytes, or holding a time or an IP address.

    A login ending with `$` is the account of a machine or of a managed service, not
    of a person: it gives no account, and the machine is described by its own fields.
    """
    value = _normalized(name)
    if value is None:
        return []
    prefix, _, login = value.rpartition("\\")
    login = login.strip()
    if emails := email_identifiers(login):
        return emails
    if len(value.encode()) > _MAX_NAME_BYTES:
        return []
    if login in _SCOPED_USERNAMES:
        scope = _account_scope(prefix, domain, host)
        scoped = f"{scope}\\{login}"
        if scope is None or len(scoped.encode()) > _MAX_NAME_BYTES:
            return []
        return [Identifier("username", scoped)]
    if (
        login in PLACEHOLDERS
        or login in SYSTEM_IDENTITIES
        or not any(character.isalpha() for character in login)
        or _MACHINE_ACCOUNT.search(login)
        or _EPHEMERAL_ACCOUNT.fullmatch(login)
        or _CLOUD_SERVICE_ACCOUNT.fullmatch(_ascii_dots_in_domain(login))
        or _TIME_OR_IP.search(login)
        or _is_ip_address(login)
    ):
        return []
    username = Identifier("username", login)
    if login == value:
        return [username]
    return [username, Identifier("username", value, legacy=True)]


def account_type(name: object) -> UserTypeId | None:
    """
    Return `UserTypeId.SYSTEM` for a built-in account (`administrator`, `root`,
    `krbtgt`) or the account of a daemon (`postgres`, `www-data`), with or without its
    `DOMAIN\\` prefix, and `None` when the login does not tell the type of the account.
    """
    value = _normalized(name)
    if value is None:
        return None
    login = value.rpartition("\\")[2].strip()
    return UserTypeId.SYSTEM if login in _SYSTEM_ACCOUNTS else None


def sid_identifiers(value: object) -> list[Identifier]:
    """
    Return the SID of a domain account or of an Entra ID object, the rule of
    `normalize_sid`.

    Returns an empty list for anything else: a well-known SID, a built-in account, a
    GUID.
    """
    sid = normalize_sid(_normalized(value))
    return [Identifier("sid", sid.lower())] if sid else []


def upn_identifiers(
    value: object, account_type_id: AccountTypeId | None
) -> list[Identifier]:
    """
    Return the user principal name (UPN) of a directory account, from the name and the
    type of its OCSF account.

    A UPN is written like an email (`jdoe@corp.local`) but may be no mailbox, so it has
    its own type. Returns an empty list for an account outside a directory
    (`UPN_ACCOUNT_TYPES`), and for a name `email_identifiers` refuses, such as a login.
    A suffix without a dot (`jdoe@corp`) is refused too: two directories can share it,
    and a missed match is better than a wrong one.
    """
    if (
        not isinstance(account_type_id, AccountTypeId)
        or account_type_id not in UPN_ACCOUNT_TYPES
    ):
        return []
    return [
        Identifier("upn", address.value, generic=address.generic)
        for address in email_identifiers(value)
    ]


def serial_identifiers(value: object) -> list[Identifier]:
    """
    Return the serial number of a machine, in lower case.

    Returns an empty list for a value firmware writes when it does not know the
    serial number (`To Be Filled By O.E.M.`, `Default string`, `0`...), a value
    shorter than four characters, and a value that repeats one character
    (`00000000`, `XXXXXXXX`).
    """
    serial = _normalized(value)
    if (
        not serial
        or serial in PLACEHOLDERS
        or serial in PLACEHOLDER_SERIAL_NUMBERS
        or len(serial) < _MIN_SERIAL_LENGTH
        or len(set(serial)) == 1
    ):
        return []
    return [Identifier("serial", serial)]


def cloud_instance_identifiers(value: object) -> list[Identifier]:
    """
    Return the ID of a cloud instance, in lower case: an AWS EC2 instance ID, an Azure
    VM ID or a GCP instance ID.

    The cloud account is left out, connectors often do not know it. No provider
    documents an ID as unique across accounts and regions, but two machines of one
    customer are very unlikely to share one. Returns an empty list for any other form,
    for a short number, which may be something else, and for an ID that repeats one
    character (`00000000-0000-0000-0000-000000000000`).
    """
    instance_id = _normalized(value)
    if not instance_id or not _CLOUD_INSTANCE_ID.fullmatch(instance_id):
        return []
    if len(set(instance_id.removeprefix("i-").replace("-", ""))) == 1:
        return []
    if instance_id.isdecimal() and int(instance_id) > _MAX_GCP_INSTANCE_ID:
        return []
    return [Identifier("cloud_instance_id", instance_id)]

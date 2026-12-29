from typing import get_args

import pytest

from sekoia_automation_models.identifiers import (
    BUILT_IN_ACCOUNTS,
    CATALOG,
    DAEMON_ACCOUNTS,
    SHARED_USERNAMES,
    SYSTEM_IDENTITIES,
    USER_FIELD_GROUPS,
    Identifier,
    IdentifierName,
    account_identifiers,
    account_type,
    cloud_instance_identifiers,
    email_identifiers,
    host_identifiers,
    serial_identifiers,
    sid_identifiers,
    upn_identifiers,
)
from sekoia_automation_models.ocsf.user import AccountTypeId, UserTypeId

Id = Identifier


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (
            "S-1-5-21-1500703765-3354019915-535386580-1662",
            "s-1-5-21-1500703765-3354019915-535386580-1662",
        ),
        (
            "  s-1-12-1-1234567890-1098765432-2345678901-3456789012 ",
            "s-1-12-1-1234567890-1098765432-2345678901-3456789012",
        ),
        (["S-1-5-21-1-2-3-1000"], "s-1-5-21-1-2-3-1000"),
    ],
)
def test_an_account_sid_is_kept_in_lower_case(value, expected):
    assert sid_identifiers(value) == [Id("sid", expected)]


@pytest.mark.parametrize(
    "value",
    [
        None,
        "",
        12,
        {"a": 1},
        ["S-1-5-21-1-2-3-1000", "S-1-5-21-1-2-3-1001"],
        "S-1-5-18",
        "S-1-5-32-544",
        "S-1-5-21-1-2-3-500",
        "S-1-5-90-0-1",
        "0b6f5a3e-8e2c-4b1a-9d1f-2a3b4c5d6e7f",
        "jdoe@corp.example",
        "unknown",
    ],
)
def test_anything_else_is_no_sid(value):
    assert sid_identifiers(value) == []


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (" John.Doe@Corp.Example ", Id("email", "john.doe@corp.example")),
        ("support@corp.example", Id("email", "support@corp.example", generic=True)),
        ("No-Reply@corp.example", Id("email", "no-reply@corp.example", generic=True)),
        (
            "collector@my-project.iam.gserviceaccount.com",
            Id("email", "collector@my-project.iam.gserviceaccount.com"),
        ),
        ("j..doe@corp.example", Id("email", "j..doe@corp.example")),
        ("jdoe.@corp.example", Id("email", "jdoe.@corp.example")),
        ("jdoe@corp\u3002example.fr", Id("email", "jdoe@corp.example.fr")),
    ],
)
def test_an_email_is_kept_in_lower_case_and_a_shared_mailbox_is_generic(
    value, expected
):
    assert email_identifiers(value) == [expected]


@pytest.mark.parametrize(
    "value",
    [
        None,
        "",
        3,
        "jdoe",
        "jdoe@corp",
        "@",
        "a@b.c d",
        "srv-01$@corp.example",
        "service-123@gcp-sa-logging.iam.gserviceaccount.com",
        "x@system.gserviceaccount.com",
        "a" * 250 + "@corp.example",
        "jdoe@" + "é." * 40 + "fr",
        "service-123@gcp-sa-logging.iam\u3002gserviceaccount.com",
    ],
)
def test_a_value_that_is_no_person_mailbox_is_no_email(value):
    assert email_identifiers(value) == []


@pytest.mark.parametrize(
    ("name", "domain", "expected"),
    [
        ("SRV-01", None, [Id("hostname", "srv-01")]),
        (" srv-01. ", None, [Id("hostname", "srv-01")]),
        (
            "SRV-01.corp.fr",
            None,
            [
                Id("fqdn", "srv-01.corp.fr"),
                Id("hostname", "srv-01"),
                Id("hostname", "srv-01.corp.fr", legacy=True),
            ],
        ),
        (
            "srv-01.corp.local",
            None,
            [
                Id("fqdn", "srv-01.corp.local"),
                Id("hostname", "srv-01"),
                Id("hostname", "srv-01.corp.local", legacy=True),
            ],
        ),
        (
            "macbook-de-jean.local",
            None,
            [
                Id("hostname", "macbook-de-jean"),
                Id("hostname", "macbook-de-jean.local", legacy=True),
            ],
        ),
        (
            "srv_01.corp.fr",
            None,
            [Id("hostname", "srv_01"), Id("hostname", "srv_01.corp.fr", legacy=True)],
        ),
        (
            "srv-01",
            "Corp.Example.",
            [Id("fqdn", "srv-01.corp.example"), Id("hostname", "srv-01")],
        ),
        ("srv-01", "CORP", [Id("hostname", "srv-01")]),
        ("srv-01", "unknown", [Id("hostname", "srv-01")]),
        ("srv-01", 12, [Id("hostname", "srv-01")]),
        (
            "srv-01.corp.fr",
            "other.example",
            [
                Id("fqdn", "srv-01.corp.fr"),
                Id("hostname", "srv-01"),
                Id("hostname", "srv-01.corp.fr", legacy=True),
            ],
        ),
        ("MÜNCHEN-PC", None, [Id("hostname", "münchen-pc")]),
        (["srv-01"], None, [Id("hostname", "srv-01")]),
    ],
)
def test_a_host_name_gives_its_short_name_and_its_full_name(name, domain, expected):
    assert host_identifiers(name, domain) == expected


@pytest.mark.parametrize(
    "name",
    [
        None,
        "",
        7,
        ["a", "b"],
        "unknown",
        "N/A",
        "-",
        "localhost",
        "localhost.localdomain",
        "ip6-loopback",
        "10.0.0.1",
        "::1",
        "fe80::1",
        "12345",
        "10.corp.fr",
        "srv 01",
        "srv/01",
        "unknown.corp.fr",
        "localhost.corp.fr",
        ".",
        "..",
        ".corp.fr",
        "srv-01..corp.fr",
        "a" * 256,
        "a" * 64 + ".corp.fr",
    ],
)
def test_a_value_that_names_no_machine_gives_nothing(name):
    assert host_identifiers(name) == []


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("JDoe", [Id("username", "jdoe")]),
        (" jdoe ", [Id("username", "jdoe")]),
        (
            "CORP\\JDoe",
            [Id("username", "jdoe"), Id("username", "corp\\jdoe", legacy=True)],
        ),
        ("John.Doe@Corp.Example", [Id("email", "john.doe@corp.example")]),
        ("support@corp.example", [Id("email", "support@corp.example", generic=True)]),
        ("José", [Id("username", "josé")]),
        ("jean dupont", [Id("username", "jean dupont")]),
        ("jdoe@corp", [Id("username", "jdoe@corp")]),
        (["jdoe"], [Id("username", "jdoe")]),
    ],
)
def test_a_login_gives_a_username_or_an_email(name, expected):
    assert account_identifiers(name) == expected


@pytest.mark.parametrize(
    "name",
    [
        None,
        "",
        5,
        ["a", "b"],
        "unknown",
        "(null)",
        "-",
        "12345",
        "SRV-01$",
        "CORP\\SRV-01$",
        "srv-01$@corp.example",
        "Administrator",
        "root",
        "SYSTEM",
        "krbtgt",
        "DefaultAccount",
        "backup",
        "DWM-1",
        "UMFD-0",
        "sshd_4521",
        "lenovo_tmp_ab12",
        "defaultuser0",
        "S-1-5-21-1-2-3-1001",
        "urn:forms:anonymous#abc",
        "login at 12:30:45",
        "user 10.0.0.1",
        "fe80::1",
        "2001:db8::1",
        "service-123@gcp-sa-logging.iam\u3002gserviceaccount.com",
        "service-123@gcp-sa-logging.iam.gserviceaccount.com",
        "CORP\\",
        "\\",
        "a" * 256,
    ],
)
def test_a_value_that_names_no_person_account_gives_nothing(name):
    assert account_identifiers(name) == []


@pytest.mark.parametrize(
    "value",
    ["a" * 1_000_000, "1:" * 500_000, "a." * 500_000, "12:" * 400_000],
)
def test_a_megabyte_of_input_is_refused_by_every_function(value):
    assert sid_identifiers(value) == []
    assert email_identifiers(value) == []
    assert host_identifiers(value) == []
    assert account_identifiers(value) == []
    assert serial_identifiers(value) == []


@pytest.mark.parametrize(
    ("function", "raw"),
    [
        (host_identifiers, "SRV-01.corp.fr"),
        (host_identifiers, "srv-01"),
        (account_identifiers, "CORP\\JDoe"),
        (account_identifiers, "John.Doe@Corp.Example"),
        (email_identifiers, "John.Doe@Corp.Example"),
        (sid_identifiers, "S-1-5-21-1-2-3-1000"),
        (serial_identifiers, "5CG1234XYZ"),
        (cloud_instance_identifiers, "I-0123456789ABCDEF0"),
    ],
)
def test_a_normalized_value_comes_back_unchanged_and_without_a_previous_form(
    function, raw
):
    for identifier in function(raw):
        if identifier.legacy:
            continue
        again = [
            found
            for found in function(identifier.value)
            if found.type == identifier.type
        ]
        assert again == [identifier]


@pytest.mark.parametrize(
    "account_type_id",
    [
        AccountTypeId.LDAP_ACCOUNT,
        AccountTypeId.WINDOWS_ACCOUNT,
        AccountTypeId.AZURE_AD_ACCOUNT,
    ],
)
def test_the_name_of_a_directory_account_is_its_upn(account_type_id):
    assert upn_identifiers(" John.Doe@Corp.Local ", account_type_id) == [
        Id("upn", "john.doe@corp.local")
    ]


@pytest.mark.parametrize(
    "account_type_id",
    [
        None,
        "LDAP Account",
        True,
        UserTypeId.USER,
        AccountTypeId.UNKNOWN,
        AccountTypeId.AWS_ACCOUNT,
        AccountTypeId.GOOGLE_WORKSPACE,
        AccountTypeId.OTHER,
    ],
)
def test_the_name_of_an_account_outside_a_directory_is_no_upn(account_type_id):
    assert upn_identifiers("john.doe@corp.example", account_type_id) == []


@pytest.mark.parametrize(
    "value",
    [None, "", "Unknown", "jdoe", "jdoe@corp", "CORP\\jdoe", "pc1$@corp.local", 42],
)
def test_a_directory_account_named_by_no_upn_has_none(value):
    assert upn_identifiers(value, AccountTypeId.LDAP_ACCOUNT) == []


def test_the_upn_of_a_shared_mailbox_is_generic():
    assert upn_identifiers("support@corp.example", AccountTypeId.AZURE_AD_ACCOUNT) == [
        Id("upn", "support@corp.example", generic=True)
    ]


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (" I-0123456789ABCDEF0 ", "i-0123456789abcdef0"),
        (
            "0F4B1F2E-1A2B-4C3D-8E5F-000000000001",
            "0f4b1f2e-1a2b-4c3d-8e5f-000000000001",
        ),
        ("1234567890123456789", "1234567890123456789"),
        ("18446744073709551615", "18446744073709551615"),
    ],
    ids=["aws", "azure", "gcp", "last gcp"],
)
def test_a_cloud_instance_id_is_told_by_its_form(value, expected):
    assert cloud_instance_identifiers(value) == [Id("cloud_instance_id", expected)]


@pytest.mark.parametrize(
    "value",
    [
        None,
        "",
        "unknown",
        "i-1a2b3c4d",
        "i-00000000000000000",
        "00000000-0000-0000-0000-000000000000",
        "12345",
        "1111111111111111",
        "18446744073709551616",
        "1" + "\u0661" * 18,
        "srv-01",
        "arn:aws:ec2:eu-west-3:123456789012:instance/i-0123456789abcdef0",
        1234567890123456789,
    ],
)
def test_any_other_value_is_no_cloud_instance_id(value):
    assert cloud_instance_identifiers(value) == []


def test_the_catalogue_describes_the_eight_types():
    assert set(CATALOG) == {
        "hostname",
        "fqdn",
        "username",
        "email",
        "sid",
        "upn",
        "serial",
        "cloud_instance_id",
    }
    assert set(CATALOG) == set(get_args(IdentifierName))
    assert {name for name, kind in CATALOG.items() if kind.strong} == {
        "fqdn",
        "email",
        "sid",
        "upn",
        "serial",
        "cloud_instance_id",
    }
    assert {name for name, kind in CATALOG.items() if not kind.creates_asset} == {
        "fqdn",
        "sid",
        "upn",
        "serial",
        "cloud_instance_id",
    }
    assert {kind.asset_type for kind in CATALOG.values()} == {"host", "account"}
    assert all(name == kind.name for name, kind in CATALOG.items())


def test_every_identifier_a_function_returns_has_its_type_in_the_catalogue():
    produced = (
        host_identifiers("srv-01.corp.fr")
        + account_identifiers("CORP\\jdoe")
        + account_identifiers("jdoe@corp.example")
        + sid_identifiers("S-1-5-21-1-2-3-1000")
        + upn_identifiers("jdoe@corp.local", AccountTypeId.LDAP_ACCOUNT)
        + serial_identifiers("5CG1234XYZ")
        + cloud_instance_identifiers("i-0123456789abcdef0")
    )
    assert {identifier.type for identifier in produced} == set(CATALOG)


def test_each_strong_identifier_is_read_from_its_own_connector_fields():
    fields = {name: kind.ocsf_fields for name, kind in CATALOG.items() if kind.strong}

    assert fields == {
        "fqdn": ("device.hostname", "device.domain"),
        "email": ("user.email_addr", "user.name"),
        "sid": ("user.account.uid",),
        "upn": ("user.account.name",),
        "serial": ("device.hw_info.serial_number",),
        "cloud_instance_id": ("device.instance_uid",),
    }


def test_the_fields_of_an_account_identifier_cover_every_user_field_group():
    assert CATALOG["sid"].ecs_fields == tuple(
        f"{group}.id" for group in USER_FIELD_GROUPS
    )
    assert "source.user.name" in CATALOG["username"].ecs_fields
    assert "user.full_name" in CATALOG["username"].ecs_fields
    assert "user.target.email" in CATALOG["email"].ecs_fields
    assert "user.name" in CATALOG["email"].ecs_fields


@pytest.mark.parametrize(
    "value",
    [
        "srv\ud800",
        "a\ud800@corp.example",
        "jdoe\x07",
        "srv\x0001",
        "jd\x00oe",
        "srv-01\x00",
        "jean\tdupont",
        "jean\ndupont",
        "srv$@a\nb",
        "lenovo_tmp_a\nb",
    ],
)
def test_a_value_holding_a_control_character_or_a_lone_surrogate_gives_nothing(value):
    assert host_identifiers(value) == []
    assert account_identifiers(value) == []
    assert email_identifiers(value) == []
    assert sid_identifiers(value) == []


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("srv​01", [Id("hostname", "srv01")]),
        ("﻿SRV-01", [Id("hostname", "srv-01")]),
        ("\uff33\uff32\uff36-01", [Id("hostname", "srv-01")]),
        ("\u017frv", [Id("hostname", "srv")]),
        ("\u212a9", [Id("hostname", "k9")]),
        (
            "Straße-PC",
            [Id("hostname", "strasse-pc"), Id("hostname", "straße-pc", legacy=True)],
        ),
        (
            "Straße-PC.corp.fr",
            [
                Id("fqdn", "strasse-pc.corp.fr"),
                Id("hostname", "strasse-pc"),
                Id("hostname", "strasse-pc.corp.fr", legacy=True),
                Id("hostname", "straße-pc", legacy=True),
                Id("hostname", "straße-pc.corp.fr", legacy=True),
            ],
        ),
        (
            "café.corp.example.fr",
            [
                Id("fqdn", "café.corp.example.fr"),
                Id("hostname", "café"),
                Id("fqdn", "xn--caf-dma.corp.example.fr", legacy=True),
                Id("hostname", "café.corp.example.fr", legacy=True),
            ],
        ),
        (
            "srv.corp\u3002fr",
            [
                Id("fqdn", "srv.corp.fr"),
                Id("hostname", "srv"),
                Id("hostname", "srv.corp.fr", legacy=True),
            ],
        ),
        (
            "srv.10.0.0.1",
            [Id("hostname", "srv"), Id("hostname", "srv.10.0.0.1", legacy=True)],
        ),
    ],
)
def test_a_host_name_is_stored_in_the_form_it_was_checked_in(name, expected):
    assert host_identifiers(name) == expected


@pytest.mark.parametrize(
    "name", ["٣٤٥", "٣٤.corp.fr", "srv-01..", "a.b..", "fe80::1%eth0"]
)
def test_a_host_name_without_a_letter_or_with_an_empty_label_gives_nothing(name):
    assert host_identifiers(name) == []


@pytest.mark.parametrize(
    "domain", ["10.0.0.1", "local", ".corp.fr", "corp..fr", "corp.fr-"]
)
def test_a_domain_that_is_no_dns_domain_gives_no_fqdn(domain):
    assert host_identifiers("srv", domain) == [Id("hostname", "srv")]


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        (
            "CORP\\ jdoe",
            [Id("username", "jdoe"), Id("username", "corp\\ jdoe", legacy=True)],
        ),
        (
            "a\\b\\jdoe",
            [Id("username", "jdoe"), Id("username", "a\\b\\jdoe", legacy=True)],
        ),
        ("CORP\\jdoe@corp.example", [Id("email", "jdoe@corp.example")]),
        ("jdoe@corp.local", [Id("email", "jdoe@corp.local")]),
        ("jdoe@corp.example.", [Id("username", "jdoe@corp.example.")]),
        ("ro​ot2", [Id("username", "root2")]),
        ("﻿jdoe", [Id("username", "jdoe")]),
    ],
)
def test_a_login_is_read_after_its_domain_prefix_and_without_invisible_characters(
    name, expected
):
    assert account_identifiers(name) == expected


@pytest.mark.parametrize(
    "name",
    [
        " root ",
        "ADMINISTRATOR​",
        "ro​ot",
        "SYSTÈME",
        "S-1-12-1-1-2-3-4",
        "S-1-5-32-544",
        "CORP\\jdoe\\",
    ],
)
def test_a_shared_account_or_a_sid_written_another_way_is_still_no_username(name):
    assert account_identifiers(name) == []


@pytest.mark.parametrize(
    "value",
    [
        "mailto:jdoe@corp.example",
        "jdoe@corp..example",
        "jdoe@10.0.0.12",
        "a@b.cd-",
        "corp\\jdoe@corp.example",
    ],
)
def test_an_address_with_a_malformed_mailbox_or_domain_is_no_email(value):
    assert email_identifiers(value) == []


@pytest.mark.parametrize(
    "value",
    [
        "a" * 2048,
        "1:" * 1024,
        "a." * 1024,
        "12:" * 682,
        "a@" + "b." * 1000 + "cd",
        "s-1-" + "1-" * 1000,
        "\\" * 2048,
    ],
)
def test_the_longest_accepted_input_is_answered(value):
    for function in (
        host_identifiers,
        account_identifiers,
        email_identifiers,
        sid_identifiers,
    ):
        assert isinstance(function(value), list)


def test_a_short_name_with_a_domain_gives_the_previous_form_of_its_fqdn():
    assert host_identifiers("café", "corp.example.fr") == [
        Id("fqdn", "café.corp.example.fr"),
        Id("hostname", "café"),
        Id("fqdn", "xn--caf-dma.corp.example.fr", legacy=True),
    ]


def test_a_name_over_the_dns_length_once_encoded_gives_no_fqdn():
    assert host_identifiers("srv", "é." * 40 + "fr") == [Id("hostname", "srv")]


def test_a_name_whose_written_form_is_over_255_bytes_gives_nothing():
    name = "srv." + ".".join(["é" * 50] * 3) + ".fr"
    assert host_identifiers(name) == []
    assert host_identifiers(name.encode("idna").decode()) == []


def test_a_fqdn_built_from_a_domain_is_refused_over_255_bytes():
    domain = ".".join(["é" * 50] * 3) + ".fr"
    assert host_identifiers("srv", domain) == [Id("hostname", "srv")]


@pytest.mark.parametrize(
    ("name", "domain"),
    [("srv.corp.fr\u3002", None), ("srv", "corp.fr\u3002"), ("srv\u3002", "corp.fr")],
)
def test_a_final_ideographic_stop_is_read_as_a_final_dot(name, domain):
    assert host_identifiers(name, domain)[:2] == [
        Id("fqdn", "srv.corp.fr"),
        Id("hostname", "srv"),
    ]


def test_an_email_domain_is_kept_as_it_is_written():
    assert email_identifiers("jdoe@straße.de") == [Id("email", "jdoe@straße.de")]
    assert email_identifiers("jdoe@xn--caf-dma.fr") == [
        Id("email", "jdoe@xn--caf-dma.fr")
    ]


def test_a_long_email_gives_the_same_identifier_as_a_login_and_as_an_email():
    email = "jdoe@" + ".".join(["北" * 40] * 3) + ".fr"
    assert len(email.encode()) > 255
    assert (
        account_identifiers(email) == email_identifiers(email) == [Id("email", email)]
    )


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("CORP\\Administrator", "corp\\administrator"),
        ("SRV-01\\root", "srv-01\\root"),
        ("corp.example\\krbtgt", "corp.example\\krbtgt"),
        ("CORP\\postgres", "corp\\postgres"),
        ("CORP\\test", "corp\\test"),
        ("CORP\\ root", "corp\\root"),
    ],
)
def test_a_shared_account_is_kept_with_the_scope_of_its_login(name, expected):
    assert account_identifiers(name) == [Id("username", expected)]


def test_a_shared_account_takes_its_domain_when_its_login_has_no_scope():
    assert account_identifiers("Administrator", domain="CORP", host="srv-01") == [
        Id("username", "corp\\administrator")
    ]


@pytest.mark.parametrize("host", ["SRV-01", "srv-01.corp.example", ["SRV-01"]])
def test_a_shared_account_takes_the_short_name_of_its_machine_without_a_domain(host):
    assert account_identifiers("root", host=host) == [Id("username", "srv-01\\root")]


@pytest.mark.parametrize(
    "name",
    [
        "NT AUTHORITY\\administrator",
        "AUTORITE NT\\administrateur",
        "BUILTIN\\Administrator",
        "IIS APPPOOL\\DefaultAppPool",
        "WORKGROUP\\guest",
        ".\\Administrator",
        "unknown\\root",
        "work\u034fgroup\\root",
        "local\u034fhost\\root",
        "10.0.0.1\\root",
    ],
)
def test_a_pseudo_domain_is_no_scope_and_leaves_the_machine(name):
    login = name.rpartition("\\")[2].lower()
    assert account_identifiers(name) == []
    assert account_identifiers(name, host="srv-01") == [
        Id("username", f"srv-01\\{login}")
    ]


@pytest.mark.parametrize("name", sorted(SHARED_USERNAMES - SYSTEM_IDENTITIES))
def test_every_shared_account_needs_a_scope(name):
    assert account_identifiers(name) == []
    assert account_identifiers(name, domain="unknown", host="localhost") == []
    assert account_identifiers(name, host="srv-01") == [
        Id("username", f"srv-01\\{name}")
    ]


@pytest.mark.parametrize("name", sorted(SYSTEM_IDENTITIES))
def test_an_identity_of_the_system_is_no_account_whatever_its_scope(name):
    assert account_identifiers(name, domain="CORP", host="srv-01") == []
    assert account_identifiers(f"CORP\\{name}", host="srv-01") == []


def test_another_account_ignores_the_domain_and_the_machine():
    assert account_identifiers("CORP\\JDoe", domain="OTHER", host="srv-01") == [
        Id("username", "jdoe"),
        Id("username", "corp\\jdoe", legacy=True),
    ]
    assert account_identifiers("jdoe", domain="CORP", host="srv-01") == [
        Id("username", "jdoe")
    ]


def test_a_scoped_account_is_kept_up_to_255_bytes_and_refused_over():
    labels = ".".join(["a" * 63] * 3)
    longest = f"{labels}.{'a' * 58}"
    assert len(f"{longest}\\root".encode()) == 255
    assert account_identifiers("root", domain=longest) == [
        Id("username", f"{longest}\\root")
    ]
    assert account_identifiers("root", domain=f"{longest}a") == []
    assert account_identifiers("root", domain=f"{longest}a", host="srv-01") == []


def test_a_shared_login_over_255_bytes_is_refused_whatever_its_machine():
    assert account_identifiers("a" * 300 + "\\root", host="srv-01") == []


@pytest.mark.parametrize("name", sorted(BUILT_IN_ACCOUNTS | DAEMON_ACCOUNTS))
def test_a_built_in_or_daemon_account_is_a_system_account(name):
    assert account_type(name) is UserTypeId.SYSTEM
    assert account_type(f"CORP\\{name.upper()}") is UserTypeId.SYSTEM


@pytest.mark.parametrize(
    "name", ["jdoe", "CORP\\jdoe", "test", "ubuntu", "system", None, 12, "", ["a", "b"]]
)
def test_any_other_account_has_no_known_type(name):
    assert account_type(name) is None


def test_the_shared_usernames_are_split_in_families_without_overlap():
    families = [BUILT_IN_ACCOUNTS, DAEMON_ACCOUNTS, SYSTEM_IDENTITIES]
    assert sum(len(family) for family in families) == len(frozenset().union(*families))
    assert frozenset().union(*families) < SHARED_USERNAMES


@pytest.mark.parametrize("host", ["WORKGROUP", "workgroup.corp.example", "builtin"])
def test_a_machine_named_as_a_pseudo_domain_is_no_scope(host):
    assert account_identifiers("root", host=host) == []


def test_a_scope_is_written_as_dns_compares_it():
    assert account_identifiers("root", domain="Straße.de") == [
        Id("username", "strasse.de\\root")
    ]


@pytest.mark.parametrize(
    ("name", "context"),
    [
        ("CORP\\Administrator", {}),
        ("root", {"host": "SRV-01.corp.example"}),
        ("postgres", {"domain": "Straße.de"}),
    ],
)
def test_a_scoped_username_read_again_gives_itself(name, context):
    [identifier] = account_identifiers(name, **context)
    assert account_identifiers(identifier.value) == [identifier]


@pytest.mark.parametrize(
    "name",
    [
        ".\\Administrator",
        "BUILTIN\\Administrator",
        "NT SERVICE\\MSSQLSERVER",
        "WORKGROUP\\guest",
        "localhost\\root",
    ],
)
def test_a_login_that_says_it_is_local_takes_its_machine_whatever_the_domain(name):
    login = name.rpartition("\\")[2].lower()
    assert account_identifiers(name, domain="CORP", host="srv-01") == [
        Id("username", f"srv-01\\{login}")
    ]
    assert account_identifiers(name, domain="CORP") == []


@pytest.mark.parametrize(
    ("name", "context"),
    [
        ("administrator", {"domain": "SRV-01", "host": "srv-01.corp.example"}),
        ("SRV-01.corp.example\\Administrator", {"host": "srv-01.corp.example"}),
        ("SRV-01\\Administrator", {"domain": "CORP", "host": "srv-01.corp.example"}),
    ],
)
def test_a_scope_that_names_the_machine_is_written_as_its_short_name(name, context):
    assert account_identifiers(name, **context) == [
        Id("username", "srv-01\\administrator")
    ]


def test_a_netbios_name_cut_to_15_characters_is_the_machine():
    assert account_identifiers(
        "Administrator", domain="WORKSTATION-FIN", host="workstation-finance-07"
    ) == [Id("username", "workstation-finance-07\\administrator")]
    assert account_identifiers(
        "Administrator", domain="WORKSTATION-FIN", host="workstation-hr-01"
    ) == [Id("username", "workstation-fin\\administrator")]


def test_a_domain_account_keeps_its_domain_on_every_machine():
    for host in ("srv-01", "srv-02"):
        assert account_identifiers("krbtgt", domain="CORP", host=host) == [
            Id("username", "corp\\krbtgt")
        ]


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("5CG1234XYZ", "5cg1234xyz"),
        ("  ABC-123  ", "abc-123"),
        ("VMware-42 1a 2b 3c", "vmware-42 1a 2b 3c"),
        (["C02XK1JHJG5J"], "c02xk1jhjg5j"),
    ],
)
def test_a_serial_number_is_kept_in_lower_case(value, expected):
    assert serial_identifiers(value) == [Id("serial", expected)]


@pytest.mark.parametrize(
    "value",
    [
        "",
        "   ",
        "0",
        "N/A",
        "unknown",
        "To Be Filled By O.E.M.",
        "Default string",
        "System Serial Number",
        "Not Specified",
        "0123456789",
        "00000000",
        "XXXXXXXX",
        "abc",
        ["a1b2c3", "d4e5f6"],
        12345678,
    ],
)
def test_a_value_that_names_no_machine_is_no_serial_number(value):
    assert serial_identifiers(value) == []

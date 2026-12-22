import pytest
from pydantic import ValidationError

from sekoia_automation_models.ocsf.cloud import Cloud
from sekoia_automation_models.ocsf.device import (
    Device,
    DeviceHardwareInfo,
    DeviceOCSFModel,
    DeviceTypeId,
    DeviceTypeStr,
)
from sekoia_automation_models.ocsf.user import AccountTypeId


def _device(**fields) -> Device:
    return Device(
        type_id=DeviceTypeId.DESKTOP,
        type=DeviceTypeStr.DESKTOP,
        uid="dev-1",
        hostname="pc1",
        **fields,
    )


def test_a_device_carries_its_serial_number_and_instance_id():
    device = _device(
        hw_info=DeviceHardwareInfo(
            serial_number="5CG1234XYZ", vendor_name="HP", ram_size=16384
        ),
        instance_uid="i-0123456789abcdef0",
    )

    assert device.hw_info is not None
    assert device.hw_info.serial_number == "5CG1234XYZ"
    assert device.instance_uid == "i-0123456789abcdef0"


def test_hardware_info_and_instance_id_are_optional():
    device = _device()

    assert device.hw_info is None
    assert device.instance_uid is None


HARDWARE_INFO_VALUES = {
    "bios_date": "03/15/2024",
    "bios_manufacturer": "HP",
    "bios_ver": "U23 Ver. 01.12.00",
    "chassis": "Notebook",
    "cpu_architecture": "x86_64",
    "cpu_bits": 64,
    "cpu_cores": 8,
    "cpu_count": 1,
    "cpu_speed": 2800,
    "cpu_type": "Intel(R) Core(TM) i7-1185G7",
    "ram_size": 16384,
    "serial_number": "5CG1234XYZ",
    "uuid": "4c4c4544-0047-3410-8057-b4c04f4e4b32",
    "vendor_name": "HP",
}


def test_every_hardware_info_field_is_tested():
    assert set(HARDWARE_INFO_VALUES) == set(DeviceHardwareInfo.model_fields)


@pytest.mark.parametrize(("field", "value"), HARDWARE_INFO_VALUES.items())
def test_a_hardware_info_field_keeps_its_value(field, value):
    hw_info = DeviceHardwareInfo.model_validate({field: value})

    assert getattr(hw_info, field) == value
    assert hw_info.model_dump(exclude_none=True) == {field: value}


@pytest.mark.parametrize("field", HARDWARE_INFO_VALUES)
def test_a_hardware_info_field_defaults_to_none(field):
    assert getattr(DeviceHardwareInfo(), field) is None


def test_hardware_info_is_read_from_a_payload():
    device = Device.model_validate(
        {
            "type_id": DeviceTypeId.DESKTOP,
            "type": DeviceTypeStr.DESKTOP,
            "uid": "dev-1",
            "hostname": "pc1",
            "hw_info": {"serial_number": "5CG1234XYZ", "cpu_cores": 8},
            "instance_uid": "i-0123456789abcdef0",
        }
    )

    assert device.hw_info == DeviceHardwareInfo(serial_number="5CG1234XYZ", cpu_cores=8)


def test_a_hardware_count_must_be_a_number():
    with pytest.raises(ValidationError):
        DeviceHardwareInfo(cpu_cores="eight")


def test_a_device_without_its_required_hostname_is_refused():
    with pytest.raises(ValidationError):
        Device(
            type_id=DeviceTypeId.DESKTOP,
            type=DeviceTypeStr.DESKTOP,
            uid="dev-1",
            hw_info=DeviceHardwareInfo(),
        )


DEVICE_EVENT = {
    "activity_id": 2,
    "activity_name": "Collect",
    "category_name": "Discovery",
    "category_uid": 5,
    "class_name": "Device Inventory Info",
    "class_uid": 5001,
    "type_name": "Device Inventory Info: Collect",
    "type_uid": 500102,
    "time": 1735689600,
    "metadata": {"product": {"name": "Tenable"}, "version": "1.6.0"},
    "device": {"type_id": 2, "type": "Desktop", "uid": "dev-1", "hostname": "pc1"},
}


def test_an_event_carries_its_cloud_account():
    event = DeviceOCSFModel.model_validate(
        {
            **DEVICE_EVENT,
            "cloud": {
                "provider": "AWS",
                "region": "eu-west-3",
                "account": {
                    "name": "123456789012",
                    "uid": "123456789012",
                    "type_id": 10,
                    "type": "AWS Account",
                },
            },
        }
    )

    assert event.cloud is not None
    assert event.cloud.account is not None
    assert event.cloud.account.uid == "123456789012"
    assert event.cloud.account.type_id == AccountTypeId.AWS_ACCOUNT


def test_the_cloud_is_optional_and_needs_its_provider():
    assert Cloud(provider="Azure").account is None
    with pytest.raises(ValidationError):
        Cloud.model_validate({"region": "westeurope"})


def test_the_cloud_of_an_event_is_optional():
    assert DeviceOCSFModel.model_validate(DEVICE_EVENT).cloud is None


CLOUD_VALUES = {
    "account": {
        "name": "123456789012",
        "uid": "123456789012",
        "type_id": 10,
        "type": "AWS Account",
    },
    "cloud_partition": "aws-us-gov",
    "org": {"name": "Example", "uid": "o-exampleorgid"},
    "project_uid": "my-project-123",
    "region": "eu-west-3",
    "zone": "eu-west-3a",
}


@pytest.mark.parametrize(("field", "value"), CLOUD_VALUES.items())
def test_a_cloud_field_keeps_its_value(field, value):
    cloud = Cloud.model_validate({"provider": "AWS", field: value})

    assert cloud.model_dump(exclude_none=True) == {"provider": "AWS", field: value}


@pytest.mark.parametrize("field", CLOUD_VALUES)
def test_a_cloud_field_defaults_to_none(field):
    assert getattr(Cloud(provider="AWS"), field) is None


def test_every_optional_cloud_field_is_tested():
    assert set(Cloud.model_fields) == {"provider", *CLOUD_VALUES}

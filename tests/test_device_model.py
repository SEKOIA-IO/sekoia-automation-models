import pytest
from pydantic import ValidationError

from sekoia_automation_models.ocsf.device import (
    Device,
    DeviceHardwareInfo,
    DeviceTypeId,
    DeviceTypeStr,
)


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


def test_every_hardware_info_field_is_optional():
    assert DeviceHardwareInfo().model_dump(exclude_none=True) == {}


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

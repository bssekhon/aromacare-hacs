"""AromaCare BLE wire protocol.

Reverse engineered from the official AromaCare Android app
(eeleo.com.domain.entity.CommandData / com.armoa.data.repository.bluetooth.BluetoothDataRepository).

Every command/response is a fixed 20-byte packet:
    byte 0      : type
    byte 1-18   : payload (command specific)
    byte 19     : checksum = sum(byte[0:19]) & 0xFF
"""
from __future__ import annotations

from dataclasses import dataclass

PACKET_LEN = 20

# Outgoing command types
CMD_START_SCHEDULE = 1
CMD_GET_DIFFUSER_STATUS = 2
CMD_GET_CAPSULE_STATUS = 3
CMD_START_SESSION = 4
CMD_SYNC_DATETIME = 5
CMD_SET_LIGHT = 6
CMD_GET_DIFFUSER_LOG = 7
CMD_GET_SCHEDULE = 8
CMD_SET_FAN_POWER = 9
CMD_SET_NAME = 10
CMD_GET_NAME = 11

# Incoming response types (unsigned byte values; Java source stores them as
# signed bytes, e.g. DIFFUSER_STATUS_TYPE = -94 == 0xA2 == 162 unsigned)
RSP_CAPSULE_SCHEDULE = 0xA1
RSP_DIFFUSER_STATUS = 0xA2
RSP_CAPSULE_STATUS = 0xA3
RSP_SESSION_STATUS = 0xA4
RSP_UPDATE_TIME = 0xA5
RSP_SET_LIGHT = 0xA6
RSP_DIFFUSER_LOG = 0xA7
RSP_DIFFUSER_SCHEDULE = 0xA8
RSP_SET_FAN_POWER = 0xA9
RSP_SET_NAME = 0xAA
RSP_GET_NAME = 0xAB
RSP_NOTIFICATION_DIFFUSER_STATUS = 0xB2
RSP_NOTIFICATION_SESSION_STATUS = 0xB4


def _new_packet(cmd_type: int) -> bytearray:
    packet = bytearray(PACKET_LEN)
    packet[0] = cmd_type & 0xFF
    return packet


def _finalize(packet: bytearray) -> bytes:
    checksum = sum(packet[0:19]) & 0xFF
    packet[19] = checksum
    return bytes(packet)


def build_get_diffuser_status() -> bytes:
    return _finalize(_new_packet(CMD_GET_DIFFUSER_STATUS))


def build_get_capsule_status(box: int) -> bytes:
    packet = _new_packet(CMD_GET_CAPSULE_STATUS)
    packet[1] = box & 0xFF
    return _finalize(packet)


def build_start_session(
    box: int,
    cmd: int,
    capsule_type: int,
    power: int,
    duration: int,
    oils_type: int,
) -> bytes:
    """cmd: 0=stop 1=start 2=pause 3=resume. duration in seconds (0=until stopped)."""
    packet = _new_packet(CMD_START_SESSION)
    packet[1] = box & 0xFF
    packet[2] = cmd & 0xFF
    packet[3] = capsule_type & 0xFF
    packet[4] = power & 0xFF
    packet[5] = (duration >> 8) & 0xFF
    packet[6] = duration & 0xFF
    packet[7] = (oils_type >> 24) & 0xFF
    packet[8] = (oils_type >> 16) & 0xFF
    packet[9] = (oils_type >> 8) & 0xFF
    packet[10] = oils_type & 0xFF
    return _finalize(packet)


def build_set_light(enable: bool) -> bytes:
    packet = _new_packet(CMD_SET_LIGHT)
    packet[1] = 1 if enable else 0
    return _finalize(packet)


def build_set_fan_power(power: int) -> bytes:
    packet = _new_packet(CMD_SET_FAN_POWER)
    packet[1] = power & 0xFF
    return _finalize(packet)


def build_sync_datetime(now) -> bytes:
    """now: a datetime.datetime instance."""
    packet = _new_packet(CMD_SYNC_DATETIME)
    year = now.year
    packet[1] = (year >> 8) & 0xFF
    packet[2] = year & 0xFF
    packet[3] = now.month
    packet[4] = now.day
    packet[5] = now.hour
    packet[6] = now.minute
    packet[7] = now.second
    iso_weekday = now.isoweekday()  # Monday=1..Sunday=7, matches app's mapping
    packet[8] = iso_weekday
    return _finalize(packet)


@dataclass
class DiffuserStatus:
    capsule1_type: int
    capsule2_type: int
    current_mode: int
    capsule1_id: int
    capsule2_id: int
    power_value: int
    power_status: int
    firmware_version: int
    fan_power: int


@dataclass
class CapsuleStatus:
    is_white_capsule: bool
    capsule_id: int
    power: int | None
    program_id: int | None
    capsule_max_second: int
    capsule_used_second: int
    oils_type: int | None
    session_remain_second: int | None
    session_max_second: int | None
    capsule_max_use_time: int
    capsule_used_time: int | None
    light_status: int


@dataclass
class SessionStatus:
    box: int
    status: int


def verify_checksum(data: bytes) -> bool:
    if len(data) < PACKET_LEN:
        return False
    return (sum(data[0:19]) & 0xFF) == data[19]


def parse_diffuser_status(data: bytes) -> DiffuserStatus | None:
    # This response is NOT a fixed 20-byte packet: the app's ByteBuffer parser
    # reads two 8-byte longs (capsule1_id, capsule2_id) after the 4-byte
    # header, then 4 more single-byte fields, for an actual length of 24
    # bytes (type, capsule1_type, capsule2_type, current_mode @ 0-3;
    # capsule1_id @ 4-11; capsule2_id @ 12-19; power_value, power_status,
    # firmware_version, fan_power @ 20-23).
    if len(data) < 4 or data[0] not in (RSP_DIFFUSER_STATUS, RSP_NOTIFICATION_DIFFUSER_STATUS):
        return None
    capsule1_id = int.from_bytes(data[4:12], "big", signed=True) if len(data) >= 12 else 0
    capsule2_id = int.from_bytes(data[12:20], "big", signed=True) if len(data) >= 20 else 0
    return DiffuserStatus(
        capsule1_type=data[1],
        capsule2_type=data[2],
        current_mode=data[3],
        capsule1_id=capsule1_id,
        capsule2_id=capsule2_id,
        power_value=data[20] if len(data) > 20 else 0,
        power_status=data[21] if len(data) > 21 else 0,
        firmware_version=data[22] if len(data) > 22 else 0,
        fan_power=data[23] if len(data) > 23 else 0,
    )


def parse_capsule_status(data: bytes) -> CapsuleStatus | None:
    if len(data) < PACKET_LEN or data[0] != RSP_CAPSULE_STATUS:
        return None
    is_white = data[18] == 1
    if is_white:
        return CapsuleStatus(
            is_white_capsule=True,
            capsule_id=int.from_bytes(data[1:5], "big", signed=False),
            power=data[5],
            program_id=None,
            capsule_max_second=int.from_bytes(data[6:8], "big", signed=False),
            capsule_used_second=int.from_bytes(data[8:10], "big", signed=False),
            oils_type=int.from_bytes(data[10:14], "big", signed=False),
            session_remain_second=None,
            session_max_second=None,
            capsule_max_use_time=int.from_bytes(data[15:17], "big", signed=False),
            capsule_used_time=None,
            light_status=data[14],
        )
    return CapsuleStatus(
        is_white_capsule=False,
        capsule_id=int.from_bytes(data[1:5], "big", signed=False),
        power=None,
        program_id=data[5],
        capsule_max_second=int.from_bytes(data[6:8], "big", signed=False),
        capsule_used_second=int.from_bytes(data[8:10], "big", signed=False),
        oils_type=None,
        session_remain_second=int.from_bytes(data[10:12], "big", signed=False),
        session_max_second=int.from_bytes(data[14:16], "big", signed=False),
        capsule_max_use_time=data[12],
        capsule_used_time=data[13],
        light_status=data[16],
    )


def parse_session_status(data: bytes) -> SessionStatus | None:
    if len(data) < PACKET_LEN or data[0] != RSP_NOTIFICATION_SESSION_STATUS:
        return None
    return SessionStatus(box=data[1], status=data[2])


def parse_set_fan_power_ack(data: bytes) -> int | None:
    if len(data) < PACKET_LEN or data[0] != RSP_SET_FAN_POWER:
        return None
    return data[1]


def parse_set_light_ack(data: bytes) -> int | None:
    if len(data) < PACKET_LEN or data[0] != RSP_SET_LIGHT:
        return None
    return data[1]

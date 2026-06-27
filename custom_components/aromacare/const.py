"""Constants for the AromaCare integration."""

DOMAIN = "aromacare"

# BLE GATT UUIDs (from decompiled app, com.framework.bluetooth.BluetoothManager)
SERVICE_UUID = "0000ffc0-0000-1000-8000-00805f9b34fb"
CHAR_WRITE_UUID = "0000ffc1-0000-1000-8000-00805f9b34fb"
CHAR_NOTIFY_UUID = "0000ffc2-0000-1000-8000-00805f9b34fb"

LOCAL_NAME_PREFIX = "aromacare"

# Fan intensity levels used by the official app (Session.power / SET_FAN_POWER)
FAN_SPEED_LOW = 1
FAN_SPEED_MEDIUM = 2
FAN_SPEED_HIGH = 3
FAN_SPEEDS = [FAN_SPEED_LOW, FAN_SPEED_MEDIUM, FAN_SPEED_HIGH]
FAN_PRESET_MODES = ["low", "medium", "high"]
FAN_SPEED_BY_PRESET = dict(zip(FAN_PRESET_MODES, FAN_SPEEDS))
PRESET_BY_FAN_SPEED = {v: k for k, v in FAN_SPEED_BY_PRESET.items()}

# Session.cmd values
SESSION_CMD_STOP = 0
SESSION_CMD_START = 1
SESSION_CMD_PAUSE = 2
SESSION_CMD_RESUME = 3

DEFAULT_BOX = 0

# CapsuleTypeEnum (index -> name), from eeleo.com domain entities
CAPSULE_TYPES = {
    0: "none",
    1: "sleep",
    2: "calm",
    3: "tonic",
    4: "memory",
    5: "breath",
    6: "pollen",
    7: "white",
    8: "purifying",
    9: "migraine",
    17: "mosquito",
}

# Oils bitmask (OilsEntity), value -> name
OIL_TYPES = {
    1: "bergamot",
    2: "chamomile",
    4: "cardamom",
    8: "cedar_atlas",
    16: "lemon",
    32: "lemongrass",
    64: "cypress",
    128: "incense",
    256: "eucalyptus_globulus",
    512: "eucalyptus_radiata",
    1024: "wintergreen",
    2048: "juniper",
    4096: "geranium",
    8192: "helichrysum",
    16384: "noble_laurel",
    32768: "lavender_aspic",
    65536: "true_lavender",
    131072: "mandarin",
    262144: "marjoram",
    524288: "myrtle_red",
    1048576: "niaouli",
    2097152: "sweet_orange",
    4194304: "grapefruit",
    8388608: "patchouli",
    16777216: "petitgrain",
    33554432: "sylvester_pine",
    67108864: "ravintsara",
    134217728: "rosemary",
    268435456: "saro",
    536870912: "tea_tree",
    1073741824: "thyme",
    -2147483648: "ylang_ylang",
}

"""Screen capture over ADB."""

import os
import struct
import subprocess
import time

import adbutils
import cv2
import numpy as np

# BlueStacks' runtime ADB port is 5556 on this machine; 5555 is its configured
# default. Override with COC_ADB_SERIAL when the emulator picks another port.
SERIAL = os.environ.get("COC_ADB_SERIAL", "127.0.0.1:5556")
FALLBACK_SERIALS = ("127.0.0.1:5555", "emulator-5554")
HEADER_SIZE = 16
GRAB_TIMEOUT = 10.0  # s; a live screencap takes ~0.6 s, so this long means the ADB channel hung
GRAB_ATTEMPTS = 3
RETRY_SECONDS = 0.5


class FrameError(RuntimeError):
    """The device did not deliver a complete screenshot."""


def connect() -> adbutils.AdbDevice:
    """Open a persistent connection to the emulator, trying the usual ports."""

    client = adbutils.AdbClient(host="127.0.0.1", port=5037)
    candidates = (SERIAL,) if "COC_ADB_SERIAL" in os.environ else (SERIAL, *FALLBACK_SERIALS)
    errors = []
    for serial in candidates:
        try:
            client.connect(serial)
            device = client.device(serial)
            device.shell("echo ok", timeout=5)  # a connected-but-offline device fails here
            return device
        except Exception as error:  # try the next port; report all of them if none work
            errors.append(f"{serial}: {error}")
    raise RuntimeError(
        "no online ADB device (" + "; ".join(errors) + "); start BlueStacks and enable ADB, "
        "or set COC_ADB_SERIAL to the value shown by `adb devices`"
    )


def grab_frame(device: adbutils.AdbDevice) -> np.ndarray:
    """Capture the device screen as a BGR frame in device pixels (e.g. 1920x1080).

    A screenshot is bounded by GRAB_TIMEOUT and retried: when the ADB channel hangs mid-transfer,
    the old streamed read waited forever, which froze the whole loop (and left Ctrl+C unprocessed).
    `exec-out` also keeps the binary off a pty, so a stalled transfer can be killed cleanly."""

    try:
        adb = adbutils.adb_path()
    except adbutils.AdbError as error:
        raise FrameError(f"no adb executable: {error}") from error

    serial = getattr(device, "serial", SERIAL)
    last = None
    for attempt in range(1, GRAB_ATTEMPTS + 1):
        try:
            return _screencap(adb, serial)
        except (FrameError, OSError, subprocess.SubprocessError) as error:
            last = error
            if attempt < GRAB_ATTEMPTS:
                time.sleep(RETRY_SECONDS * attempt)
    _kill_stuck_screencap(adb, serial)  # a timed-out shell can keep writing on the device
    raise FrameError(
        f"no screenshot from {serial} after {GRAB_ATTEMPTS} attempts "
        f"({GRAB_TIMEOUT:.0f} s each): {last}"
    ) from last


def _screencap(adb: str, serial: str) -> np.ndarray:
    result = subprocess.run([adb, "-s", serial, "exec-out", "screencap"],
                            capture_output=True, timeout=GRAB_TIMEOUT)
    if result.returncode != 0:
        error = result.stderr.decode("utf-8", errors="replace").strip()
        raise FrameError(f"adb screencap failed: {error or f'exit code {result.returncode}'}")
    return decode_screencap(result.stdout)


def decode_screencap(raw: bytes) -> np.ndarray:
    """A raw `screencap` payload (16-byte header, then RGBA) as a BGR frame."""

    if len(raw) < HEADER_SIZE:
        raise FrameError(f"short screenshot: {len(raw)} bytes")
    width, height, _format, _colorspace = struct.unpack_from("<IIII", raw)
    expected = HEADER_SIZE + width * height * 4
    if width <= 0 or height <= 0 or len(raw) != expected:
        raise FrameError(f"incomplete screenshot: {len(raw)} of {expected} bytes ({width}x{height})")
    rgba = np.frombuffer(raw, np.uint8, offset=HEADER_SIZE).reshape(height, width, 4)
    return cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGR)


def _kill_stuck_screencap(adb: str, serial: str) -> None:
    """Best effort: a screencap whose adb client died can keep writing on the device."""

    try:
        subprocess.run([adb, "-s", serial, "shell", "pkill", "screencap"],
                       capture_output=True, timeout=3)
    except (OSError, subprocess.SubprocessError):
        pass

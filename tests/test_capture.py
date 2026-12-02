"""The screenshot path without an emulator: payload decoding and giving up on a hung ADB."""

import struct
import subprocess

import pytest

from capture import adb
from capture.adb import FrameError, decode_screencap, grab_frame


class FakeDevice:
    serial = "fake:5555"


def payload(width: int, height: int, *pixels: bytes) -> bytes:
    return struct.pack("<IIII", width, height, 1, 0) + b"".join(pixels)


def test_decode_screencap_returns_bgr():
    raw = payload(2, 1, bytes([10, 20, 30, 255]), bytes([40, 50, 60, 255]))

    frame = decode_screencap(raw)

    assert frame.shape == (1, 2, 3)
    assert frame.tolist() == [[[30, 20, 10], [60, 50, 40]]]


def test_decode_screencap_rejects_a_truncated_transfer():
    with pytest.raises(FrameError, match="incomplete"):
        decode_screencap(payload(2, 1, bytes(7)))


def test_grab_frame_decodes_a_capture(monkeypatch):
    raw = payload(2, 1, bytes([10, 20, 30, 255]), bytes([40, 50, 60, 255]))

    class Result:
        returncode, stdout, stderr = 0, raw, b""

    monkeypatch.setattr(adb.adbutils, "adb_path", lambda: "adb")
    monkeypatch.setattr(adb.subprocess, "run", lambda *args, **kwargs: Result())

    assert grab_frame(FakeDevice()).shape == (1, 2, 3)


def test_grab_frame_gives_up_after_timeouts(monkeypatch):
    commands = []

    def timed_out(command, *args, **kwargs):
        commands.append(command)
        raise subprocess.TimeoutExpired(command, adb.GRAB_TIMEOUT)

    monkeypatch.setattr(adb.adbutils, "adb_path", lambda: "adb")
    monkeypatch.setattr(adb.subprocess, "run", timed_out)
    monkeypatch.setattr(adb.time, "sleep", lambda _: None)

    with pytest.raises(FrameError, match="no screenshot"):
        grab_frame(FakeDevice())

    captures = [command for command in commands if "exec-out" in command]
    assert len(captures) == adb.GRAB_ATTEMPTS

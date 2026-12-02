"""Functions for actions on the device (tap)."""

import adbutils

from vision.anchors import Match
from vision.buildings import Building
from vision.deploy import DeployPoint

TAP_TIMEOUT = 5.0  # s; adbutils' own default is 600, and a hung tap must not freeze the loop


def tap_match(device: adbutils.AdbDevice, match: Match) -> None:
    """Tap the centre of a located UI element."""

    x, y = match.centre
    _tap(device, x, y)


def tap_point(device: adbutils.AdbDevice, point: DeployPoint) -> None:
    """Drop a troop on a deploy point found on a frame."""

    _tap(device, point.x, point.y)


def tap_building(device: adbutils.AdbDevice, building: Building) -> None:
    """Cast a selected spell on the centre of a building the detector found."""

    _tap(device, (building.x0 + building.x1) // 2, (building.y0 + building.y1) // 2)


def _tap(device: adbutils.AdbDevice, x: int, y: int) -> None:
    """A missed tap is retried by the screen gate, so a timeout is not fatal by itself."""

    try:
        device.shell(["input", "tap", str(x), str(y)], timeout=TAP_TIMEOUT)
    except adbutils.AdbError:  # the next grab_frame reports a device that is really gone
        pass

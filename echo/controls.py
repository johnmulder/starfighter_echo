"""Keyboard and SDL joystick input, including hats and digital axis thresholds."""

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

import pygame as pg
from pygame._sdl2 import controller

from .convoy import LANES, Convoy
from .sim import CORE, FOCUS_SPEED, HZ, RELAYS, Game, Input

ACTIONS = ("up", "down", "left", "right", "fire", "focus", "rewind", "pause")
KEYS = [pg.K_UP, pg.K_DOWN, pg.K_LEFT, pg.K_RIGHT, pg.K_z, pg.K_x, pg.K_r, pg.K_ESCAPE]
PAD = ["UP", "DOWN", "LEFT", "RIGHT", "B1", "B2", "B3", "B8"]
LEVELS = ("music", "effects", "voice", "shake", "flashes", "trails")
SPEEDS = (60, 80, 100)


def focus_aim(game: Game, controls: Input) -> Input:
    """Nudge toward a nearby firing lane. Record actual controls for replay."""
    if controls.dx or controls.dy or not (controls.fire and controls.focus):
        return controls
    lanes = LANES if isinstance(game, Convoy) else (RELAYS[0][0], CORE[0], RELAYS[1][0])
    for x in (CORE[0],) if game.opened else lanes:
        dx = x - game.pilot.x
        if FOCUS_SPEED / (2 * HZ) < abs(dx) <= 48:
            return controls._replace(dx=1 if dx > 0 else -1)
    return controls


@dataclass
class Settings:
    keys: list[int] = field(default_factory=KEYS.copy)
    pad: list[str] = field(default_factory=PAD.copy)
    music: int = 6
    effects: int = 7
    voice: int = 9
    shake: int = 4
    flashes: int = 4
    trails: int = 8
    reduced: bool = False
    story: bool = True
    auto_fire: bool = False
    hints: bool = True
    speed: int = 100
    aim: bool = False
    adaptive: bool = False
    contrast: bool = False
    lessons: list[int] = field(default_factory=list)
    difficulty: int = 1

    @property
    def assisted(self) -> bool:
        return self.speed != 100 or self.aim or self.adaptive

    @classmethod
    def load(cls, path: Path) -> "Settings":
        try:
            s = cls(**json.loads(path.read_text()))
            if (
                not isinstance(s.keys, list)
                or not isinstance(s.pad, list)
                or len(s.keys) != len(s.pad)
                or len(s.keys) != len(ACTIONS)
                or len(set(s.pad)) != len(ACTIONS)
                or len(set(s.keys)) != len(ACTIONS)
                or not all(type(k) is int and pg.key.name(k) for k in s.keys)
                or not all(
                    isinstance(b, str) and b in PAD + [f"B{i}" for i in range(1, 129)]
                    for b in s.pad
                )
                or type(s.reduced) is not bool
                or type(s.story) is not bool
                or type(s.auto_fire) is not bool
                or type(s.hints) is not bool
                or type(s.speed) is not int
                or s.speed not in SPEEDS
                or any(type(flag) is not bool for flag in (s.aim, s.adaptive, s.contrast))
                or not isinstance(s.lessons, list)
                or not all(type(n) is int and n in range(3) for n in s.lessons)
                or len(set(s.lessons)) != len(s.lessons)
                or type(s.difficulty) is not int
                or s.difficulty not in range(3)
                or not all(type(getattr(s, k)) is int and 0 <= getattr(s, k) <= 10 for k in LEVELS)
            ):
                return cls()
            return s
        except (OSError, ValueError, TypeError, OverflowError):
            return cls()

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self)))
        tmp.replace(path)

    def bind(self, index: int, code: int | str) -> None:
        # Swapping conflicting bindings keeps every action reachable.
        if isinstance(code, int):
            if code in self.keys:
                self.keys[self.keys.index(code)] = self.keys[index]
            self.keys[index] = code
        else:
            if code in self.pad:
                self.pad[self.pad.index(code)] = self.pad[index]
            self.pad[index] = code

    def label(self, action: str, pad: bool = False) -> str:
        idx = ACTIONS.index(action)
        if pad:
            return self.pad[idx]
        key = self.keys[idx]
        name = pg.key.name(key).upper()
        return {
            "ESCAPE": "ESC",
            "RETURN": "ENTER",
            "LEFT SHIFT": "L SHIFT",
            "RIGHT SHIFT": "R SHIFT",
        }.get(name, name)


class Controls:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.sticks: dict[int, pg.joystick.JoystickType] = {}
        self.buttons: dict[int, dict[int, str]] = {}
        self.held: set[int | str] = set()
        self.pad = False

    def label(self, action: str) -> str:
        return self.settings.label(action, self.pad)

    def down(self, action: str) -> bool:
        idx = ACTIONS.index(action)
        return self.settings.keys[idx] in self.held or self.settings.pad[idx] in self.held

    def flight(self) -> Input:
        return Input(
            int(self.down("right")) - self.down("left"),
            int(self.down("down")) - self.down("up"),
            self.settings.auto_fire != self.down("fire"),
            self.down("focus"),
            self.down("rewind"),
        )

    def action(self, code: int | str) -> str:
        if isinstance(code, int):
            return ACTIONS[self.settings.keys.index(code)] if code in self.settings.keys else ""
        return ACTIONS[self.settings.pad.index(code)] if code in self.settings.pad else ""

    def attach(self, index: int) -> None:
        stick = pg.joystick.Joystick(index)
        instance = stick.get_instance_id()
        self.sticks[instance] = stick
        # Some SDL mappings expose D-pads as four independent buttons.
        if not controller.get_init():
            controller.init()
        if controller.is_controller(index):
            mapping = controller.Controller(index).get_mapping()
            aliases = {}
            for name, direction in zip(("dpup", "dpdown", "dpleft", "dpright"), PAD):
                raw = mapping.get(name, "")
                if raw.startswith("b") and raw[1:].isdigit():
                    aliases[int(raw[1:])] = direction
            start = mapping.get("start", "")
            if start.startswith("b") and start[1:].isdigit():
                n = int(start[1:])
                if n != 7:
                    aliases[n] = "B8"
                    aliases.setdefault(7, f"B{n + 1}")
            self.buttons[instance] = aliases

    def event(self, ev: pg.event.Event) -> int | str | None:
        """Update held controls. Return a newly pressed control (even if unbound)."""
        pressed: list[int | str] = []
        if ev.type == pg.JOYDEVICEADDED:
            try:
                self.attach(ev.device_index)
            except pg.error:
                pass  # Detached before the queue drained.
        elif ev.type == pg.JOYDEVICEREMOVED:
            self.sticks.pop(ev.instance_id, None)
            self.buttons.pop(ev.instance_id, None)
            self.pad = False
            self.held.clear()
        elif ev.type == pg.WINDOWFOCUSLOST:
            self.held.clear()
        elif ev.type == pg.KEYUP:
            self.held.discard(ev.key)
        elif ev.type == pg.KEYDOWN and ev.key != pg.K_UNKNOWN:
            pressed.append(ev.key)
        elif ev.type in (pg.JOYBUTTONUP, pg.JOYBUTTONDOWN):
            button = self.buttons.get(ev.instance_id, {}).get(ev.button, f"B{ev.button + 1}")
            if ev.type == pg.JOYBUTTONUP:
                self.held.discard(button)
            else:
                pressed.append(button)
        elif ev.type in (pg.JOYHATMOTION, pg.JOYAXISMOTION):
            if ev.type == pg.JOYHATMOTION:
                axes = [(0, ev.value[0]), (1, -ev.value[1])]
            else:
                axes = [(ev.axis, ev.value)]
            for axis, value in axes:
                if axis in (0, 1):
                    for sign, direction in zip((-1, 1), (("LEFT", "RIGHT"), ("UP", "DOWN"))[axis]):
                        if sign * value > 0.55:
                            pressed.append(direction)
                        elif sign * value < 0.36:
                            self.held.discard(direction)
        new = next((k for k in pressed if k not in self.held), None)
        self.held.update(pressed)
        if new is not None:
            self.pad = isinstance(new, str)
        return new

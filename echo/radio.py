"""Short transmissions tied to live flights. Only Kit remembers earlier attempts."""

from .dialogue import SCRIPT
from .sim import HZ, Game, Track

type Line = tuple[str, str]


class Radio:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self._heard: set[str] = set()
        self._lines: list[tuple[int, Line]] = []
        self._endings: list[tuple[Track, str]] = []
        self.loss: Line = ("KIT", "")

    def launch(self, game: Game) -> None:
        self._lines.clear()
        # Only saved tracks survive a relaunch. Identical inputs can end in different ways.
        self._endings = [
            (track, cause)
            for track, cause in self._endings
            if any(track is echo for echo in game.echoes)
        ]
        if len(game.echoes) == 3:
            self._say(game, "formation", SCRIPT["kit_formation"])

    def _say(self, game: Game, event: str, line: Line) -> None:
        if event in self._heard:
            return
        self._heard.add(event)
        # A short track can fade just after the relays sync. Give both calls time to read.
        start = max(game.tick, self._lines[-1][0]) if self._lines else game.tick
        self._lines.append((start + 3 * HZ, line))

    def message(self, game: Game) -> Line | None:
        if game.outcome != "flying":
            return None
        return next((line for end, line in self._lines if game.tick < end), None)

    def step(self, game: Game) -> None:
        if game.outcome != "flying":
            if game.outcome != "won":
                self._endings.append((game.track, game.outcome))
                self.loss = self._loss(game)
            return
        for event in game.events:
            if event.kind == "unlock":
                self._say(game, "sync", SCRIPT["kit_opening"])
            elif event.kind == "fade":
                echo = game.echoes[event.owner - 1]
                cause = next((why for track, why in self._endings if track is echo), None)
                if cause == "beam" and not game.turret_hp:
                    self._heard.add("fade")
                    self._say(game, "beam", SCRIPT["kit_beam"])
                elif cause == "rewind":
                    self._say(game, "fade", SCRIPT["kit_rewound"])
                elif cause in ("beam", "hit"):
                    self._say(game, "fade", SCRIPT["kit_death"])
                else:
                    self._say(game, "fade", SCRIPT["kit_fade"])

    def _loss(self, game: Game) -> Line:
        if game.outcome == "timeout":
            return SCRIPT["mara_timeout"]
        if game.outcome == "rewind":
            if not game.track.volleys:
                return SCRIPT["kit_unarmed"]
            if game.opened:
                return SCRIPT["kit_ready"]
            if game.stats[0].left or game.stats[0].right:
                return SCRIPT["kit_keep"]
            return SCRIPT["kit_alone"]
        if "death" not in self._heard:
            self._heard.add("death")
            return SCRIPT["kit_alive"]
        if game.outcome == "beam":
            return SCRIPT["mara_sweep"]
        if game.opened:
            return SCRIPT["mara_lost"]
        return SCRIPT["mara_dark"]

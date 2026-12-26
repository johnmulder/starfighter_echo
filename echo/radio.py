"""Short transmissions tied to live flights. Only Kit remembers earlier attempts."""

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
            self._say(game, "formation", "KIT", "Four of me. Let’s make this one count.")

    def _say(self, game: Game, event: str, speaker: str, text: str) -> None:
        if event in self._heard:
            return
        self._heard.add(event)
        # A short track can fade just after the relays sync. Give both calls time to read.
        start = max(game.tick, self._lines[-1][0]) if self._lines else game.tick
        self._lines.append((start + 3 * HZ, (speaker, text)))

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
                self._say(game, "sync", "KIT", "Mara, we’ve got an opening!")
            elif event.kind == "fade":
                echo = game.echoes[event.owner - 1]
                cause = next((why for track, why in self._endings if track is echo), None)
                if cause == "beam" and not game.turret_hp:
                    self._heard.add("fade")
                    self._say(game, "beam", "KIT", "I saved him from the beam. He faded anyway.")
                elif cause == "rewind":
                    self._say(game, "fade", "KIT", "That’s where I chose to rewind.")
                elif cause in ("beam", "hit"):
                    self._say(game, "fade", "KIT", "That’s where I died on that flight.")
                else:
                    self._say(game, "fade", "KIT", "That’s as far as that echo goes.")

    def _loss(self, game: Game) -> Line:
        if game.outcome == "timeout":
            return "MARA", "Kit, the main gun’s firing—"
        if game.outcome == "rewind":
            if not game.track.volleys:
                return "KIT", "No shots on that pass. My echo won’t fire."
            if game.opened:
                return "KIT", "I know when the armor opens. I can be ready."
            if game.stats[0].left or game.stats[0].right:
                return "KIT", "If I keep that pass, I can take the other wing."
            return "KIT", "Mara won’t remember that pass. I will."
        if "death" not in self._heard:
            self._heard.add("death")
            return "KIT", "I felt that. How am I still here?"
        if game.outcome == "beam":
            return "MARA", "The sweep caught you. Kit, do you read me?"
        if game.opened:
            return "MARA", "The core’s open. Kit? I’ve lost your signal."
        return "MARA", "I saw your light go out. Kit, come in."

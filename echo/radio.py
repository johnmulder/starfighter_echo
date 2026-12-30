"""Short transmissions tied to live flights. Only Kit remembers earlier attempts."""

from .convoy import Convoy
from .dialogue import SCRIPT
from .sim import BLACKOUT_PULSES, HZ, LIMIT, OPEN, SYNC, Game, Track, paired_relays, sustained_relay

type Line = tuple[str, str]
_QUIET = ("KIT", "")
_CALL_TICKS = 3 * HZ


def call_ticks(line: Line) -> int:
    return 7 * HZ // 2 if line in (SCRIPT["mara_cross"], SCRIPT["kit_red"]) else _CALL_TICKS


class Radio:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self._heard: set[str] = set()
        self._lines: list[tuple[int, str, Line]] = []
        self._endings: list[tuple[Track, str]] = []
        self._retries: set[Line] = set()
        self._deaths = 0
        self.loss: Line = _QUIET

    @property
    def question_asked(self) -> bool:
        """A rewind during the question leaves it eligible for the next pass."""
        return "question" in self._heard

    def launch(self, game: Game, *, shock: bool = False, final: bool = False) -> None:
        self._lines.clear()
        self.loss = _QUIET
        # Only saved tracks survive a relaunch. Identical inputs can end in different ways.
        self._endings = [
            (track, cause)
            for track, cause in self._endings
            if any(track is echo for echo in game.echoes)
        ]
        if isinstance(game, Convoy):
            if game.echoes:
                self._say(game, "guard", SCRIPT["kit_cv_guard"])
        elif shock:
            self._say(game, "shock", SCRIPT["kit_alive"])
        elif final:
            self._say(game, "last", SCRIPT["kit_last"])
        elif game.mission == 1 and any(
            side == "left" for tr in game.echoes for _, _, side in tr.relay_windows
        ):
            self._say(game, "promise", SCRIPT["mara_cross"])
        elif game.mission == 2 and paired_relays(game.echoes):
            self._say(game, "middle", SCRIPT["kit_middle"])
        elif game.silent_copy:
            self._say(game, "quiet", SCRIPT["kit_quiet"])
        elif len(game.echoes) == 3:
            self._say(game, "formation", SCRIPT["kit_formation"])

    def _say(self, game: Game, event: str, line: Line) -> None:
        if event in self._heard or any(name == event for _, name, _ in self._lines):
            return
        # The core can open on the very tick that a recording runs out. Its
        # tactical call takes precedence regardless of the order of the events.
        if event == "sync":
            self._lines.clear()
        elif self._lines and self._lines[0][1] in ("sync", "shock"):
            return
        start = max(game.tick, self._lines[-1][0]) if self._lines else game.tick
        # Shots can land after their echo fades. If a sync is underway, wait
        # out its half-second window to avoid cutting Kit off mid-word.
        if game.sync and not game.opened and "sync" not in self._heard:
            start = max(start, game.tick + SYNC - game.sync)
        self._lines.append((start + call_ticks(line), event, line))

    def message(self, game: Game) -> Line | None:
        if game.outcome != "flying" or not self._lines:
            return None
        end, _, line = self._lines[0]
        return line if end - call_ticks(line) <= game.tick < end else None

    def _react(self, game: Game, cue: str) -> None:
        # A passing observation can wait for another flight. Leave room for
        # a recording to end and Kit to report the handoff on the actual tick.
        end = game.tick + _CALL_TICKS
        if self._lines or end > LIMIT or any(game.tick < t.duration < end for t in game.echoes):
            return
        self._say(game, cue, SCRIPT[cue])

    def step(self, game: Game, *, enabled: bool = True, rewinds: int | None = None) -> None:
        # A call ending on this very tick finished before the rewind or death.
        # An interrupted call stays eligible on the next flight.
        if enabled and self._lines and game.tick >= self._lines[0][0]:
            _, name, _ = self._lines.pop(0)
            self._heard.add(name)
            if name == "beam":
                self._heard.add("fade")
        if game.outcome != "flying":
            if game.outcome != "won":
                self._endings.append((game.track, game.outcome))
                if enabled:
                    self.loss = self._loss(game, rewinds)
            return
        if not enabled:
            self._lines.clear()
            return
        if isinstance(game, Convoy):
            if game.tick == 56 * HZ:
                self._say(game, "dock", SCRIPT["mara_cv_dock"])
            for event in game.events:
                if event.kind == "raid" and not game.echoes:
                    self._say(game, "raiders", SCRIPT["mara_cv_inbound"])
                elif event.kind == "fade" and game.tick < 53 * HZ:
                    self._say(game, "handoff", SCRIPT["kit_cv_gap"])
            # The last three-lane attack has resolved at every difficulty by 41s.
            if game.tick == 41 * HZ and game.hull == game.max_hull:
                self._react(game, "mara_watch_wave")
            elif game.missed and game.missed[0][0] == game.tick and game.tick <= 53 * HZ:
                self._react(game, "mara_watch_crew")
            return
        if game.jammed and game.tick == 4 * HZ:
            self._say(game, "blind", SCRIPT["kit_blind"])
        if game.jammed and game.tick == BLACKOUT_PULSES[0][0] and game.echoes:
            # Counting late would cue the pilot to cross after the long flash.
            self._react(game, "kit_count")
        if game.mission == 3 and game.tick == 5 * HZ:
            self._say(game, "question", SCRIPT["mara_age"])
        for event in game.events:
            if event.kind == "unlock":
                # Give Kit a beat of silence after Mara's realization in Fracture.
                cue = ("kit_opening", "mara_back", "kit_vault", "", "kit_signal")[game.mission]
                if cue:
                    self._say(game, "sync", SCRIPT[cue])
            elif event.kind == "node":
                self._say(game, "node", SCRIPT["kit_node"])
            elif event.kind == "destroy" and game.mission == 0:
                if game.tick <= OPEN - _CALL_TICKS or game.opened:
                    self._react(game, "mara_watch_turret")
            elif event.kind == "hunter":
                self._say(game, "mark", SCRIPT["kit_mark"])
            elif event.kind == "mirror":
                self._say(
                    game, "copies", SCRIPT["kit_red" if len(game.echoes) > 1 else "kit_copies"]
                )
            elif event.kind == "fade":
                echo = game.echoes[event.owner - 1]
                cause = next((why for track, why in self._endings if track is echo), None)
                if cause == "beam" and not game.turret_hp:
                    self._say(game, "beam", SCRIPT["kit_beam"])
                elif cause == "rewind":
                    self._say(game, "fade", SCRIPT["kit_rewound"])
                elif cause in ("beam", "hit", "strike"):
                    self._say(game, "fade", SCRIPT["kit_death"])
                else:
                    self._say(game, "fade", SCRIPT["kit_fade"])
        if game.mission == 1 and game.opened and game.tick == game.opened + _CALL_TICKS:
            self._react(game, "mara_watch_soda")
        elif game.tick == 5 * HZ:
            if game.mission == 2 and not game.echoes:
                self._react(game, "mara_watch_stripe")
            elif game.silent_copy:
                self._react(game, "mara_watch_quiet")

    def _loss(self, game: Game, rewinds: int | None) -> Line:
        if game.outcome == "timeout":
            cue = ("mara_timeout", "mara_nav", "kit_purge", "mara_lock", "kit_sent")[game.mission]
            return _QUIET if game.jammed else SCRIPT[cue]
        if rewinds == 0:
            return _QUIET
        if game.outcome == "convoy":
            line = SCRIPT["kit_cv_lost"]
        elif game.mirror_hit:
            line = SCRIPT["kit_avoid"]
        elif rewinds == 1 and not game.jammed:
            line = SCRIPT["mara_few"]
        elif game.outcome == "rewind":
            if not game.track.volleys:
                line = SCRIPT["kit_unarmed"]
            elif game.opened:
                line = SCRIPT["kit_ready"]
            elif route := sustained_relay(game.track):
                if game.mission == 1 and route[1] == "right":
                    return _QUIET
                if game.mission in (0, 2) and any(sustained_relay(tr) for tr in game.echoes):
                    squad = (*game.echoes, game.track)
                    if (
                        paired_relays(squad)
                        or len({s for tr in squad for _, _, s in tr.relay_windows}) < 2
                    ):
                        return _QUIET
                    line = SCRIPT["kit_gap"]
                elif game.mission in (3, 4):
                    return _QUIET
                else:
                    line = SCRIPT["kit_wait" if game.mission == 1 else "kit_keep"]
            elif game.stats[0].left or game.stats[0].right:
                line = SCRIPT["kit_short"]
            else:
                line = SCRIPT["kit_alone"]
        else:
            self._deaths += 1
            if self._deaths == 1 and not game.mission:
                return SCRIPT["kit_alive"]
            if game.jammed:
                line = SCRIPT["kit_think"]
            elif game.outcome == "beam":
                line = SCRIPT["mara_sweep"]
            elif game.opened:
                line = SCRIPT["mara_lost"]
            else:
                line = SCRIPT["mara_dark"]
            # Mara can only react to this flight. Kit remembers the others.
            if line in self._retries:
                if self._deaths >= 3 and SCRIPT["kit_again"] not in self._retries:
                    line = SCRIPT["kit_again"]
                elif self._deaths >= 5:
                    line = SCRIPT["kit_think"]
        if line in self._retries:
            return _QUIET
        self._retries.add(line)
        return line

"""Marigold's forward glass, between the captain's readouts and power console."""

from functools import lru_cache
from math import atan2, cos, degrees, sin, tau

import pygame as pg

from . import fleet
from .blackout import crossing_tick
from .cinema import Cinema, art, resized
from .convoy import DIVE, LANES, STAGING_Y, WAVES, Convoy, route
from .escort_art import MINT, backdrop, kestrel
from .fleet import ease
from .graphics import DARK, ECHO, GOLD, LINE, ORANGE, TEAL, WHITE, Canvas, px, sprite, tint
from .scene import CRIMSON, ghost, node, reflection
from .sim import (
    CORE,
    CROSS_START,
    CROSS_X,
    HUNTER_PERIOD,
    HUNTER_START,
    HUNTER_WINDUP,
    HZ,
    LIMIT,
    NODE,
    NODE_LOCK,
    OPEN,
    RELAYS,
    SYNC,
    TURRET,
    Game,
    Point,
)
from .skies import sky

STEEL = (36, 52, 71)
EDGE = (102, 134, 154)


def _glass(c: Canvas, lamp: bool, flare: int, safe: bool) -> None:
    """Inclined window pillars, the foredeck and its signal mirror."""
    for side in (-1, 1):
        for offset, width, shade in (
            (0, 74, DARK),
            (13, 28, STEEL),
            (29, 2, EDGE),
            (-25, 4, LINE),
            (-35, 2, GOLD),
        ):
            x = 640 + side * (480 + offset)
            c.line((x, 55), (x + side * 123, 370), shade, width)
        for j in range(7):
            x, y = 640 + side * (494 + j * 9), 126 + j * 23
            c.line((x, y), (x - 6 * side, y + 2), TEAL if j == 3 else LINE, 3)
        c.poly(
            [
                (640 + side * x, y)
                for x, y in ((640, 264), (548, 291), (421, 333), (142, 347), (142, 366), (640, 366))
            ],
            DARK,
        )
        c.line((640 + side * 638, 268), (640 + side * 422, 337), EDGE, 3)
        for j in range(14):
            x, y = 640 + side * (432 + j * 14), 348 - j * 4
            c.line((x, y), (x - 3 * side, y + 15), STEEL, 9)
            c.line((x, y), (x + 8 * side, y - 2), TEAL if j % 5 else GOLD, 2)
        # Recessed, gold-painted hull plating below the bow lamp.
        c.poly([(640 + side * x, y) for x, y in ((0, 307), (66, 307), (234, 355), (0, 355))], STEEL)
        c.line((640 + side * 69, 312), (640 + side * 210, 353), GOLD, 7)
        c.line((640 + side * 29, 311), (640 + side * 75, 353), EDGE, 2)
        for j in range(5):
            x, y = 640 + side * (76 + j * 14), 322 + j * 5
            c.line((x, y), (x + 13 * side, y + 6), DARK, 4)
    c.box(614, 302, 52, 52, DARK)
    c.box(620, 309, 40, 27, LINE)
    c.arc(640, 308, 20, -0.25, 0.5, EDGE, 4)
    c.disc(640, 308, 18, DARK)
    c.disc(640, 308, 13, GOLD if lamp else LINE, 2)
    c.disc(640, 308, 8, WHITE if lamp else TEAL if safe else ORANGE)
    if lamp and flare:
        c.glow(640, 307, 73 + 6 * flare, (222, 129, 30))
        c.line((601 - 4 * flare, 308), (679 + 4 * flare, 308), GOLD, 2)
        c.disc(640, 308, 9, WHITE)
    for i in range(3):
        c.box(625 + 11 * i, 339, 8, 4, TEAL if safe or lamp else LINE)


@lru_cache(maxsize=16)
def _carrier(index: int, linked: bool, turret: bool = True, scale: float = 0.46) -> pg.Surface:
    """Project the same articulated hulls as Kit's view at a greater distance."""
    plane = Canvas()
    plane.screen = pg.Surface(px(1280, 300), pg.SRCALPHA)
    fleet.hull(plane, index, 0, 130, link=float(linked))
    for sign, part in ((-1, "door_l"), (1, "door_r")):
        plane.img(fleet.armor(index, part), 640 + sign * (75 if linked else 26), 130)
    if turret:
        plane.img(fleet.armor(index, "turret"), 640, 220)
    return pg.transform.smoothscale_by(plane.screen, scale)


def _crossing(camera: Cinema, index: int, t: float, choice: int) -> None:
    c = camera.c
    x, y = 768 - 5 * t, 158 + 7 * sin(t * 0.51)
    linked = t >= (OPEN + SYNC) / HZ
    if t < 26:
        c.img(_carrier(index, linked), x, y + 9.2)
        if linked:
            c.disc(x, y, 13, ORANGE)
            c.disc(x, y, 7, WHITE)
            c.glow(x, y, 64, (197, 69, 13))
        for side in (-1, 1):
            a, b = x + side * 192, y + 18
            c.glow(a, b, 46, (6, 108, 143) if linked else (149, 44, 4))
            if index and t >= 4 and not linked:
                # Concentric jamming wavefronts spreading out from each dish.
                r = (0.68 * t) % 1
                c.arc(a, b, 20 + 77 * r, 0, 1, tint(TEAL, 0.64 - 0.48 * r), 1.5)
            if linked:
                c.arc(a, b, 16, 0, 1, TEAL)
        c.glow(x, y + 42, 38, (232, 66, 3))
    elif t < 29:
        camera.breakup(t - 26, y, x)
    if t >= 26:
        # The ferry keeps making headway as the wreck drifts behind.
        for j, (angle, speed, delay) in enumerate(camera.fragments[:52]):
            age = t - 26 - delay
            if age < 0:
                continue
            u = 638 + 7 * speed * cos(angle) * age / (age + 10) - 32 * age
            v = 158 + speed * sin(angle) * age / (age + 5)
            if -30 < u < 1310 and 50 < v < 380:
                fleet.fragment(c, u, v, angle + 0.7 * age, 2 + j % 13, 0.8 / (1 + age))
    # The echo holds the near relay. Kit slips underneath it on his way to the far one.
    launch = CROSS_START / HZ if index else 2
    crossing = ease((t - launch) / 1.74) * (1 - ease((t - 17) / 3))
    dive = ease((t - launch + 1.2) / 1.6) * (1 - ease((t - 19.9) / 2))
    drift = ease((t - 28) / 10)
    fx = 251 + 20 * sin(t * 0.76) + 553 * crossing + 308 * drift
    fy = 197 + 18 * sin(t * 0.88) - 12 * drift
    fy += (253 - fy) * dive
    size = 0.36 - 0.18 * dive + 0.078 * drift
    camera.dart(fx, fy, size, 2.4 + 2.2 * sin(t), t)
    if t < 18:
        ex, ey = 410 + 12 * sin(t * 0.6) - 2.7 * t, 148 + 6 * cos(t)
        camera.dart(ex, ey, 0.21 * ease((18 - t) * 4), 5 + 1.2 * sin(t), t, slot=1)
        if 15.7 <= t < 17 and camera.settings.flashes:
            for side, u, v in ((-1, ex, ey), (1, fx, fy)):
                dx, dy = x + 192 * side - u, y + 18 - v
                for n in range(3):
                    part = (4 * t + n / 3) % 1
                    p, q = u + dx * part, v + dy * part
                    c.line((p, q), (p + 0.11 * dx, q + 0.11 * dy), TEAL, 2)
    if 22 <= t < 26 and camera.settings.flashes:
        # Kit finishes the core while moving out of the debris path.
        for i in range(5):
            u = (1.9 * t + i / 5) % 1
            p = fx + 64 + (x - fx - 64) * u
            q = fy + (y - fy) * u
            c.line((p, q), (p + 14, q + 0.04 * (y - fy)), TEAL, 2)
    if choice == 0:
        for j in range(4):
            c.arc(fx, fy, 99, j / 4 + 0.04, 0.062, TEAL, 1.3)


def _approach(camera: Cinema, t: float, choice: int, docked: bool) -> None:
    c = camera.c
    final = ease((t - 42) / 14)
    approach = ease(t / 56)
    x = 542 + 292 * approach + 37 * final
    y = 208 + (1 - final) * 19 * sin(0.46 * t)
    scale = 1.06 + 0.92 * approach + 0.58 * final
    if docked:
        x, y, scale = 871, 208, 2.56
        c.img(resized(art("kestrel"), scale / 6.4), x, y)
    else:
        kestrel(c, x, y, scale, t)
    _winch(c, x + 53 * scale, y - 19 * scale, choice, final, docked)
    camera.dart(287 + 31 * sin(0.64 * t), 207 + 41 * sin(0.33 * t), 0.36, 3 + 2 * sin(t), t)


def _winch(
    c: Canvas, ax: float, ay: float, choice: int, final: float, docked: bool, mount: float = 160
) -> None:
    if choice == 0 or final or docked:
        # The starboard clamp locks around the launch after the engines cut.
        if choice == 0:
            c.line((ax, ay), (1094, mount), GOLD, 2)
            c.disc(ax, ay, 6, GOLD)
        head = ax + 17 if docked else 1094 - 41 * final
        c.line((head, mount), (1165, mount), DARK, 20)
        c.line((head, mount), (1165, mount), EDGE, 7)
        for side in (-1, 1):
            dy = 23 if docked else 38
            tip = (head - 10, mount + side * dy)
            c.line((head, mount), tip, STEEL, 12)
            c.line(tip, (head - 39, mount + side * dy), EDGE, 7)
            c.disc(head - 37, mount + side * dy, 4, MINT if docked else GOLD)
        c.disc(head, mount, 13, STEEL)
        c.disc(head, mount, 8, MINT if docked else GOLD, 2)


def _project(x: float, y: float, escort: bool = False) -> Point:
    # Match the carrier's geometry, then foreshorten the approach to the glass.
    u = 640 + (x - 640) * 0.6
    if escort:
        return u, 201 + (y - 400) * (0.27 if y < 400 else 0.36)
    return u, 142 + (min(y, TURRET[1]) - CORE[1]) * 0.6 + max(0, y - TURRET[1]) * 0.21


def _battle(camera: Cinema, flight: Game, t: float) -> None:
    c = camera.c
    x, y = _project(*CORE)
    linked = flight.opened is not None
    c.img(_carrier(flight.mission, linked, bool(flight.turret_hp), 0.6), x, y + 12)
    if linked:
        c.glow(x, y, 68, (198, 76, 19))
        c.disc(x, y, 13, ORANGE)
        c.disc(x, y, 7, WHITE)
    for (a, b), lit in zip(RELAYS, flight.lit):
        u, v = _project(a, b)
        color = TEAL if lit else GOLD if flight.tick >= OPEN else ORANGE
        c.glow(u, v, 48, tint(color, 0.6))
        c.diamond(u, v, 10, color, 0 if lit else 2)
        if flight.jammed:
            phase = (0.68 * t) % 1
            c.arc(u, v, 20 + 77 * phase, 0, 1, tint(TEAL, 0.64 - 0.48 * phase), 1.5)
    if flight.turret_hp:
        c.glow(*_project(*TURRET), 40, (195, 51, 9))
    if flight.jammed and flight.tick >= CROSS_START:
        color = TEAL if flight.crossed else GOLD
        for height in range(322, 642, 64):
            u, v = _project(CROSS_X, height)
            c.line((u, v), (u, v + 7), color, 2)
    if beam := flight.beam:
        start = _project(*TURRET)
        target = _project(*(beam.end if camera.settings.reduced and beam.active else beam.target))
        c.line(start, target, ORANGE, 8 if beam.active else 2)
        if beam.active:
            c.line(start, target, WHITE, 3)
        else:
            c.line(start, _project(*beam.end), (147, 59, 30), 2)


def _wake(camera: Cinema, flight: Game, t: float) -> None:
    """Only the wreckage keeps moving once the pilot's recording ends."""
    if t < 12:
        hull = _carrier(flight.mission, True, bool(flight.turret_hp), 0.6)
        width = hull.width // 2
        for side in (-1, 1):
            half = hull.subsurface(width if side > 0 else 0, 0, width, hull.height)
            part = pg.transform.rotozoom(half, -side * 7 * t, 1 + t / 24)
            x = 640 + side * (192 + 52 * t)
            camera.c.img(part, x, 154 + (4 + side) * t * t)
    if not camera.settings.reduced and t < 3:
        camera.breakup(t, 142)
    for j, (angle, speed, delay) in enumerate(camera.fragments[:88]):
        age = t - delay
        if age < 0:
            continue
        reach = speed * age / (age + 4)
        x = 640 + cos(angle) * reach * 1.7 - age * 9
        y = 142 + sin(angle) * reach * 0.42 + age * 2
        fleet.fragment(camera.c, x, y, angle + age / 6, 3 + j % 16, 0.88)


def _rescue(camera: Cinema, flight: Convoy, tick: int, choice: int, docked: bool) -> None:
    c = camera.c
    x, y = _project(*(route(tick) if camera.settings.reduced else flight.ship), True)
    for raider in flight.raiders:
        diving = raider.due - flight.tick <= DIVE
        dest = (x, y) if camera.settings.reduced else _project(*route(raider.due), True)
        pos: Point = (
            (LANES[raider.lane], STAGING_Y) if camera.settings.reduced else (raider.x, raider.y)
        )
        a, b = _project(*pos, True)
        angle = degrees(atan2(dest[0] - a, dest[1] - b)) if diving else 0
        c.line((a, b), dest, ORANGE if diving else (126, 65, 52), 2)
        c.glow(a, b, 43, (161, 39, 9))
        c.img(pg.transform.rotozoom(sprite("salvager"), angle, 0.65), a, b)
        c.arc(a, b, 20, 0, 1, GOLD if diving else ORANGE, 2)
    if docked:
        c.img(resized(art("kestrel"), 1 / 6.4), x, y)
    else:
        kestrel(c, x, y, 1, tick / HZ)
    _winch(c, x + 53, y - 19, choice, ease((tick / HZ - 54) / 6), docked, 173)
    hurt = flight.last_hit and flight.tick - flight.last_hit[0] < HZ
    if hurt:
        c.arc(x, y, 56, 0, 1, ORANGE, 3)
    color = ORANGE if hurt else MINT
    for i in range(flight.max_hull):
        c.box(x - 7 * flight.max_hull + 14 * i, y + 34, 11, 5, color if i < flight.hull else LINE)


def _beacon(camera: Cinema, flight: Game, tick: int) -> None:
    """Follow the red copies and the lanes that still threaten Kit after each burst."""
    c = camera.c
    contrast = camera.settings.contrast
    still = camera.settings.reduced
    last = -100.0
    for lane in sorted(flight.mirror_lanes):
        # Converging shots share a guide. Keep both sides of a spreading volley.
        if lane - last < 14:
            continue
        last = lane
        x, _ = _project(lane, 0)
        for top in range(185, 282, 16):
            c.line((x, top), (x, top + 8), DARK, 5)
            c.line((x, top), (x, top + 8), WHITE if contrast else CRIMSON, 2)
        c.poly([(x - 8, 292), (x, 303), (x + 8, 292)], WHITE if contrast else CRIMSON)
    for enemy in flight.reflections:
        if still:
            # Hold the same recorded pose as the corresponding echo below.
            p = flight.echoes[enemy.owner - 1].poses[tick - 1]
            x, y = _project(1280 - p.x, 115 + (640 - p.y) * 0.47)
            bank = -p.bank
        else:
            x, y = _project(enemy.x, enemy.y)
            bank = enemy.bank
        c.disc(x, y, 26, DARK)
        c.arc(x, y, 24, 0, 1, WHITE if contrast else (126, 32, 49))
        if enemy.charge:
            c.arc(x, y, 24, 0, 1 if still else enemy.charge, CRIMSON, 4)
            if not still and camera.settings.flashes:
                heat = enemy.charge**3 * camera.settings.flashes / 10
                c.glow(x, y + 20, 54, tint((231, 48, 38), heat))
        c.img(pg.transform.smoothscale_by(reflection(3 - round(3 * bank)), 0.8), x, y)
        c.stripes(x - 3 * enemy.owner, y - 8, WHITE if contrast else CRIMSON, enemy.owner, 9)


def _fire(camera: Cinema, flight: Game) -> None:
    c = camera.c
    escort = isinstance(flight, Convoy)
    for warning in flight.barrage:
        c.line(_project(*warning.muzzle), _project(*warning.end), (159, 66, 33))
    for f in flight.fighters:
        x, y = _project(f.x, f.y, escort)
        c.glow(x, y - 6, 21, (147, 50, 9))
        c.img(pg.transform.smoothscale_by(sprite(f.kind), 0.5), x, y)
        if f.lock:
            c.line((x, y), _project(*f.lock, escort), (193, 77, 40))
    for shot in flight.shots:
        x, y = _project(shot.x, shot.y, escort)
        c.line((x, y), (x - 0.012 * shot.vx, y + 7), ECHO[shot.owner], 1.5)
    for shot in flight.bullets:
        x, y = _project(shot.x, shot.y, escort)
        if shot.owner < -1:
            c.disc(x, y, 8 if camera.settings.contrast else 6, DARK)
            if camera.settings.contrast:
                c.disc(x, y, 7, WHITE)
            c.diamond(x, y, 6, CRIMSON)
            c.disc(x, y, 2, WHITE)
            continue
        if camera.settings.contrast:
            c.disc(x, y, 6, WHITE)
        c.disc(x, y, 4, ORANGE)
        c.disc(x, y, 2, WHITE)


def _formation(camera: Cinema, flight: Game, tick: int) -> None:
    c = camera.c
    tracks = (flight.track, *flight.echoes)
    for slot in reversed(range(len(tracks))):
        track = tracks[slot]
        if slot and not 0 < flight.tick < track.duration:
            continue
        pose = track.poses[tick - 1] if tick else flight.pilot
        x, y = _project(pose.x, pose.y, isinstance(flight, Convoy))
        bank = 3 + round(3 * pose.bank)
        color = ECHO[slot] if slot else TEAL
        c.glow(x, y + 17, 34, tint(color, 0.65))
        ship = ghost(bank, slot) if slot else sprite(f"pilot{bank}")
        icon = pg.transform.smoothscale_by(ship, 0.8)
        c.img(icon, x, y)
        if slot:
            c.img(icon, x, y)
            c.stripes(x - slot * 3, y + 11, color, slot, 7)
        else:
            c.diamond(x, y, 7, DARK)
            c.diamond(x, y, 4, WHITE)


def _strike(camera: Cinema, x: float, y: float, r: float, age: int) -> None:
    c = camera.c
    c.line(_project(*CORE), (x, y), ORANGE, 7)
    c.line(_project(*CORE), (x, y), WHITE, 2)
    c.arc(x, y, r, 0, 1, WHITE, 3)
    c.arc(x, y, r - 5, 0, 1, ORANGE, 5)
    heat = 1 - age / (HZ / 3)
    if not camera.settings.flashes or camera.settings.reduced or heat <= 0:
        return
    c.glow(x, y, 112, tint((254, 84, 16), heat * camera.settings.flashes / 10))
    for i in range(12):
        a = i * tau / 12
        reach = r + (18 + 11 * (i % 3)) * (1 - heat)
        end = reach + 24 * heat
        c.line(
            (x + cos(a) * reach, y + sin(a) * reach),
            (x + cos(a) * end, y + sin(a) * end),
            GOLD,
            2,
        )


def _hunter(camera: Cinema, flight: Game, plotted: int | None) -> None:
    """Keep the lock fixed on the glass even after the chosen echo has faded."""
    c = camera.c
    nx, ny = _project(*NODE)
    color = TEAL if flight.node_down else GOLD
    label = "NODE"
    if flight.tick >= NODE_LOCK + HUNTER_WINDUP:
        label = "NODE HIT" if flight.node_down else "NODE INTACT"
    c.line((260, 139), (nx - 21, ny - 36), color, 2)
    c.box(188, 125, 132, 28, DARK)
    c.mono(label, 254, 139, color, 16, "center")
    node(c, nx, ny, flight.node_down)

    target = flight.hunter
    if target is None:
        return
    x, y = _project(target.x, target.y)
    r = target.radius * 0.6
    age = (flight.tick - HUNTER_START) % HUNTER_PERIOD
    lock = flight.tick - age
    sent = plotted is not None and lock <= plotted <= flight.tick and plotted < lock + HUNTER_WINDUP
    charge = target.charge
    if camera.settings.reduced:
        charge = int(charge * 4) / 4
    c.arc(x, y, r, 0, 1, DARK, 9)
    if target.active:
        _strike(camera, x, y, r, age - HUNTER_WINDUP)
    else:
        c.arc(x, y, r, 0, 1, ORANGE, 3)
        c.arc(x, y, r, 0, charge, GOLD, 5)
    color = TEAL if sent else GOLD
    for i in range(4):
        c.arc(x, y, r + 7, i / 4 - 0.035, 0.07, color, 3)

    # Put the echo ID on the side away from the node and keep the charge visible.
    side = -1 if x < nx else 1
    u, v = x + side * (r + 46), y - 5
    c.line((x + side * (r + 7), v), (u, v), color, 2)
    c.box(u - 30, v - 15, 60, 30, DARK)
    c.mono(f"E{target.owner}", u - 10, v, WHITE, 16, "center")
    # The bow lamp can cover the bottom of the ring on very low passes.
    c.box(u - 30, v + 13, 60 * charge, 2, WHITE if target.active else GOLD)
    if sent:
        c.line((u + 4, v), (u + 10, v + 6), TEAL, 3)
        c.line((u + 10, v + 6), (u + 20, v - 6), TEAL, 3)
    else:
        c.stripes(u + 6, v, ECHO[target.owner], target.owner, 9)


def _recorded(
    camera: Cinema, flight: Game, t: float, choice: int, docked: bool, plotted: int | None
) -> None:
    still = camera.settings.reduced
    if not isinstance(flight, Convoy) and flight.outcome == "won":
        _wake(camera, flight, 4.5 if still else t - flight.tick / HZ)
        return
    # Hold the latest key pose between events. A short echo still expires on its own tick.
    tick = flight.tick
    if still and tick:
        if isinstance(flight, Convoy):
            tick = WAVES[flight.wave - 1][0] if flight.wave else 1
            if docked:
                tick = LIMIT
        elif flight.mission == 3:
            # A mark may outlive its echo. Freeze on each actual lock and impact.
            last = min(tick, max((track.duration for track in flight.echoes), default=0))
            lock = last - (last - HUNTER_START) % HUNTER_PERIOD
            pose = lock + HUNTER_WINDUP if tick >= lock + HUNTER_WINDUP else lock
            tick = max(1, pose, OPEN if tick >= OPEN else 0, flight.opened or 0)
        elif flight.mission == 4:
            # Reframe at each warning and scan, even across the eight-second rollover.
            warning = tick - (flight.copy_age + HZ) % (8 * HZ)
            scan = warning + HZ
            tick = max(
                1,
                scan if tick >= scan else warning,
                OPEN if tick >= OPEN else 0,
                flight.opened or 0,
            )
        else:
            crossing = crossing_tick(flight) if flight.crossed else 0
            keyframes = (1, 4 * HZ, CROSS_START, crossing or 0, OPEN)
            tick = flight.opened or max(k for k in keyframes if k <= tick)
    if isinstance(flight, Convoy):
        _rescue(camera, flight, tick, choice, docked)
    else:
        _battle(camera, flight, 0 if still else t)
        if flight.mission == 4:
            _beacon(camera, flight, tick)
    if not still:
        _fire(camera, flight)
    _formation(camera, flight, tick)
    if flight.mission == 3:
        _hunter(camera, flight, plotted)


def _shutters(c: Canvas) -> None:
    """Close the cabin ports beyond the bridge pillars. Keep the lookout clear."""
    for side in (-1, 1):
        for i in range(10):
            y = 80 + i * 24
            edge = 640 + (490 + 9 * i) * side
            far = 640 + 640 * side
            c.line((edge, y + 14), (far, y), STEEL, 24)
            c.line((edge, y + 3), (far, y - 11), EDGE, 2)
            c.line((edge, y + 23), (far, y + 9), DARK, 5)
            x = 640 + side * (542 + 9 * i)
            c.line((x, y + 10), (x + side * 18, y + 8), MINT, 5)


def draw(
    camera: Cinema,
    index: int,
    t: float,
    *,
    lamp: bool = False,
    choice: int = -1,
    docked: bool = False,
    safe: bool = False,
    flight: Game | None = None,
    plotted: int | None = None,
    guarded: bool = False,
) -> None:
    """Render Marigold's view at ship time t in seconds, independent of display rate."""
    c = camera.c
    if camera.settings.reduced:
        # Change the still only when the external situation changes.
        if flight is not None or index == 2 or safe:
            t = 8.0
        elif t >= 26:
            t = 38.0
        elif t >= (OPEN + SYNC) / HZ:
            t = 20.0
        elif index and t >= 4:
            t = 8.0
        else:
            t = 0.0
    if safe:
        camera.background(t * 0.1, dawn=True, speed=9)
        c.screen.scroll(*px(0, -152))
        camera.dart(643 + 79 * sin(t), 190, 0.45, 2, t, power=1.8)
    else:
        if index == 2:
            c.screen.blit(backdrop(), (0, 0))
        else:
            sky(c, index, t)
            c.screen.scroll(*px(0, -113))
        for x0, y0, depth in camera.stars:
            x = (x0 - 14 * depth * t) % 1440 - 80
            c.line((x, y0), (x + 4 * depth, y0 - depth), tint(WHITE, depth * 0.53))
        if flight is not None:
            _recorded(camera, flight, t, choice, docked, plotted)
        elif index == 2:
            _approach(camera, t, choice, docked)
        else:
            _crossing(camera, index, t, choice)
    if guarded:
        _shutters(c)
    _glass(c, lamp, 0 if camera.settings.reduced else camera.settings.flashes, safe)

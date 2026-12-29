# Game art

## Rendering the fleet

Run `uv sync --locked --python 3.13 --group art`, then use these commands from the repository root.
The renderers share geometry and lighting code in `tools/models.py`. Players
use the bundled assets in `echo/assets/` and need no rendering tools.

| Command | Output |
| --- | --- |
| `uv run --no-sync python tools/models.py` | Seven pilot bank angles, base escort, Carrier, turret and doors |
| `uv run --no-sync python tools/armory.py` | Carrier launch bays and four specialist escorts |
| `uv run --no-sync python tools/stations.py` | Jammer and Vault hulls, wings, dishes and clamps |
| `uv run --no-sync python tools/flagships.py` | Hunter and Beacon hulls, wings, blades and vanes |
| `uv run --no-sync python tools/cinema_models.py` | Marigold ferry, nine fighter angles and a damaged fighter in `story/` |
| `uv run --no-sync python tools/kestrel.py` | Kestrel rescue launch with twelve illuminated windows in `story/kestrel.png` |
| `uv run --no-sync python tools/model_icon.py` | Mac app icon `icon.icns` and Windows and Linux icon `icon.png` |

[The fleet renderer](echo/fleet.py) animates the same parts in briefings,
story scenes and combat. [Orbital scenery](echo/skies.py) combines bundled
backgrounds with procedural effects.

## Generated images

The built-in image generator produced these five PNGs. Sizes below are the
actual bundled dimensions. The original prompts record the requested sizes.

| File under `echo/assets/` | Use | Pixels |
| --- | --- | --- |
| `cover.png` | Title screen | 1672 × 941 |
| `orbit.png` | Orbital background | 1672 × 941 |
| `story/dawn.png` | Sunrise backdrop | 1672 × 941 |
| `story/kit.png` | Kit’s portrait | 1254 × 1254 |
| `story/mara.png` | Mara’s portrait | 1254 × 1254 |

## Character animation

The built-in generator also produced four 1536 × 1024 transparent sheets.
Each contains six 512-pixel square poses. See the [character sheets and
prompts](DAWN_ART.md). The game selects mouth shapes from the recorded
voice level and draws the headset, landing lights and cabin props at runtime.

## Original image prompts

<details>
<summary>cover.png</summary>

```text
Use case: stylized-concept
Asset type: cinematic 16:9 title screen background illustration, WITHOUT TEXT. Entire edge-to-edge widescreen frame, 2048x1152.
Primary request: spectacular original high-budget hard science fiction key art of a single heroic white ceramic starfighter interceptor banking through low orbit over the midnight side of a planet in eclipse, three fine turquoise luminous contrails flying in arcs behind. Capture a sense of immense scale and supersonic speed. 
Composition: NEGATIVE SPACE CRITICAL. Reserve the left 46 percent as very dark blue black empty space with sparse pinprick stars, no bright highlights, for title graphics added later. On the RIGHT half, large, an extremely detailed, sharply focused ship seen from a close elevated forward three-quarter angle, ENTIRELY within frame, nose pointing diagonally down LEFT towards center of frame, engines pointing off upper right edge with dazzling electric cyan plasma trails. Ship center at 73% across and 47% down. Strong, iconic swept delta wings hiked in a steep bank, split twin jet nozzles, sleek sharp raptor-like white body with fine charcoal panels, a slim black glass cockpit canopy and a few bold, graphic, rich vermilion orange racing stripes on the wings and nose. Realistic aero-space detailing, fine decals, exposed machinery, long angular wings. Dramatic golden sunrise grazes the white hull. A massive dark planet with a diagonal, thin atmospheric rim light and clouds curves through the LOWER RIGHT, bright copper sunrise flaring behind the ship, tiny orange city lights glint in the night. A few tiny defocused glints and flecks of debris streak by, beautiful cinematic lens effects. Deep petrol blues, warm fiery orange accents. High contrast, elegantly restrained composition, tactile photoreal 3D matte painting with a premium space opera poster finish, exquisite detail.
Avoid: text, letters, logos, UI, borders, any extra ships, planets or moons, exploding ships, weapons fire, any bright objects on the left.
```

</details>

<details>
<summary>orbit.png</summary>

```text
Use case: photorealistic-natural
Asset type: 16:9 widescreen orbital space photograph background plate for overhead spaceflight. 2048x1152, NO ships.
Primary request: A breathtaking high altitude orbital photograph across the shadowed night side of an Earth-like planet with a thin, blue luminous upper atmosphere and beautiful finely textured midnight cloud cover catching slivers of teal blue light and scattered networks of tiny warm gold city lights in the dark, immense scale, partially eclipsed by deep shadow. The thin curved horizon slopes UP from the lower left edge near y=80% of the frame towards the upper right at y=32%, a delicate blue rim of light. Upper left sky is deep navy blue-black outer space with subtle Milky Way star clusters and a whisper of blue nebula. Restrained cinematic photographic exposure, crisp and detailed, mostly VERY DARK, low contrast to keep foreground action readable, no blinding sunlight. Subtle warm amber light at far right edge. NO other planets, NO vehicles or objects, no laser trails. No graphics, no UI or text. Edge to edge landscape photo.
```

</details>

<details>
<summary>story/mara.png</summary>

```text
Use case: stylized-concept
Asset type: original sci-fi game dialogue portrait, tightly composed square 1:1.
A head and shoulders close-up of MARA, heroic civilian spaceship ferry captain, 34 year old woman with warm tawny olive skin, dark expressive brown eyes, freckles on her nose and cheeks, chin length tousled black hair swept to one side. Wearing a weathered marigold-orange high collared pressure jacket, a small radio earpiece with slim boom microphone. A calm, brave face confronting danger, a subtle hint of wry affection. A few blurred warm instrument lights and black bulkheads behind her. Turned slightly toward screen RIGHT, BOTH eyes visible and face centered filling most of frame, top of hair in frame, cool cyan rim light from one side, warm gold sunrise skimming cheeks. Painterly modern graphic novel portrait with realistic proportions, tactile 3D space opera key art, distinct brushwork, cinematic strong shadows and highlights. Sharp and iconic even as a small thumbnail. No text, symbols, letters, panels, borders, logos or HUD.
```

</details>

<details>
<summary>story/kit.png</summary>

```text
Use case: stylized-concept
Asset type: original sci-fi game dialogue portrait, tightly composed square 1:1.
A head and shoulders close-up of KIT, 25 year old man, young adult starfighter pilot with warm tawny olive skin, short dark hair, strong dark brows and brown eyes, freckles on his cheeks and nose. He wears a detailed futuristic open faced white ceramic space helmet with a vermilion orange racing stripe, an open transparent visor and a small boom microphone. A white pressure suit with charcoal trim. Determined eyes, a glint of a roguish smile, very human, warm. Turned slightly toward screen RIGHT, BOTH eyes visible and face centered filling most of the frame, top of helmet in frame. A few cyan lights on cockpit panels softly out of focus behind him. Cool cyan edge light from one side, warm orange sunrise skimming cheeks. Painterly modern graphic novel portrait with realistic proportions, tactile 3D space opera key art, distinct brushwork, cinematic strong shadows and highlights. Sharp and iconic even as a small thumbnail. No text, symbols, letters, panels, borders, logos or HUD.
```

</details>

<details>
<summary>story/dawn.png</summary>

```text
Use case: stylized-concept
Asset type: 16:9 widescreen vista background plate, cinematic 2048x1152 full bleed, horizontal landscape.
A breathtaking view from a spaceship racing above the edge of a planet at golden dawn. A vast downy ocean of extremely finely detailed luminous golden and apricot sunlit clouds rolling over the night side of a blue Earthlike planet, low fiery warm Sun just peeking over the distant horizon on the far RIGHT at x=82%, y=48%, long rays and huge scale. The curve of the planet very subtly slopes up toward the right. The upper part is DEEP dark ink blue space full of tiny sparkling stars, faint teal nebula on upper left. Warm sunrise spreading to right, dark soft blue clouds in the shadows towards the left. Midframe left area fairly dark and low contrast so spaceships can be added in the game. Breathtaking cinematic matte painting, realistic orbital photography, elegant and optimistic, premium sci-fi screen still. Borderless. NO spacecraft, NO buildings, NO city, NO text, NO UI, NO decorations, NO other planets. Just the sun rising through the softly glowing veil of atmosphere high over billowing clouds.
```

</details>

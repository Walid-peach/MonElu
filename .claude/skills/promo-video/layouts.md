# Scene layouts

Every scene in `slides.json` picks one `layout` and fills its fields.
The canvas is 1080x1350; content sits between x=72 and x=1008.

## Fields every scene takes

| Field | Meaning |
| --- | --- |
| `layout` | One of the eight below. |
| `label` | Coral mono text, top right. |
| `title` | Inter title, a string with `\n` breaks or an array of lines. HTML is allowed: `<span class="o">` coral, `<span class="gr">` grey, `<span class="sm">` 60% size. |
| `title_top`, `title_size` | Override the layout's title position and size in px. Too-wide titles shrink to fit. |
| `min_dur` | Shortest the scene may be, in seconds (default 4). The voice stretches it. |
| `name`, `bottom` | Override the top-left name and the bottom tag for this scene only. |

## Timing values

Every field named `at` or ending in `_at` says when a beat happens, relative to the scene's spoken phrases.
`2` means "when phrase 2 starts" (phrases count from 0 inside the scene).
`[0, 1.2]` means "1.2 s after phrase 0 starts".
An index past the last phrase clamps to the last phrase.
Each beat also plays its motion sound, so the sound lands on the word.

## `stat`: a square shrinks from before to after

Title 200 / 136.
`before` and `after` are `{label, value}`; the after square's area is to scale.
`caption` is a grey line under the squares.
`at.shrink` (default `[0, 1.2]`) starts the shrink, `shrink_dur` (default 1.6) sets its length.
Sounds: sweep on start, tick on landing.

## `bar`: one stacked bar and its legend

Title 330 / 112.
`parts` is a list of `{name, value, display?, color?}`; the first part is the hero and pulses.
`inside` is the text in the hero segment (default: its value).
`format` is `{prefix, suffix, decimals}` for the legend values.
`at.build` (default 0) slides the segments in, `at.pulse` (default `[0, 2.4]`) pulses the hero.
Sounds: a tick per segment, a thump on the pulse.

## `qa`: numbered questions, each with an answer pill

Title 250 / 116.
`rows` is a list of `{q, a, style?, q_at?, a_at?}`, up to four.
`q` is one line or two (array or `\n`).
`style` is `muted`, `accent` or `dark` (default: in that order).
`q_at` defaults to phrase `1 + 2i` and `a_at` to `2 + 2i`, so a script of "intro, q1, a1, q2, a2..." needs no timing.
Sounds: tick on each question, pop on each answer.

## `grouped-bars`: up to three small bar charts over the same names

Title 200 / 104.
`names` labels the rows (two or three).
`charts` is a list of `{label, values, max?, prefix?, suffix?, decimals?, tone?, colors?, at?}`; `tone` is `accent` (coral, salmon, navy) or `dark` (navy, dark grey, grey).
`at.labels` (default 1) fades the chart labels in; each chart's `at` (default phrase k+1) grows its bars.
Sounds: a tick per chart.

## `dots`: a grid that fills in, then a chime

Title 300 / 132.
`rows` and `cols` (default 6 x 18), `filled` (default all), `caption`.
`at.fill` (default 0) starts filling row by row, `at.chime` (default 1) plays the chime; the fill paces itself to end by the chime.
Keep `rows` at 9 or fewer with a two-line title.

## `arrow-pill`: faded text lines, an arrow, then a pill

Title 700 / 116 (the title sits under the drawing).
`pill` text, `icon` `x`, `check` or `none`, `pill_color`, `line_widths` (the fake text lines).
`at.arrow` (default 1) draws the arrow, `at.pill` (default 2) pops the pill.
`sound` is the pill's sound: `buzz` (default), `chime`, `pop` or `thump`.

## `before-after`: horizontal bars, the last one a dashed target

Title 300 / 136.
`rows` is a list of `{label, value, text?, tone?, at?}`; `tone` is `muted`, `accent`, `dark` or `target` (dashed outline).
Defaults: `muted`, `accent`, `target` in that order, each row at its own phrase.
`max` sets the full-width value, `captions` are grey lines under the bars, `format` formats values without `text`.

## `cta`: a card with a checklist, then a button

Title 200 / 128.
`kicker` (small navy caps), `headline` (lines; the last one is coral when there are two or more), `items` (checklist), `button` (navy pill).
`at.card` (default 1), `at.items` (default `[1, 1.0]`) with `items_step` seconds between items (default 0.7), `at.button` (default 3).
Sounds: pop on the card, a tick per item, chime on the button.

## Colors

The default palette is warm ivory and coral:

| Name | Hex | Used for |
| --- | --- | --- |
| `bg` | `#F5EFE2` | warm ivory background |
| `o` | `#ED725B` | coral, the main accent |
| `lo` | `#F0A08A` | muted salmon, the light accent |
| `do`, `navy` | `#111827` | deep navy: third bar series, kicker, dark pills, the CTA button |
| `pale`, `tint` | `#F3C7A9` | soft peach: number circles, light segments |
| `ink` | `#1B2023` | dark charcoal text |
| `ink2`, `g` | `#3D4246`, `#6B6760` | dark grey bars, grey text |
| `card` | `#FBF7EF` | card and target fill |
| `wash`, `track`, `line`, `rule`, `chip`, `muted` | `#EADFCB`, `#EBE3D2`, `#E3D9C5`, `#DDD2BE`, `#E4DAC7`, `#B8AE9C` | unfilled dots, tracks, dividers, muted bars |

Text on colored fills stays white.
Named colors in `color`, `pill_color` and `colors` come from this palette.
Any `#RRGGBB` works too.
Override palette entries under `"palette"` in `slides.json` or `brand.json`.

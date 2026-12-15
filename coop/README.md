# NULLWAKE v3 — the cooperative game in Tabletop Simulator

2-4 players, 3 AP a turn, a station built from room tiles, an 18-card Challenge Deck as the timer and a shared quota
of 8 Resource Points. Rules: the team's rulebook (`tts/output/rulebook.pdf`, also on the table as a PDF you can page
through).

![The table](tts/overview.jpg)

## Build and load

```sh
python3 tts/build.py        # reads the team's Drive folder (NULLWAKE_SRC overrides the path)
~/.tts/tts saves load prototipler/NULLWAKE.json   # TTS 2.0's own CLI, with the game open
```

`build.py` copies every image into `~/Library/Tabletop Simulator/Mods/nullwake-v3/` and writes the save to
`Saves/prototipler/NULLWAKE.json`. The last real-time save (v2.6) is kept as `NULLWAKE-v2.6.json`.
All images are local files for now: fine on this Mac and for the video, but other players online won't see them
until they are uploaded to Steam Cloud (`cloud_urls.json`, as in `../realtime/tts`).

## What the table does

- **SETUP GAME** shuffles the Exploration Deck, with the Exit Tile always the bottom card, and the Challenge Deck.
- A room tile dropped on the station lands on the grid, face up; Q / E turn it a quarter at a time.
- A Resource Room gets its Resource Token as it is revealed. Tokens snap into the 8 slots of the Quota Tracker.
- **DRAW CHALLENGE** ends the round: last round's card goes to the discard pile (a monster that hunted leaves with
  it), and one matching Challenge Card is drawn (rulebook p. 12: a card with no matching room goes back; with no
  possible match nothing resolves). Hazard tokens are put on every matching revealed room.
- HP chips snap to the hearts of the character sheets.

Everything else — AP, moving figures and monsters, damage — the players do by hand, as on a real table.

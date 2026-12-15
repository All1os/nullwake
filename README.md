# NULLWAKE

NULLWAKE is a cooperative sci-fi survival board game for 2 to 4 players, played in Tabletop Simulator. You are researchers trapped aboard ORPHEON, an abandoned research space station. The evacuation point is missing from your map, and something is moving in the corridors. Explore the station room by room, collect supplies and get the whole crew out before the Challenge Deck runs out. You all win or lose together.

![A game of NULLWAKE in Tabletop Simulator](coop/tts/overview.jpg)

## How to win

You win the moment all three are true:

1. **Find the exit.** The Exit Tile is always the last card of the Exploration Deck.
2. **Meet the quota.** Collect 8 Resource Points to fill the 8 slots of the Quota Tracker.
3. **Evacuate together.** Every surviving player stands on the Exit Tile with at least 1 HP.

You lose if everyone is at 0 HP, or if the last Challenge Card resolves before you win.

## A round

Each player has one turn a round, clockwise, with 3 Action Points (AP). Unused AP are lost.

| Action | Cost | What you do |
| --- | --- | --- |
| Move | 1 AP | Enter an adjacent room through an open corridor. |
| Explore | 1 AP | Reveal the top Room Tile and place it next to your room, corridor to corridor. |
| Run | 2 AP | Move through up to 3 connected rooms. |
| Heal | 2 AP | Restore 2 HP to yourself or a teammate in your room. |
| Collect | 1 AP | Move the Resource Token from your Resource Room to the Quota Tracker. |

After every turn the active monster moves 1 room toward the nearest player. After the last turn comes the Challenge Phase: one Challenge Card is drawn. Hazards (Falling Debris, Flood, Black Hole, Earthquake) put their token on every matching revealed room; a Monster card brings the Scraper, the Anomaly or the Carrier onto a free Monster Room for one round.

| Character | HP | Ability |
| --- | --- | --- |
| Doctor | 3 | Heals for 1 AP. |
| Miner | 3 | Breaks a wall to open a passage. |
| Soldier | 4 | Takes some of a teammate's damage, swims across flooded rooms. |
| Scout | 3 | Gives another player 1 AP each round. |

The full rules are in the team's rulebook: [rulebook.pdf](coop/tts/output/rulebook.pdf). It is also on the table, as a PDF you can page through.

## In Tabletop Simulator

- **SETUP GAME** shuffles both decks, with the Exit Tile always at the bottom of the Exploration Deck.
- A Room Tile dropped on the station snaps to the grid face up; Q and E turn it a quarter at a time.
- A Resource Room gets its Resource Token as it is revealed. Tokens snap into the Quota Tracker slots, HP chips onto the hearts.
- **DRAW CHALLENGE** ends the round: it discards last round's card (the monster that hunted leaves with it), draws a card that can resolve and places the hazard tokens.

More about the table and how it is built: [coop/README.md](coop/README.md).

**Getting the table.** The Steam Workshop page still has the earlier real-time version (v2.6). The v3 table is built with `python3 coop/tts/build.py` from the team's art folder. Its images are local files for now, so the save only shows them on the computer that built it.

## Versions

See the [changelog](CHANGELOG.md). Up to v2.6 NULLWAKE was a real-time dice race: its rules and table are in [realtime](realtime/README.md). Version 0.1, called Kingbound, was a turn-based design in [turn-based](turn-based).

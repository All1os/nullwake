-- NULLWAKE v3: the cooperative game (rulebook of December 2026). Written by build.py into the save.
-- The table helps without playing for anyone: room tiles snap to the station grid and to quarter turns,
-- SETUP GAME shuffles both decks (the Exit stays the bottom room tile), and DRAW CHALLENGE turns up the
-- round's Challenge Card, applying the rulebook's rule for a card with no matching room: it goes back into
-- the deck and another is drawn. Everything else (AP, HP, tokens, figures) the players move by hand,
-- as on a real table.
L = JSON.decode([==[__LAYOUT__]==])
state = {drawn = 0, round = 1, given = {}}
-- One button press at a time. Global so a test can read it; it also clears itself after 4 seconds, so a
-- callback that never comes can't lock the buttons for the rest of the game.
NW_BUSY = false
NW_TOKEN = {}
local function setBusy()
  NW_BUSY = true
  local mine = {}
  NW_TOKEN = mine
  Wait.time(function() if NW_TOKEN == mine then NW_BUSY = false end end, 4)
end

function onSave() return JSON.encode(state) end

function onLoad(saved)
  if saved and saved ~= "" then
    local ok, s = pcall(JSON.decode, saved)
    if ok and type(s) == "table" and s.drawn then state = s end
    state.round, state.given = state.round or 1, state.given or {}
  end
  updateStatus()
end

-- ------------------------------------------------------------ finding things
local function near(p, q, r) return math.abs(p.x - q[1]) < r and math.abs(p.z - q[2]) < r end

-- The deck or the single card lying at a place (a deck of one is a card in TTS).
function pileAt(pos)
  for _, o in ipairs(getObjects()) do
    if (o.type == "Deck" or o.type == "Card") and near(o.getPosition(), pos, 1.4) then return o end
  end
  return nil
end

local function countAt(pos)
  local p = pileAt(pos)
  if not p then return 0 end
  if p.type == "Deck" then return p.getQuantity() end
  return 1
end

local function entriesOf(pile)
  if pile.type == "Deck" then return pile.getObjects() end
  return {{guid = pile.getGUID(), gm_notes = pile.getGMNotes(), name = pile.getName()}}
end

local function chalKind(notes) return (notes or ""):match("^chal:(%a+):") end

-- Room tiles revealed on the station: face-up room cards outside the decks, by kind.
function revealedRooms()
  local rooms = {}
  for _, o in ipairs(getObjects()) do
    if o.type == "Card" and not o.is_face_down then
      local k = o.getGMNotes():match("^room:(%a+)")
      local p = o.getPosition()
      if k and math.abs(p.x) <= L.station[1] and math.abs(p.z) <= L.station[2] then
        rooms[k] = rooms[k] or {}
        table.insert(rooms[k], o)
      end
    end
  end
  return rooms
end

local function figureOn(room)
  local c = room.getPosition()
  for _, o in ipairs(getObjects()) do
    if o.hasTag("figure") and near(o.getPosition(), {c.x, c.z}, L.grid / 2) then return true end
  end
  return false
end

-- The kinds a Challenge Card can match (rulebook p. 12): an Environmental Hazard needs a revealed tile of its type,
-- a Monster card a free revealed Monster Tile, "a free tile has no figure on it, even a fallen one" (p. 14).
function revealedKinds()
  local kinds = {}
  for k, list in pairs(revealedRooms()) do
    if k == "monster" then
      for _, r in ipairs(list) do
        if not figureOn(r) then kinds.monster = true end
      end
    else
      kinds[k] = true
    end
  end
  return kinds
end

-- ------------------------------------------------------------ room tokens
-- A token goes in the room's corner (a wall, never a corridor), so the figures in the middle stay visible.
local function tokenPile(kind)
  for _, o in ipairs(getObjects()) do
    if o.getName() == L.token_name[kind] and near(o.getPosition(), L.tokens[kind], 0.9) then return o end
  end
  return nil
end

local function hasToken(room, kind)
  local c = room.getPosition()
  for _, o in ipairs(getObjects()) do
    if o.getName() == L.token_name[kind] and near(o.getPosition(), {c.x, c.z}, L.grid / 2) then return true end
  end
  return false
end

-- Take one token of a kind onto a room. False when the pile is empty.
local function placeToken(kind, room)
  local pile = tokenPile(kind)
  if not pile then return false end
  local c = room.getPosition()
  local dest = {c.x + L.token_off, 1.5, c.z + L.token_off}
  local n = pile.getQuantity()
  if n and n > 1 then
    pile.takeObject({position = dest, rotation = {0, 180, 0}, smooth = true})
  else
    pile.setPositionSmooth(dest, false, true)
  end
  return true
end

-- Put a token of a kind on every revealed room of that kind that has none. Returns placed, missing.
function tokensOnRooms(kind)
  local placed, missing = 0, 0
  local list = revealedRooms()[kind] or {}
  local i = 0
  for _, r in ipairs(list) do
    if not hasToken(r, kind) then
      -- one at a time: a token taken from a stack needs a moment before the stack can give the next
      i = i + 1
      Wait.time(function() if not placeToken(kind, r) then missing = missing + 1 end end, 0.35 * (i - 1))
      placed = placed + 1
    end
  end
  return placed
end

function updateStatus()
  local left = countAt(L.chal)
  local text = "Round " .. (state.round or 1) .. "  ·  " .. left .. " Challenge Cards left"
  if left == 0 then text = "Challenge Deck empty" end
  UI.setValue("nwStatus", text)
end

-- ------------------------------------------------------------ the station grid
-- A room tile dropped on the station lands on the grid, face up, turned a whole quarter (corridor to corridor).
function onObjectDrop(color, o)
  if o.type ~= "Card" then return end
  if not o.getGMNotes():match("^room:") then return end
  local p = o.getPosition()
  if math.abs(p.x) > L.station[1] or math.abs(p.z) > L.station[2] then return end
  local g = L.grid
  local r = o.getRotation()
  local spin = (math.floor((r.y + 45) / 90) % 4) * 90
  -- Explore reveals the room (rulebook §7): a tile laid on the station lies face up, whichever way it came off the deck.
  -- Turn first, then move: setRotation after a smooth move cancels the move (measured on Kingbound).
  o.setRotation({0, spin, 0})
  o.setPosition({math.floor(p.x / g + 0.5) * g, p.y, math.floor(p.z / g + 0.5) * g})
  -- A Resource Room gets its Resource Token as it is revealed (rulebook p. 8: Collect needs a Resource Tile with a
  -- token). Hazard tokens wait for their Challenge Card: "Tiles revealed later wait for a matching Challenge Card".
  if o.getGMNotes() == "room:resource" then
    Wait.time(function()
      state.given = state.given or {}
      -- once per tile: picked up and laid again after its token was collected, it gets no second one
      if not o.isDestroyed() and not o.is_face_down and not state.given[o.getGUID()] and not hasToken(o, "resource") then
        if placeToken("resource", o) then state.given[o.getGUID()] = true end
      end
    end, 0.5)
  end
end

-- Q / E turn a room tile a quarter at a time instead of TTS's small steps.
function onObjectRotate(o, spin, flip, color, old_spin, old_flip)
  if spin == old_spin or o.type ~= "Card" then return end
  if not o.getGMNotes():match("^room:") then return end
  local d = ((spin - old_spin + 540) % 360) - 180
  if math.abs(d) >= 80 then return end
  local target = (math.floor(old_spin / 90 + 0.5) * 90 + (d > 0 and 90 or -90)) % 360
  Wait.frames(function()
    if o and not o.isDestroyed() then
      local r = o.getRotation()
      o.setRotation({r.x, target, r.z})
    end
  end, 1)
end

-- A monster figure back to its place beside the board.
function returnMonster(name)
  for _, o in ipairs(getObjects()) do
    if o.hasTag("monster") and o.getGMNotes() == name then
      local h = L.monster_home[name]
      o.setRotation({0, 180, 0})
      o.setPositionSmooth({h[1], 1.6, h[2]}, false, false)
    end
  end
end

-- ------------------------------------------------------------ SETUP GAME
-- Setup steps 6-8: shuffle the room tiles with the Exit at the very bottom, shuffle the Challenge Deck.
function setupGame(player)
  if NW_BUSY then return end
  local chal = pileAt(L.chal)
  if chal and chal.type == "Deck" then chal.shuffle() end
  state.drawn, state.round, state.given = 0, 1, {}
  local rooms = pileAt(L.room_deck)
  if not rooms or rooms.type ~= "Deck" then
    broadcastToAll("Put all room tiles except the Safe Room back in the Exploration Deck first.", {1, 0.6, 0.3})
    updateStatus()
    return
  end
  local exitGuid = nil
  for _, e in ipairs(rooms.getObjects()) do
    if e.gm_notes == "room:exit" then exitGuid = e.guid end
  end
  if not exitGuid then
    rooms.shuffle()
    broadcastToAll("The Exit Tile isn't in the Exploration Deck: room tiles shuffled.", {1, 0.6, 0.3})
    updateStatus()
    return
  end
  setBusy()
  local x, z = L.room_deck[1], L.room_deck[2]
  rooms.takeObject({guid = exitGuid, position = {x + 4, 1.5, z}, rotation = {0, 180, 180}, smooth = false,
    callback_function = function(exitCard)
      rooms.shuffle()
      -- The Exit goes under the deck: the Exit card takes the deck in, so the deck lies on top of it. At once:
      -- a card left where the deck lies is soon taken into it by TTS itself, and then putObject on it fails
      -- ("Object reference not set", 2026-12-15).
      exitCard.setPosition({x, 1.0, z})
      if not exitCard.isDestroyed() and not rooms.isDestroyed() then exitCard.putObject(rooms) end
      Wait.time(function()
        NW_BUSY = false
        updateStatus()
        local d = pileAt(L.room_deck)
        local e = d and d.type == "Deck" and d.getObjects() or {}
        if #e > 0 and e[#e].gm_notes == "room:exit" then
          broadcastToAll("NULLWAKE: decks shuffled, the Exit Tile is the bottom room tile. Choose your characters and begin.",
                         {0.55, 0.85, 1})
        else
          broadcastToAll("Decks shuffled, but check the Exit Tile: it should be the bottom room tile.", {1, 0.6, 0.3})
        end
      end, 1)
    end})
end

-- ------------------------------------------------------------ DRAW CHALLENGE
-- The end of a round (rulebook p. 5, step 3, and p. 12). Last round's card is discarded (and the monster that hunted
-- leaves with it), then one matching Challenge Card is drawn and shown with what it does. A card with no match is
-- shuffled back and another drawn, until one matches: that is drawing one of the matching cards at random, so
-- that is what happens here. With no possible match, every card stays in the deck and the phase ends without
-- effect ("a returned card never counts as resolved").
function drawChallenge(player)
  if NW_BUSY then return end
  local pile = pileAt(L.chal)
  if not pile then
    broadcastToAll("The Challenge Deck is empty.", {1, 0.4, 0.3})
    return
  end
  setBusy()
  state.round = (state.round or 1) + 1
  for _, o in ipairs(getObjects()) do
    if o.type == "Card" and o.getGMNotes():match("^chal:") and near(o.getPosition(), L.chal_show, 1.4) then
      o.setPositionSmooth({L.chal_discard[1], 1.6, L.chal_discard[2]}, false, true)
      local monster = o.getGMNotes():match("^chal:monster:(%a+)")
      if monster then returnMonster(monster) end
    end
  end
  local ended = state.round - 1
  local entries = entriesOf(pile)
  local revealed = revealedKinds()
  local valid = {}
  for _, e in ipairs(entries) do
    if revealed[chalKind(e.gm_notes)] then table.insert(valid, e) end
  end
  if #valid == 0 then
    broadcastToAll("Round " .. ended .. " ends: no Challenge Card can resolve yet (no matching room is revealed). " ..
                   "Every card stays in the deck.", {1, 0.8, 0.3})
    NW_BUSY = false
    updateStatus()
    return
  end
  local pick = entries[1]
  local reshuffle = false
  if not revealed[chalKind(pick.gm_notes)] then
    broadcastToAll(pick.name .. ": no matching room, so it goes back into the deck and another card is drawn.", {1, 0.8, 0.3})
    pick = valid[math.random(#valid)]
    reshuffle = true
  end
  local show = {L.chal_show[1], 1.6, L.chal_show[2]}
  local function shown()
    state.drawn = state.drawn + 1
    local left = countAt(L.chal)
    local kind = chalKind(pick.gm_notes)
    broadcastToAll("Round " .. ended .. " ends: " .. pick.name .. ". " .. L.text[kind], {1, 0.55, 0.35})
    if kind ~= "monster" then
      local n = tokensOnRooms(kind)
      if n > 0 then
        broadcastToAll(n .. " " .. L.token_name[kind] .. (n > 1 and "s" or "") .. " placed." ..
                       (kind == "debris" and " Move each onto the opening it blocks." or ""), {0.8, 0.8, 0.8})
      end
    end
    if left == 0 then
      broadcastToAll("That was the last Challenge Card: if the crew hasn't won now, the mission is lost.", {1, 0.3, 0.3})
    end
    NW_BUSY = false
    updateStatus()
  end
  if pile.type == "Card" then
    pile.setRotation({0, 180, 0})
    pile.setPositionSmooth(show, false, false)
    Wait.time(shown, 0.8)
  else
    pile.takeObject({guid = pick.guid, position = show, rotation = {0, 180, 0}, smooth = true})
    Wait.time(function()
      local rest = pileAt(L.chal)
      if reshuffle and rest and rest.type == "Deck" then rest.shuffle() end
      shown()
    end, 0.8)
  end
end

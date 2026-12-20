-- Cea Höijer is registered under four more names: with a nickname in the middle, misspelled, and
-- as only "Cea" in the Oilers cups. None of them ever played on the same day as Cea Höijer or as
-- each other, and no other player in the cups is called Cea. "Cea" has an average close to Cea
-- Höijer's, who also played the same Oilers series under the full name.

-- Cea -> Cea Höijer
INSERT OR IGNORE INTO cup_player_mappings (alias_player_id, canonical_player_id, alias_name, canonical_name, mapping_reason)
SELECT 4782, 3531, 'Cea', 'Cea Höijer', 'nickname'
WHERE EXISTS (SELECT 1 FROM players WHERE id = 4782 AND name = 'Cea')
  AND EXISTS (SELECT 1 FROM players WHERE id = 3531 AND name = 'Cea Höijer');
-- Cea Baker Höijer -> Cea Höijer
INSERT OR IGNORE INTO cup_player_mappings (alias_player_id, canonical_player_id, alias_name, canonical_name, mapping_reason)
SELECT 4649, 3531, 'Cea Baker Höijer', 'Cea Höijer', 'nickname'
WHERE EXISTS (SELECT 1 FROM players WHERE id = 4649 AND name = 'Cea Baker Höijer')
  AND EXISTS (SELECT 1 FROM players WHERE id = 3531 AND name = 'Cea Höijer');
-- Cea Fittnyllet Höijer -> Cea Höijer
INSERT OR IGNORE INTO cup_player_mappings (alias_player_id, canonical_player_id, alias_name, canonical_name, mapping_reason)
SELECT 4559, 3531, 'Cea Fittnyllet Höijer', 'Cea Höijer', 'nickname'
WHERE EXISTS (SELECT 1 FROM players WHERE id = 4559 AND name = 'Cea Fittnyllet Höijer')
  AND EXISTS (SELECT 1 FROM players WHERE id = 3531 AND name = 'Cea Höijer');
-- Cea Höjier -> Cea Höijer
INSERT OR IGNORE INTO cup_player_mappings (alias_player_id, canonical_player_id, alias_name, canonical_name, mapping_reason)
SELECT 6047, 3531, 'Cea Höjier', 'Cea Höijer', 'typo'
WHERE EXISTS (SELECT 1 FROM players WHERE id = 6047 AND name = 'Cea Höjier')
  AND EXISTS (SELECT 1 FROM players WHERE id = 3531 AND name = 'Cea Höijer');

-- As in 008: point aliases of aliases at the final player and move the links over.

UPDATE cup_player_mappings
SET canonical_player_id = (SELECT b.canonical_player_id FROM cup_player_mappings b
                           WHERE b.alias_player_id = cup_player_mappings.canonical_player_id),
    canonical_name = (SELECT b.canonical_name FROM cup_player_mappings b
                      WHERE b.alias_player_id = cup_player_mappings.canonical_player_id)
WHERE canonical_player_id IN (SELECT alias_player_id FROM cup_player_mappings)
  AND canonical_player_id != alias_player_id;

UPDATE cup_player_mappings
SET canonical_player_id = (SELECT b.canonical_player_id FROM cup_player_mappings b
                           WHERE b.alias_player_id = cup_player_mappings.canonical_player_id),
    canonical_name = (SELECT b.canonical_name FROM cup_player_mappings b
                      WHERE b.alias_player_id = cup_player_mappings.canonical_player_id)
WHERE canonical_player_id IN (SELECT alias_player_id FROM cup_player_mappings)
  AND canonical_player_id != alias_player_id;

UPDATE cup_player_mappings
SET canonical_player_id = (SELECT b.canonical_player_id FROM cup_player_mappings b
                           WHERE b.alias_player_id = cup_player_mappings.canonical_player_id),
    canonical_name = (SELECT b.canonical_name FROM cup_player_mappings b
                      WHERE b.alias_player_id = cup_player_mappings.canonical_player_id)
WHERE canonical_player_id IN (SELECT alias_player_id FROM cup_player_mappings)
  AND canonical_player_id != alias_player_id;

UPDATE cup_player_mappings
SET canonical_player_id = (SELECT b.canonical_player_id FROM cup_player_mappings b
                           WHERE b.alias_player_id = cup_player_mappings.canonical_player_id),
    canonical_name = (SELECT b.canonical_name FROM cup_player_mappings b
                      WHERE b.alias_player_id = cup_player_mappings.canonical_player_id)
WHERE canonical_player_id IN (SELECT alias_player_id FROM cup_player_mappings)
  AND canonical_player_id != alias_player_id;

-- canonical_name is shown in match lists, so keep it equal to the player's current name
UPDATE cup_player_mappings
SET canonical_name = (SELECT name FROM players WHERE id = cup_player_mappings.canonical_player_id)
WHERE canonical_name != (SELECT name FROM players WHERE id = cup_player_mappings.canonical_player_id);

-- Only some queries look at cup_player_mappings, so links still on an alias move to the
-- final player, as review_typos.py does. A pair already linked to both keeps one link.
DELETE FROM participant_players
WHERE player_id IN (SELECT alias_player_id FROM cup_player_mappings)
  AND EXISTS (
      SELECT 1 FROM participant_players pp
      JOIN cup_player_mappings m ON m.canonical_player_id = pp.player_id
      WHERE m.alias_player_id = participant_players.player_id
        AND pp.participant_id = participant_players.participant_id
  );

UPDATE participant_players
SET player_id = (SELECT canonical_player_id FROM cup_player_mappings
                 WHERE alias_player_id = participant_players.player_id)
WHERE player_id IN (SELECT alias_player_id FROM cup_player_mappings);

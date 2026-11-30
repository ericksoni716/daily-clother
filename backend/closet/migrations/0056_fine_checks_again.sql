-- A plaid drawn from Claude's description is sized from the photo (closet/patterns/surface.py, `drawn`). Until now
-- the fine reading of a check looked only at its lines down the garment, which sway with the drape and are broken by
-- the placket and a pocket; when they said nothing, the whole-garment reading took folds and shading for the repeat
-- and a check of a few millimetres was drawn as a few huge blocks. The lines across are now read first. Every plaid
-- kept that way and not sized by the fine reading is measured again, once, by the pattern job (`patjobs`): from the
-- cutout and landmarks the item already has, so nothing is asked of Claude. `json.dumps` writes the keys this way.
UPDATE items SET pattern_state = 'waiting', pattern_error = NULL
 WHERE pattern = 'plaid' AND pattern_state = 'done'
   AND pattern_fill LIKE '%"how": "described"%' AND pattern_fill NOT LIKE '%"scale": "fine"%';

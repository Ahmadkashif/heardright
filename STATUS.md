# Status

**State:** done.

**Tests:** `uv run pytest` from a clean copy: `16 passed in 0.79s`

**Demo:** `uv run heardright demo`, offline, about a second, writes `demo/index.html`.

| Criterion | Evidence |
|---|---|
| 1. One merged text per clip | `test_merge_command`, `test_different_mistakes_are_all_repaired`, `test_every_transcript_keeps_its_words_in_order` |
| 2. Fewer wrong words than ROVER | `study/test-clean.json` 5.6% against 6.4%, `study/test-other.json` 10.4% against 11.6% |
| 3. Trust | `test_a_careful_typist_wins_a_split_vote`, `test_score_command` (no typist names) |
| 4. Chances and marks | `test_disagreement_lowers_the_chance`, chance bands in `study/` |
| 5. Thin or bad input | `test_people_who_typed_nothing_and_clips_with_no_words`, `test_bad_files_give_a_message_and_code_2` |
| 6. Offline page | `test_demo_beats_the_average_typist_and_writes_a_closed_page`, page viewed at 1100 and 375 pixels wide |

**Known gaps**

- A trained T5 model does better, by 0.4 and 0.7 points.
- Chances are too high with two or three versions per clip.
- Tested only on read English audiobooks.

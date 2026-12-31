# heardright

When several people type out the same recording, each makes different mistakes, and picking one version keeps that person's errors. heardright merges the versions word by word, trusts careful typists more, and marks the words someone should listen to again.

![The demo page: seven typed versions of one clip with their mistakes underlined, and the merged text](demo/screenshot.png)

## Quick start

```sh
uv run heardright demo
uv run heardright merge versions.csv --out merged.csv
```

`versions.csv` needs the columns `clip` and `text`, one row per typed version. Add `typist` if you know who typed what. The result has the merged text and a marked copy:

```
look here if you [say?] that again we shall [quarrel?] [hear?] that [gigs?]
```

`[word?]` means the tool is less than 75% sure. `[?]` means a word may be missing. Change the limit with `--below 0.9`. `--json` gives every place with its chance and the other words people typed. `heardright score versions.csv truth.csv` compares with the right text if you have it.

## How it works

1. It lines up all versions of a clip, starting from the one closest to the others. Words with similar spelling share a place.
2. At each place, every typed word gets a score, and so does "no word here". The score adds up five things: votes weighed by trust, plain votes, similar spellings nearby, whether the closest version has the word, and whether the word is a gap.
3. It compares each typist with the merged texts, sets how far to trust them, and merges again.

The five weights were fitted on 2,841 development clips, a simple logistic fit. There is no language model and no audio, and it needs only Python.

## Results

Measured on the two test parts of [CrowdSpeech](https://github.com/Toloka/CrowdSpeech): audiobook clips, each typed by seven people. The weights and the code were frozen first, then scored once. The numbers are the share of words wrong, so lower is better.

| Method | test-clean, 2,620 clips | test-other, 2,939 clips |
|---|---|---|
| One typist, on average | 18.0% | 25.4% |
| RASA | 7.8% | 14.1% |
| ROVER | 6.4% | 11.6% |
| **heardright** | **5.6%** | **10.4%** |
| heardright, all typists trusted equally | 5.8% | 10.6% |
| T5, a large trained language model | 5.2% | 9.7% |

- It beats ROVER by 0.8 points (0.7 to 0.9) and 1.3 points (1.1 to 1.5). The ranges are 95% intervals from redrawing the clips.
- **The trained T5 model is better**, by 0.4 and 0.7 points. It needs a large model download, and it does not come with marks for unsure words.
- Trusting typists differently helps only a little, 0.2 points.
- The results for ROVER, RASA and T5 are the texts published with the dataset. All methods are scored with the same rules.

**Marks.** If you listen again to the least sure 10% of places, you find 67% of the wrong ones on test-clean and 54% on test-other. The chances are close to the truth: places given 90 to 99% were right 96% and 94% of the time. I have not compared these marks with a simpler rule, such as marking every split vote.

**Fewer typists.** On 1,402 development clips not used for the fit:

| Versions per clip | 1 | 2 | 3 | 4 | 5 | 7 |
|---|---|---|---|---|---|---|
| Words wrong | 25.2% | 22.9% | 16.4% | 13.6% | 12.4% | 10.8% |

With two or three versions the chances are too high. Places given 90 to 99% were right 77% and 88% of the time.

Two things to know. Before building this I had seen the published methods' scores on 600 of the test-other clips, though I had not run heardright on any. And I stopped a first test run before it gave any score, because my loader was splitting some rows. I fixed it, fitted the weights again on development clips and then ran the test.

## Limits

- If most people mishear a word in the same way, the merge keeps the mistake. A name that nobody spelled right stays wrong.
- It can join words from different people into a phrase nobody typed.
- It was tuned and tested on read English audiobooks. Talk, noise, accents and other languages are untested.
- "Mrs" and "missus" count as different words, here and in the scores above.
- Long recordings should be cut into clips first. Time grows with the square of the length.

## Data and licence

The repo holds 40 example clips. See [DATA_LICENSES.md](DATA_LICENSES.md). The code is MIT.

To repeat the test, put the CrowdSpeech files in `data/` as `test-clean-crowd.tsv`, `test-clean-gt.txt`, `test-clean-baselines.tsv` and so on, then run `python3 scripts/score.py test-clean test-other`.

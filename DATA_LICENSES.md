# Data licences

The MIT licence in this repo covers the code only.

## CrowdSpeech

- https://github.com/Toloka/CrowdSpeech, by Nikita Pavlichenko, Ivan Stelmakh and Dmitry Ustalov. Fetched in December 2026 with an anonymous `git clone`. Parts used: dev-clean, dev-other, test-clean, test-other.
- Terms: "© YANDEX LLC, 2021. Licensed under the Creative Commons Attribution 4.0 license. See data/LICENSE file for more details." README of that repository, section License, read 2026-12-31. https://creativecommons.org/licenses/by/4.0/
- In this repo: the typed versions of 40 clips from dev-other, in `src/heardright/example/versions.csv`. Also on the demo page and its screenshot.
- Changes: clips are numbered 1 to 40, typist numbers are replaced with new ones in random order, and links to the audio are left out. One clip was skipped because a typist had misheard a name as something crude.

## LibriSpeech

- https://www.openslr.org/12, by Vassil Panayotov, Guoguo Chen, Daniel Povey and Sanjeev Khudanpur. The right texts came with CrowdSpeech.
- Terms: "License: CC BY 4.0", on that page, read 2026-12-31.
- In this repo: the right text of the same 40 clips, in `src/heardright/example/truth.csv`, unchanged. No audio.

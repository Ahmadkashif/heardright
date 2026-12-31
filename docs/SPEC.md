# Spec

**User:** someone who prepares speech data and has several people type each recording.

## Criteria

1. Reads a CSV of typed versions and gives one merged text per clip.
2. Has fewer wrong words than ROVER, the standard merging method, on CrowdSpeech clips it was not tuned on.
3. Trusts typists more when their other work agrees with the merged texts, and works without typist names.
4. Gives a chance for each word and marks the places to listen to again.
5. Says so when a clip has only one version or no words, and handles bad files with a clear message.
6. `demo` works offline and writes one page with nothing loaded from elsewhere.

## Out of scope

- Listening to the audio. It sees only what people typed.
- Capitals and punctuation, which it removes.
- Speaker names, timestamps and recordings with several voices.

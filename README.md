# Mini Polo

A fully automatic YouTube + Instagram channel for children aged 1-6: original phonics and counting songs, classic
nursery rhymes and short lessons, hosted by **Polo**, a friendly clay snow-leopard explorer, in a 3D clay world.

## What runs by itself
- **Every day**: one song video (sung, ~2 min) and one lesson video (Polo speaks, ~2 min), each with 4 YouTube Shorts
  (2 rendered vertically, 2 cut down) and 2 Instagram Reels. Uploaded as **made for kids**.
- **Every week**: a ~30-minute sing-along compilation from the song library.
- Curriculum: Alphabet A-Z, Numbers 1-10, 15 public-domain nursery rhymes (see `config.json`, `curriculum/`).

## How a video is made (`.github/workflows/make-video.yml`)
plan (`engine/plan_next.py`, free LLM lyrics) -> audio (ACE-Step 1.5 sings / Chatterbox speaks in Polo's voice over a
composed kid-pop bed) -> listen (`engine/timing.py`: beats + words + lyric times) -> clay render in Blender on 18
parallel runners (`engine/clay_show.py`, `engine/props.py`) -> captions, thumbnail, Shorts -> YouTube, Instagram, state.
Shared engines (clay world, music composer, voices) come from the public `Akhilesh-raje/You-factory` repo.

## Controls
- Repository variable `PAUSED` = `true` stops everything.
- Actions -> **check-setup** tells you if YouTube / Instagram logins work.
- Actions -> **make-video** -> Run (kind = song | lesson, privacy = private for a test).

## Secrets
`YT_TOKEN_JSON` (from `get_token.py --channel kids`), `GEMINI_API_KEY`, `OPENROUTER_API_KEY`,
optional `IG_ACCESS_TOKEN` + `IG_USER_ID`.

Licences: everything used is free for commercial use (Blender GPL tool, ACE-Step MIT, Chatterbox MIT, Kokoro Apache-2.0,
our own compositions, public-domain rhymes).

## What every topic makes (same set on all three channels)
1 long video, 4 Shorts on YouTube, the same 4 clips as Instagram Reels, 1 feed post (a carousel of 5 cards) and 1 Story.

## How songs are made now
- The length of a song comes from its lyrics (about 5 s a line). Less time per line makes the song model skip lines.
- Nursery rhymes are sung 2-4 times with a dance break, so a rhyme runs about 2.5 minutes.
- Two versions of every song are sung at once; the one with more lines really sung is kept (engine/pick.py).
- Captions are only shown for lines that were actually heard in the audio (engine/align.py). Dance moves use the
  lyrics' own word times, so Polo never stands still because a word was not recognised.

## Rejections
If the reviewer rejects a plan (unsafe, copied, wrong teaching) it is never produced or published, not even as private.
The item is logged in `state/rejections.json` and the next item in the curriculum is made instead (up to 4 tries a run).

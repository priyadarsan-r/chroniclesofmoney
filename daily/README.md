# Four reels a day

`.github/workflows/daily-reels.yml` posts at about 8:30 AM, 12:30 PM, 6:30 PM and 9:00 PM India time. The times are in `due.py`. Each post takes the first script in `queue`, makes the style 2 reel, writes its caption and hashtags from the script, posts it, and moves the script to `posted`.

- **Switch posting on:** save the repository secrets `IG_USER_ID` and `IG_ACCESS_TOKEN` for the money channel.
- **Stop posting:** Actions, Daily reels, the "..." menu, Disable workflow. Or delete a secret.
- **Try without posting:** Actions, Daily reels, Run workflow, and leave "Post it" off. The video is saved with the run.
- **Drop or reorder a reel:** delete or rename its file in `queue`. Files go out in name order.

## A script
```json
{"title": "First line of the caption", "actor": "Charon", "header": "Popcorn", "footnote": "Source line on screen", "use_by": "2027-01-20",
 "facts": [{"figure": "₹153", "source": "https://...", "quote": "text from the page that holds 153"}, {"figure": "₹58", "calc": "668/1160*100"}],
 "scenes": [{"say": "That is [₹153|one fifty three rupees] per visitor.", "key": true, "mood": "shocked",
             "posters": [{"lines": ["That is", "*₹153*", "per *visitor.*"], "art": "popcorn", "bg": "paper"}]}]}
```
- `say` is the voice. `[₹153|one fifty three rupees]` shows the left side and speaks the right.
- `actor` is who speaks the whole reel. Choose by what the script demands, never by habit:
  - `Charon` (male) for the story of a company, a big reveal or a serious money matter.
  - `Kore` (female) for speaking as the customer: a price that went up, a fee, a trick to spot, teasing or annoyed lines.
  - Left out, `compose.py` picks: Kore if the hook says "your" or a line is annoyed, otherwise Charon.
- `mood` is how the voice acts the line: surprised, shocked, curious, secretive, serious, excited, playful, annoyed, warm or clear. Vary it, and write real punctuation: `!`, `?` and `...` change how it is said.
- Every figure on screen needs an entry in `facts`, or the reel is refused.
- `posters` split the line into pictures of 1 to 3 seconds. `lines` use the same words as `say`, in order. `*words*` are heavy.
- `art` is a picture from `style-2-poster/engine/cutouts`, with `:1` for its second frame. `play` turns it. Leave `art` out for `rain`. Avoid `coin` as a picture, it is too small. `fx` is `rain`, `stack` or `fountain`. `bg` is `paper`, `black` or `accent`.
- `key` puts that line in the caption, at most four. The first scene is the hook and the last is the question. Aim for 25 to 45 seconds.
- `use_by` drops a news story that has gone old.

Check one without posting: `python daily/run.py --dry --only popcorn --out out`

## The voice
With the repository secret `GEMINI_API_KEY`, Gemini acts out every line in its mood. Without it, or on a day it fails, the built-in Kokoro voice reads the reel, so posting never stops.

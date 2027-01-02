# Style 3: the poster look with more movement and designed sound

The same scripts, voice, pictures and colours as `style-2-poster`. What changes is the camera, the cuts, the answers and the sound.

- **Cuts** rotate between a whip pan, a zoom through the picture, a circle and a colour slab. A zoom leads to each covered answer.
- **Answers** tremble before they open, count up to the number, and turn the whole poster another colour.
- **Wrong guesses** flash and knock as they are struck out.
- **The end** whips back to the first poster, so a replay starts without a seam.
- **Sound** is a small designed set. The loudest moment of each effect lands on the picture.

`daily/style.txt` chooses the style of the daily reels. Write `2` in it to go back to the older one. If style 3 fails on a day, style 2 is used by itself.
Fonts, cut-outs and libraries are links to `style-2-poster`, so keep that folder.

## Credits
- Effects in `sfx/` were made with [Earshot](https://github.com/Leonxlnx/earshot) (MIT, the sounds are free to use). Only the audio files are here, none of its code.
- Cut and camera ideas were studied in [video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft) (Apache-2.0) and written anew for this engine.
- Animation curves: [GSAP](https://github.com/greensock/GSAP), its standard no-charge licence.

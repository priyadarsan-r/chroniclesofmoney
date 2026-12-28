# chroniclesofmoney

Turns a script file into a finished vertical reel (1080x1920) with an English voice, captions, sound effects and music.

| Folder | Look |
|---|---|
| [style-2-poster](style-2-poster) | Black-and-white cut-out objects, one bold colour, big type, fast swipe cuts |
| [style-1-cartoon](style-1-cartoon) | Cartoon characters and scenes |

Each folder works on its own. On a Mac or Linux computer with Python 3 and ffmpeg:

    cd style-2-poster
    ./setup.sh                            # once, downloads the voice model (about 350 MB)
    ./make.sh reels/no-cost-emi-poster    # makes the video in that reel's folder

For the cartoon style, use `style-1-cartoon` and `reels/no-cost-emi`. Each folder's README explains how to write the next reel.

## Four reels a day
[daily](daily) holds the scripts, and posts a style 2 reel to Instagram four times a day. Its README explains how to switch it on and off.

Finished videos and the voice model are not stored here. Third-party licences are in each folder's `licenses`, and the credits are in its README.

from ._rules import *
import music

EXAMPLES = [
    "resume",
    "resume the song",
    "resume the music",
    "bring the music back",
    "resume my music",
    "resume playback"
    "resume music",
    "resume playback",
    "continue music",
    "continue playback",
    "continue the song",
    "start the music again"
]

RULES = {
    StartsWith("resume"),
    StartsWith("continue")
}


def run(prompt: str):
    music.resume()

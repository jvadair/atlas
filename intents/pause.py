from ._rules import *
import music

EXAMPLES = [
    "pause",
    "pause the song",
    "pause the music",
    "put the music on hold",
    "pause my music",
    "pause playback"
    "suspend music",
    "suspend playback"
]

RULES = {
    StartsWith("pause")
}


def run(prompt: str):
    music.is_waiting = False  # Prevent assistant from resuming after it has already paused
    music.is_paused = True

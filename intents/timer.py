from ._rules import *
import volume
from music import play_alarm

EXAMPLES = [
    "set a timer",
    "set a timer for 5 minutes",
    "set a timer for 10 minutes",
    "make a timer for 15 minutes",
    "set a 15 minute timer",
    "create a timer",
    "create a timer for 5 minutes",
    "create a timer for 10 minutes",
    "set my timer for 15 minutes"
]

RULES = {
    StartsWith("set a timer"),
    StartsWith("make a timer"),
    StartsWith("create a timer")
}


def timer_end():
    pass


def run(prompt: str):
    volume.store()
    volume.set(80)
    play_alarm()

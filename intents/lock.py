from os import system as sh
from ._rules import *

EXAMPLES = [
    "lock my screen",
    "lock my device",
    "lock computer",
    "make my computer lock",
    "lock it up",
    "turn my screen off",
    "turn off my screen",
    "turn my laptop screen off",
]

RULES = {
   StartsWith("lock"),
}


def run(text):
    print("Locking screen...")
    sh("xdg-screensaver lock")

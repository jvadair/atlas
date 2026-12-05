from ._rules import *
import music

EXAMPLES = [
    "stop my alarm",
    "stop my timer",
    "stop the timer",
    "quit the timer",
    "end the alarm",
    "stop the alarm"
    "cease alarm",
    "shut the alarm off",
    "turn off alarm",
    "turn off timer",
    "turn the timer off",
    "alarm off",
    "timer off"
]

RULES = {
    All(StartsWith("stop", "turn off"), EndsWith("alarm", "timer")),
    All(StartsWith("alarm", "timer"), EndsWith("off"))
}


def run(prompt: str):
    music.stop_alarm()

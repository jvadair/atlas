from voice import say

EXAMPLES = [
    "hello atlas",
    "hi atlas",
    "howdy atlas",
    "hi there",
    "hello",
    "hi"
]


def run(prompt: str):
    say("Hello! I'm Atlas. What can I do for you?")
    return True

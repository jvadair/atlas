from llm import generate_intent
from voice import say

# TODO: Ensure this does not break the v2 pipeline

EXAMPLES = [
    "i want you to be able to solve math",
    "can you add the ability to check soccer scores",
    "add a way to get a random developer excuse"
]


def run(prompt: str):
    title = generate_intent(prompt)
    say(f"Alright, I made a new action called {title.replace('_', ' ')}")

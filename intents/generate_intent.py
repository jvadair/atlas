from llm import generate_intent

EXAMPLES = [
    "i want you to be able to solve math",
    "can you add the ability to check soccer scores",
    "add a way to get a random developer excuse"
]


def run(prompt: str):
    generate_intent(prompt)

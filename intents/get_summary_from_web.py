from llm import search_web, ollama_client
from misc import remove_unpronounceable
from voice import say
from config import config

# TODO: Ensure this does not break the v2 pipeline

EXAMPLES = [
    "i want you to be able to solve math",
    "can you add the ability to check soccer scores",
    "add a way to get a random developer excuse"
]


def run(prompt: str):
    results = search_web(prompt)
    system_message = f"""\
You are a voice assistant named Atlas. Your task is to summarize the most relevent information found for the following prompt:
{prompt}.
"""
    print("Summarizing results...")
    say(
        remove_unpronounceable(
            ollama_client.chat(
                model=config.llm.model(),
                messages=[
                    {"role": "system", "content": system_message},
                    {"role": "assistant", "content": results}
                ],
                keep_alive=-1
            ).message.content
        )
    )

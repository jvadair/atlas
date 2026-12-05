import music
from voice import say
from . import IntentError
from ._rules import *

EXAMPLES = [
    "play",
    "play a song",
    "play hey beautiful by the solids",
    "play hotel california",
    "start my playlist",
    "put on pokemon theme song",
    "put on ascend by tensei"
    "play here comes the sun from the beatles",
    "played hey beautiful"
]

RULES = {
    All(StartsWith("play"), Not(Contains("cody")), Not(Contains("kodi")), Not(Contains("codey")))
}


def extract_parameters(prompt: str, ner: callable):
    if not prompt.startswith("play the song"):
        if prompt.startswith("play"):
            prompt = prompt.replace("play", "play the song")
        elif prompt.startswith("played "):
            prompt = prompt.replace("played", "play the song")
        elif prompt.startswith("put on"):
            prompt = prompt.replace("put on", "play the song")
    try:
        song = ner.predict_entities(prompt, ["song"])[0]['text']
        try:
            artist = ner.predict_entities(prompt, ["artist"])[0]['text']
        except IndexError:
            artist = None
    except IndexError: # Fall back to searching with full prompt if NER fails
        try:
            fallback_search_query = prompt.split("play the song", 1)[1].strip()
        except IndexError:
            fallback_search_query = prompt
        song = fallback_search_query
        artist = None

    return {
        "song": song,
        "artist": artist
    }


# TODO: Generalize to both LLM/STs formats
def run(prompt: str, song: str, artist: str | None = None):
        song_id = music.find_song_id(song)
        if song_id:
            say(f"Here's {song}{' by ' + artist if artist else ''}")
            music.play(music.find_song_id(song))
        else:
            raise IntentError(f"Sorry, I couldn't find {song}")


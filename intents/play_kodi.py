from collections import Counter
from kodi import KodiClient, kodi_config, MediaItem
from voice import say, ask
from . import IntentError
from ._rules import *
from config import config

EXAMPLES = [
    "play movie on cody",
    "play tv show on cody",
    "play how I met your mother",
    "play scooby doo on cody",
    "start cody show sherlock",
    "start cody show how I met your mother",
    "put on scooby doo"
    "put on scooby doo on cody",
    "played how i met your mother on codey"
]

RULES = {
    All(StartsWith("play"), Contains("kodi", "cody", "codey"))
}


def options_str(options: list[MediaItem]) -> str:
    # Check if any titles are duplicated
    titles = [opt.title for opt in options]
    title_counts = Counter(titles)
    has_duplicates = any(count >= 2 for count in title_counts.values())
    
    if has_duplicates:
        return ', '.join([option.title + ' from ' + str(option.year) for option in options[:-1]] + ["or " + options[-1].title + ' from ' + str(options[-1].year)])
    else:
        return ', '.join([option.title for option in options[:-1]] + ["or " + options[-1].title])


def disambiguate(client: KodiClient, options: list[MediaItem], media_type: str, year: int = None, search_title: str = None) -> MediaItem:
    if len(options) == 1:
        return options[0]

    # If year is provided, try to filter by year first
    if year is not None:
        year_matches = [opt for opt in options if opt.year == year]
        if len(year_matches) == 1:
            return year_matches[0]
        elif year_matches:
            options = year_matches

    # Check if there's an exact title match with no duplicates
    if search_title:
        titles = [opt.title for opt in options]
        title_counts = Counter(titles)
        exact_matches = [opt for opt in options if opt.title.lower() == search_title.lower()]
        if exact_matches and title_counts.get(exact_matches[0].title, 0) == 1:
            return exact_matches[0]
    
    # Check if 2+ options have the same title (differ by year)
    titles = [opt.title for opt in options]
    title_counts = Counter(titles)
    if any(count >= 2 for count in title_counts.values()):
        # All have same title, user might respond with title + year
        user_response = ask(f"Which of these {media_type}s would you like to play?\n{options_str(options)}")
        if config.intents.model() == "sentence_transformers":
            from ner import ner
            # Try to extract year from user response
            try:
                response_entities = ner.predict_entities(user_response, ["year"])
                if response_entities:
                    response_year = int(response_entities[0]['text'])
                    year_matches = [opt for opt in options if opt.year == response_year]
                    if year_matches:
                        return year_matches[0]
            except:
                pass
        else:
            pass # TODO: Implement fallback for LLM
        
        # Fallback to search if year extraction failed
        if media_type == 'movie':
            new_options = client.search_movies(user_response)
        elif media_type == 'show':
            new_options = client.search_shows(user_response)
        if new_options:
            return new_options[0]
        return options[0]
    
    # Normal disambiguation for different titles
    new_options = None
    if media_type == 'movie':
        new_options = client.search_movies(ask(f"Which of these movies would you like to play?\n{options_str(options)}"))
    elif media_type == 'show':
        new_options = client.search_shows(ask(f"Which of these shows would you like to play?\n{options_str(options)}"))
    if new_options:
        return new_options[0]
    return options[0]


def extract_parameters(prompt: str, ner) -> dict:
    prefer = None
    if prompt.startswith("play the movie"):
        prompt = prompt.replace("play the movie", "play the media titled")
        prefer = "movie"
    elif prompt.startswith("play the show") or prompt.startswith("play the tv show") or prompt.startswith(
            "put on the show ") or prompt.startswith("start the show ") or prompt.startswith(
            "put on the tv show ") or prompt.startswith("start the tv show "):
        prompt = prompt.replace("play the show", "play the media titled")
        prompt = prompt.replace("play the tv show", "play the media titled")
        prompt = prompt.replace("put on the show", "play the media titled")
        prompt = prompt.replace("start the show", "play the media titled")
        prompt = prompt.replace("put on the tv show", "play the media titled")
        prompt = prompt.replace("start the tv show", "play the media titled")
        prefer = "show"
    else:
        if prompt.startswith("play"):
            prompt = prompt.replace("play", "play the media titled")
        elif prompt.startswith("played "):
            prompt = prompt.replace("played", "play the media titled")
        elif prompt.startswith("put on"):
            prompt = prompt.replace("put on", "play the media titled")

        if "movie" in prompt:
            prefer = "movie"
        elif "show" in prompt:
            prefer = "show"
    with KodiClient(kodi_config) as client:
        found_ne = None
        year = None
        try:
            entities = ner.predict_entities(prompt, ["title", "year"])
            media_title = None
            for entity in entities:
                if entity['label'] == 'title':
                    media_title = entity['text']
                elif entity['label'] == 'year':
                    year = int(entity['text'])

            if not media_title:
                raise IndexError

            movies = client.search_movies(media_title)
            shows = client.search_shows(media_title)
            if not movies and not shows:
                found_ne = media_title
                raise IndexError  # Try fallback matching

        except IndexError:
            print("fallback matching")
            # Fall back to searching with full prompt if NER fails
            try:
                media_title = prompt.split("play the media titled", 1)[1].strip()
            except IndexError:
                media_title = prompt
            movies = client.search_movies(media_title)
            shows = client.search_shows(media_title)
            if not movies and not shows:
                if found_ne is not None:
                    raise IntentError(f"Sorry, I couldn't find {found_ne}")

                raise IntentError(f"Sorry, I couldn't find {media_title}")
    return {
        "media_title": prompt,
        "media_type": prefer,
        "year": year,
        "movies": movies,
        "shows": shows,
    }


def run(prompt: str, media_title=None, media_type=None, year=None, movies=None, shows=None):
        with KodiClient(kodi_config) as client:
            if movies and media_type == 'movie':
                client.play(disambiguate(client, movies, 'movie', year, media_title))
            elif shows and media_type == 'show':
                client.play(disambiguate(client, shows, 'show', year, media_title))
            elif movies:
                client.play(disambiguate(client, movies, 'movie', year, media_title))
            elif shows:
                client.play(disambiguate(client, shows, 'show', year, media_title))

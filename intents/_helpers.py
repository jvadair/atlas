from voice import ask
from config import config
from ._errors import IntentError


def follow_up(question: str, entity_types: list[str] = None) -> dict|str:
    """
    Ask a follow-up question and extract parameters based on the current model.
    """
    response = ask(question)

    if config.intents.model() == "sentence_transformers":
        if entity_types:
            from ner import ner
            entities = ner.predict_entities(response, entity_types)
            return {e['label']: e['text'] for e in entities}
        return response

    elif config.intents.model() == "llm":
        return response

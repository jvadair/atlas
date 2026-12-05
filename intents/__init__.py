import pkgutil
import importlib
import inspect
import typing
import types
from datetime import datetime, date, timedelta, time
from os import remove
from pathlib import Path

from config import config
from ._errors import IntentError

INTENTS = []   # Stores tuples of (Intent, EXAMPLES)
RULES = set()  # Stores manual rules and prevents duplicates

if config.intents.model() == "sentence_transformers":
    from ner import ner


class Intent():
    def __init__(self, name: str, examples: tuple[str], run_intent: callable, extract_parameters: callable):
        self.name = name
        self.examples = tuple(examples)
        self.run_intent = run_intent
        self.extract_parameters = extract_parameters
        self.__name__ = name  # Required for ollama tool calling
        self.parameters_schema = self._extract_parameters_schema()

    def _extract_parameters_schema(self):
        """Extract parameter schema from run_intent function signature."""
        sig = inspect.signature(self.run_intent)
        parameters = {}
        required = []

        for param_name, param in tuple(sig.parameters.items())[1:]:  # Skip the first parameter (prompt)

            param_info = {"type": "string"}

            # Track required parameters (no default value)
            if param.default == inspect.Parameter.empty:
                required.append(param_name)
            else:
                param_info["default"] = str(param.default)

            # Try to infer type from annotation
            if param.annotation != inspect.Parameter.empty:
                param_info.update(self._parse_type_annotation(param.annotation))

            parameters[param_name] = param_info

        return {"properties": parameters, "required": required}

    def _parse_type_annotation(self, annotation):
        """Parse a type annotation into a schema-compatible format."""
        # Handle basic types
        if annotation == int:
            return {"type": "integer"}
        elif annotation == float:
            return {"type": "number"}
        elif annotation == bool:
            return {"type": "boolean"}
        elif annotation == str:
            return {"type": "string"}
        # Handle datetime types - instruct LLM to output ISO format strings
        elif annotation == datetime:
            return {"type": "string", "format": "date-time", "description": "MUST be ISO 8601 format (e.g., 2026-11-05T15:00:00). Do NOT use natural language like 'tomorrow at 3pm'."}
        elif annotation == date:
            return {"type": "string", "format": "date", "description": "ISO 8601 date format (e.g., 2026-11-05)"}
        elif annotation == time:
            return {"type": "string", "format": "time", "description": "ISO 8601 time format (e.g., 15:00:00)"}
        elif annotation == timedelta:
            return {"type": "string", "description": "Duration in ISO 8601 format (e.g., PT6M for 6 minutes)"}

        # Handle Optional/Union types (both typing.Union and Python 3.10+ | syntax)
        origin = typing.get_origin(annotation)
        if origin is typing.Union or isinstance(annotation, types.UnionType):
            args = typing.get_args(annotation)
            # Filter out NoneType for Optional
            non_none_args = [arg for arg in args if arg is not type(None)]
            if len(non_none_args) == 1:
                # It's Optional[T] or T | None
                return self._parse_type_annotation(non_none_args[0])
            else:
                # It's Union[T1, T2, ...] or T1 | T2
                return {
                    "type": "string",
                    "description": f"One of: {[self._type_to_string(arg) for arg in non_none_args]}"
                }

        # Handle List/Sequence types
        if origin in (list, typing.List, tuple, typing.Tuple):
            args = typing.get_args(annotation)
            if args:
                item_type = self._parse_type_annotation(args[0])
                return {
                    "type": "array",
                    "items": item_type
                }
            return {"type": "array"}

        # Fallback for unknown types
        return {"type": "string"}

    def _type_to_string(self, type_annotation):
        """Convert a type annotation to a string representation."""
        if type_annotation == int:
            return "integer"
        elif type_annotation == float:
            return "number"
        elif type_annotation == bool:
            return "boolean"
        elif type_annotation == str:
            return "string"
        else:
            return str(type_annotation)

    if config.intents.model() == "sentence_transformers":
        def __call__(self, prompt):
            self.run_intent(prompt, **self.extract_parameters(prompt, ner))
    elif config.intents.model() == "llm":
        def __call__(self, *args, **kwargs):
            self.run_intent(*args, **kwargs)
    else:
        raise ValueError(f"Invalid intent recognition model: {config.intents.model}")


def delete_custom_intent(intent):
    remove(f"intents/sandboxed/{intent}.py")
    INTENTS.remove(intent)


for _, module_name, _ in pkgutil.iter_modules(__path__):
    if module_name.startswith("_"):
        continue

    module = importlib.import_module(f"{__name__}.{module_name}")

    if hasattr(module, "run"):
        if hasattr(module, "EXAMPLES"):
            module_intent = Intent(
                    module_name,
                    module.EXAMPLES,
                    module.run,
                    # If extract_parameters is not defined, create a function that returns an empty dictionary of
                    # parameters which will be expanded into 0 arguments later on
                    module.extract_parameters if hasattr(module, "extract_parameters") else lambda *args: {}
                )
            INTENTS.append(
                module_intent
            )
            if hasattr(module, "RULES") and type(module.RULES) is set:
                for rule in module.RULES:
                    rule.intent = module_intent
                RULES.update(module.RULES)

if config.intents.model() == "llm":
    for sandboxed_intent_file in Path("intents/sandboxed").iterdir():
        try:
            if (
                not sandboxed_intent_file.is_file()
                or sandboxed_intent_file.name.startswith("_")
                or sandboxed_intent_file.suffix != ".py"
            ):
                continue

            spec = importlib.util.spec_from_file_location(
                sandboxed_intent_file.stem,
                sandboxed_intent_file,
            )
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            if hasattr(module, "run"):
                module_intent = Intent(
                    sandboxed_intent_file.name.replace(".py", ""),
                    [],
                    module.run,
                    lambda *args: {}
                )
                INTENTS.append(module_intent)
        except Exception as e:
            print(f"Couldn't load {sandboxed_intent_file}: {e}")


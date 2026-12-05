import argparse
import os

from pyntree import Node

from config import config
from scheduling import scheduler

parser = argparse.ArgumentParser()
parser.add_argument('--cli', action='store_true', help='Enable CLI mode with character-by-character printing')
args = parser.parse_args()

# Set CLI mode via environment variable before importing voice
os.environ['ATLAS_CLI_MODE'] = str(args.cli)

from time import sleep
from recognize import classify
import traceback
import music
from intents._errors import IntentError
from voice import listen, say


def run_routine(name, actions: list[str]):
    for text in actions:
        try:
            if config.intents.model() == "sentence_transformers":
                intent, confidence, results = classify(text)
                intent(text)
            elif config.intents.model() == "llm":
                classify(text)
        except Exception as e:
            print(f"Error running {name}: {e}")


def flow(_detection=None, _stream=None):
    action_success = True
    if not music.is_paused:
        music.pause(waiting_for_assistant=True)
    
    # Get input based on mode
    if os.environ.get('ATLAS_CLI_MODE') == 'True':
        text = input("[>] ")
    else:
        text = listen()
    
    try:
        if config.intents.model() == "sentence_transformers":
            intent, confidence, results = classify(text)
            if intent is None:
                say("Sorry, I didn't understand that.")
                return
            print(f"Intent: {intent.name}, Confidence: {confidence}, Results: {results if results else '[Manual rule triggered]'}")
            if intent:
                try:
                    intent(text)
                    if os.environ.get('ATLAS_CLI_MODE') != 'True':
                        music.play_action_completed()
                except TypeError:
                    say("Apologies, I'm not equipped to handle that request without an AI model.")
                    action_success = False
                except IntentError as e:
                    say(str(e))
                    action_success = False
                except Exception as e:
                    traceback.print_exc()
                    say("Sorry, I appear to have encountered an internal error.")
                    action_success = False
            else:
                say("Sorry, I didn't understand that.")
                action_success = False
        elif config.intents.model() == "llm":
            try:
                classify(text)
            except IntentError as e:
                say(str(e))
                action_success = False
            except Exception as e:
                traceback.print_exc()
                say("Sorry, I appear to have encountered an internal error.")
            if os.environ.get('ATLAS_CLI_MODE') != 'True':
                music.play_action_completed()
        else:
            say("Sorry, I didn't understand that.")
            action_success = False
    except Exception as e:
        traceback.print_exc()
        action_success = False

    sleep(0.2)
    music.assistant_resume()  # Will not resume if not suspended by the previous pause call


if __name__ == "__main__":
    try:
        print("Atlas is ready...")
        routines = Node("routines.yml")
        if routines.routines() is not None:
            for routine in routines.routines():
                name = routine.get("name")
                scheduler.add_job(lambda: run_routine(name, routine.get("do")), name=name, **routine.get("when"))
        if args.cli:
            while True:
                flow()
        else:
            if config.wakeword.model() == "lwake":
                if config.wakeword.model() == "lwake":
                    import lwake
                    lwake.listen(config.wakeword.model_location(), threshold=0.06, slide_size=0.1, method="embedding",
                                 callback=flow,
                                 buffer_size=0.8)
            elif config.wakeword.model() == "livekit":
                import asyncio
                from livekit.wakeword import WakeWordModel, WakeWordListener

                model = WakeWordModel(models=[config.wakeword.model_location()])

                async def listen_loop():
                    print("Listening for wake word...")
                    while True:
                        async with WakeWordListener(model, threshold=0.85, debounce=2.0) as listener:
                            detection = await listener.wait_for_detection()
                        flow(detection, None)

                asyncio.run(listen_loop())
    finally:
        scheduler.shutdown()

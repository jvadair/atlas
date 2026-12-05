import os

import music
from config import config
from misc import remove_punctuation
import volume
from uuid import uuid4
import subprocess
import re
from time import sleep
from io import BytesIO

cli_mode = os.environ.get('ATLAS_CLI_MODE', 'False') == 'True'

# Whisper setup
if not cli_mode:
    import numpy as np
    from faster_whisper import WhisperModel
    import speech_recognition as sr
    whisper = WhisperModel(config.speech_recognition.model(),
                           device=config.speech_recognition.device(),
                           cpu_threads=config.speech_recognition.cpu_threads(),
                           num_workers=config.speech_recognition.num_workers(),
                           download_root=os.path.abspath("whisper_models"),
                           local_files_only=False if config.speech_recognition.allow_downloads() else True
                           )

    # SpeechRecognition setup
    r = sr.Recognizer()
    r.pause_threshold = 1.5  # seconds of silence before phrase is complete
    r.non_speaking_duration = 0.3  # seconds of padding around speech (must be <= pause_threshold) (default: 0.5)
    r.phrase_threshold = 0.15  # minimum speaking duration to consider as phrase (filters clicks/pops) (default: 0.3)
    mic = sr.Microphone()
    with mic as _:
        r.adjust_for_ambient_noise(_)


def printalong(text):
    for char in text:
        print(char, end="", flush=True)
        sleep(0.02)
    print()


def listen(sanitize=True) -> str:
    music.play_listening()
    print("Listening...")
    with mic as source:
        recorded = r.listen(source)
        music.play_done_listening()
        print("Recognizing...")
        # text = r.recognize_whisper(recorded, language="english")
        # Try to bypass the built-in thingy so that the livekit stuff will work. AI did the next 3 lines and it works.
        raw_audio = recorded.get_raw_data(convert_rate=16000, convert_width=2)
        audio = np.frombuffer(raw_audio, dtype=np.int16).astype(np.float32) / 32768.0
        segments, info = whisper.transcribe(audio, beam_size=5, language="en",
                                            condition_on_previous_text=False)
        # segments, info = whisper.transcribe(BytesIO(recorded.get_wav_data()), beam_size=5, language="en",
        #                                     condition_on_previous_text=False)
        text = " ".join([segment.text for segment in segments]).replace("  ", " ")
        if sanitize:
            text = remove_punctuation(text.lower().strip())
        print("Heard: " + text)
        return text


# Piper setup
PIPER_MODEL = config.tts.model()


# Precompiled regex
sentence_newline_pattern = re.compile(r'([.!?])\s*')


def say(text):
    if cli_mode:
        printalong(text)
        return

    text_file = f".response-{str(uuid4())}.txt"
    # output_file = text_file.replace('.txt', '.wav')
    with open(text_file, "w") as f:
        f.write(text)
    restore = False
    if volume.is_muted() or volume.get() < 30:
        restore = True
        volume.store()
        volume.unmute()
        volume.set(30)
    os.system(
        f"piper --model {PIPER_MODEL}.onnx --output_raw < {text_file} | paplay --raw --format=s16le --rate=22050 --channels=1")
    if restore:
        volume.restore()
    # sound = AudioSegment.from_wav(output_file)
    # play(sound)
    os.remove(text_file)
    # os.remove(output_file)


def play_ollama_stream(response, split_method='chunk'):
    # Create the Piper process
    piper_proc = subprocess.Popen(
        ['piper', '--model', PIPER_MODEL, '--output_raw'],
        stdin=subprocess.PIPE,    # We'll send input dynamically to Piper via stdin
        stdout=subprocess.PIPE,   # Piper's raw audio output will go to stdout
        stderr=subprocess.PIPE    # Capture any errors from Piper
    )

    khz = '22050' if PIPER_MODEL.endswith('high') or PIPER_MODEL.endswith('medium') else '16000'

    # Now pipe the output from Piper to aplay
    aplay_proc = subprocess.Popen(
        ['aplay', '-f', 'S16_LE', '-c1', '-r', khz],
        stdin=piper_proc.stdout  # Connect Piper's output to aplay's input
    )

    context = ""
    context_size_before_speaking = 8
    # wait_for_n_punctuation = 2
    for chunk in response:
        # First dynamic string to be passed to Piper
        output_text = chunk['response']
        to_speak = ""
        print(output_text, end='', flush=True)
        context += output_text
        if split_method == 'chunk' and len(context.split(" ")) > context_size_before_speaking:
            to_speak, context = context.rsplit(" ", 1)
            to_speak += '\n'
            # if context_size_before_speaking < 25:
            context_size_before_speaking += 2
        elif split_method == 'none':
            # Send token immediately
            to_speak = output_text
            context = ""
        elif split_method == 'punctuation':
            # Add a newline after each sentence
            context = sentence_newline_pattern.sub(r'\1 \n', context)
            # print(context.replace('\n', '\\n') + '\n\n\n\n')
            if len(context.split('\n')) > 1:
                to_speak, context = context.rsplit('\n', 1)
                to_speak += '\n'
        # Send the text input to Piper after some final processing
        to_speak = to_speak.replace('**', '')
        to_speak = to_speak.replace('`', '')
        to_speak = to_speak.replace('####', '')
        to_speak = to_speak.replace('###', '')
        to_speak = to_speak.replace('##', '')
        piper_proc.stdin.write(to_speak.encode('utf-8'))
        piper_proc.stdin.flush()  # Make sure the input is sent immediately

    # Flush remaining
    piper_proc.stdin.write((context + '\n').encode('utf-8'))
    piper_proc.stdin.flush()

    # Close stdin after sending all strings
    piper_proc.stdin.close()

    # Wait for the aplay process to finish (this will also wait for Piper to complete)
    aplay_proc.wait()


def ask(prompt: str, sanitize=True):
    if os.environ.get('ATLAS_CLI_MODE') == 'True':
        say(prompt)
        return input("[>] ")
    say(prompt)
    return listen(sanitize)

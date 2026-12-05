import lwake


# Callback also exposes underlying sounddevice stream if you need to read more audio
def handle_wake(detection, stream):
    print(f"Detected '{detection['wakeword']}' at {detection['timestamp']}")
    # audio, _ = stream.read(16000)                         # Read 1 second of audio
    # soundfile.write("input.wav", audio, samplerate=16000) # Save recording


lwake.listen("reference/atlas", threshold=0.075, slide_size=0.1, method="embedding", callback=handle_wake, buffer_size=0.8)


import subprocess


def get():
    output = subprocess.check_output(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"]).decode()
    print(output)
    return int(float(output.split(" ")[1])*100)


def set(percent):
    subprocess.run(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{percent/100}"])


def up(percent):
    subprocess.run(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{percent/100}+"])


def down(percent):
    subprocess.run(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{percent/100}-"])


def is_muted():
    output = subprocess.check_output(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"]).decode()
    return "[MUTED]" in output


def mute():
    subprocess.run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1"])


def unmute():
    subprocess.run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "0"])


def store():
    global v
    v = (get(), is_muted())


def restore():
    global v
    set(v[0])
    mute() if v[1] else unmute()


# Allow storing the volume
v = (get(), is_muted())


if __name__ == "__main__":
    print(get())
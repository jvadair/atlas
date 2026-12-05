from subsonic import api
import vlc
from time import sleep
from requests.exceptions import ConnectionError

vlc_instance = vlc.Instance()
alarm_vlc_instance = vlc.Instance("--loop")
playing = [None]
is_waiting = False
is_paused = False
alarm_player = None
was_playing_before_alarm = False


def get_random():
    xml = api("getRandomSongs", size=1)
    song_id = xml["subsonic-response"]['randomSongs']["song"]["@id"]
    return song_id


def find_song_id(song_name):
    try:
        xml = api("search2", query=song_name)
    except ConnectionError:
        return False
    print(xml)
    try:
        song_id = xml["subsonic-response"]['searchResult2']["song"][0]["@id"]
    except KeyError:
        try:
            song_id = xml["subsonic-response"]['searchResult2']["song"]["@id"]
        except KeyError:
            return None
    except TypeError:
        return None
    return song_id


def play(song_id):
    global is_paused
    if not song_id:
        return song_id  # Will be False or None
    stream_url = api("stream", id=song_id, return_url=True)
    print(stream_url)
    p = vlc.MediaPlayer(stream_url)
    p.audio_set_volume(80)
    p.play()
    playing[0] = p
    is_paused = False
    return True


def pause(waiting_for_assistant=False):
    global is_paused
    global is_waiting
    if not is_paused and playing[0] is not None:
        playing[0].pause()
        if waiting_for_assistant:
            is_waiting = True
        else:
            is_paused = True
    if alarm_player is not None:
        alarm_player.pause()


def resume():
    global is_paused
    if playing[0] is not None and is_paused:
        playing[0].play()
        is_paused = False


def assistant_resume():
    global is_waiting
    if playing[0] is not None and is_waiting:
        playing[0].play()
        is_waiting = False
    if alarm_player is not None:
        alarm_player.play()


def play_alarm():
    global alarm_player, was_playing_before_alarm
    was_playing_before_alarm = playing[0] is not None and not is_paused
    if was_playing_before_alarm:
        playing[0].pause()
    
    media = alarm_vlc_instance.media_new("assets/sounds/alarm.mp3")
    alarm_player = alarm_vlc_instance.media_player_new()
    alarm_player.set_media(media)
    alarm_player.audio_set_volume(80)
    
    alarm_player.play()


def stop_alarm():
    global alarm_player, was_playing_before_alarm
    if alarm_player is not None:
        alarm_player.stop()
        alarm_player = None
    if was_playing_before_alarm and playing[0] is not None:
        playing[0].play()
        was_playing_before_alarm = False


def play_listening():
    media = vlc_instance.media_new("assets/sounds/listening.mp3")
    player = vlc_instance.media_player_new()
    player.set_media(media)
    player.audio_set_volume(80)
    player.play()
    # Wait for sound to finish
    while player.get_state() != vlc.State.Ended:
        sleep(0.1)
    player.stop()


def play_action_completed():
    media = vlc_instance.media_new("assets/sounds/action_completed.mp3")
    player = vlc_instance.media_player_new()
    player.set_media(media)
    player.audio_set_volume(80)
    player.play()
    # Wait for sound to finish
    while player.get_state() != vlc.State.Ended:
        sleep(0.1)
    player.stop()


def play_done_listening():
    media = vlc_instance.media_new("assets/sounds/done_listening.mp3")
    player = vlc_instance.media_player_new()
    player.set_media(media)
    player.audio_set_volume(80)
    player.play()
    # Wait for sound to finish
    while player.get_state() != vlc.State.Ended:
        sleep(0.1)
    player.stop()


if __name__ == "__main__":
    play(get_random())
    sleep(60000)  # Use ctrl-C to stop
    # play("amish paradise")
    # sleep(5)
    # pause()
    # sleep(5)
    # resume()
    # sleep(60)

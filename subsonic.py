# A simple subsonic API designed for Atlas
import requests
import xmltodict
from config import config


def api(path, return_url=False, as_xml=True, **kwargs):
    extra_args = "&".join([f"{k}={v}" for k, v in kwargs.items()])
    url = f"{config.music.server()}/rest/{path}?u={config.music.username()}&p={config.music.password()}&v=1.12.0&c=Atlas&{extra_args}"
    if return_url:
        return url
    else:
        content = requests.get(url).content.decode()
        if as_xml:
            return xmltodict.parse(content)
        else:
            return content


if __name__ == "__main__":
    from pprint import pprint
    xml = api("search2", query="ascend")
    pprint(xml)
    song_id = xml["subsonic-response"]['searchResult2']["song"][0]["@id"]
    print(api("stream", id=song_id, return_url=True))

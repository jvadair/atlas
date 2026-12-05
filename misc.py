from string import punctuation
UNPRONOUNCABLE = r"""#$%&*-<=>[\]^_`{|}~"""


def remove_punctuation(text: str, preserve_underscores: bool = False) -> str:
    if preserve_underscores:
        return text.translate(str.maketrans('', '', punctuation.replace('_', '')))
    return text.translate(str.maketrans("", "", punctuation))


def remove_unpronounceable(text: str):
    return text.translate(str.maketrans("", "", UNPRONOUNCABLE))

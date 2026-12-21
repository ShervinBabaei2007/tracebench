import re


def is_digits(text):
    return re.fullmatch(r"\d+", text) is not None

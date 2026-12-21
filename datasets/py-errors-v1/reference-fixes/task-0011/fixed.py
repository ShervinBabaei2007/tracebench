import collections


def most_common(items):
    counter = collections.Counter(items)
    return counter.most_common(1)[0][0]

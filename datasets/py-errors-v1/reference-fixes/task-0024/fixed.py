def average_pair(pairs):
    total = 0
    for pair in pairs:
        total += pair[0] + pair[1]
    return total / len(pairs)

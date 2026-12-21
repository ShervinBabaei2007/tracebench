async def produce():
    for i in range(3):
        yield i


async def collect():
    out = []
    async for item in produce():
        out.append(item)
    return out

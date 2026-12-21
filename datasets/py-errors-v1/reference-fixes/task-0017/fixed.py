async def double(x):
    return x * 2


async def quadruple(x):
    result = await double(x)
    return result * result

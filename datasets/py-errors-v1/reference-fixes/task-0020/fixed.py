async def inner():
    return 5


async def outer():
    return await inner()

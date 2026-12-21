import asyncio


async def worker(n):
    await asyncio.sleep(0)
    return n * 10


async def run_all(values):
    results = await asyncio.gather(*[worker(v) for v in values])
    return results

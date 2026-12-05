import asyncio
import time


async def fake_llm_call(name: str, seconds: float) -> str:
    # asyncio.sleep stands in for waiting on a network call (e.g. an LLM API).
    await asyncio.sleep(seconds)
    return f"{name} done"


async def run_sequential() -> list[str]:
    return [await fake_llm_call(f"call-{i}", 1) for i in range(3)]


async def run_concurrent() -> list[str]:
    return await asyncio.gather(*(fake_llm_call(f"call-{i}", 1) for i in range(3)))


async def main() -> None:
    start = time.perf_counter()
    await run_sequential()
    print(f"sequential: {time.perf_counter() - start:.1f}s")

    start = time.perf_counter()
    await run_concurrent()
    print(f"concurrent: {time.perf_counter() - start:.1f}s")


if __name__ == "__main__":
    asyncio.run(main())

import asyncio

async def hello():
    print("hello")
    await asyncio.sleep(1)
    print("done")

async def cook_one(i):
    print(f"第 {i} 碗：烧水")
    await asyncio.sleep(5)
    print(f"第 {i} 碗：下面")
    await asyncio.sleep(3)
    print(f"第 {i} 碗：捞面")

async def main():
    await asyncio.gather(
        cook_one(1), cook_one(2), cook_one(3), cook_one(4), cook_one(5)
    )

if __name__ == "__main__":
    # asyncio.run(main())
    c = hello()
    print(type(c))

    asyncio.run(hello())

import asyncio
from ollama import AsyncClient, Client

async def test_async_ollama():
    print("Testing Async Ollama Connection...")
    try:
        client = AsyncClient()
        resp = await client.list()
        print(f"Async verify success. Models: {[m['name'] for m in resp['models'][:3]]}")
    except Exception as e:
        print(f"Async verify failed: {e}")

def test_sync_ollama():
    print("Testing Sync Ollama Connection...")
    try:
        client = Client()
        resp = client.list()
        print(f"Sync verify success. Models: {[m['name'] for m in resp['models'][:3]]}")
    except Exception as e:
        print(f"Sync verify failed: {e}")

if __name__ == "__main__":
    test_sync_ollama()
    asyncio.run(test_async_ollama())

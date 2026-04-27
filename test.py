import asyncio
import sys
import codecs
from agent import stream_itinerary

# Fix windows console encoding for emoji
sys.stdout = codecs.getwriter('utf-8')(sys.stdout.detach())

trip = {
    'origin': 'Delhi',
    'destination': 'Mumbai',
    'budget': 50000,
    'days': 3,
    'travel_class': 'Economy'
}

async def main():
    async for e in stream_itinerary(trip):
        print(e)

if __name__ == '__main__':
    asyncio.run(main())

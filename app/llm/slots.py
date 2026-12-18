class GenerationSlots:
    """Counts the generations running at once, because they share the server's CPU.

    A request that finds no free slot is turned away (429) instead of waiting, so nobody
    queues behind someone else's itinerary. Only the event loop touches the counter, so it
    needs no lock.
    """

    def __init__(self, limit: int) -> None:
        self.limit = limit
        self.in_use = 0

    def try_acquire(self) -> bool:
        if self.in_use >= self.limit:
            return False
        self.in_use += 1
        return True

    def release(self) -> None:
        self.in_use -= 1


generation_slots = GenerationSlots(limit=2)

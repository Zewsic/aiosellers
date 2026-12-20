from ..transport import StarvellTransport
from .account import RawAccount, RawCatalog
from .chats import RawChats
from .offers import RawOffers
from .orders import RawOrders
from .reviews import RawReviews


class RawAPI:
    """Low-level Starvell HTTP access."""

    def __init__(self, transport: StarvellTransport) -> None:
        self.account = RawAccount(transport)
        self.catalog = RawCatalog(transport)
        self.chats = RawChats(transport)
        self.orders = RawOrders(transport)
        self.reviews = RawReviews(transport)
        self.offers = RawOffers(transport)


__all__ = ["RawAPI"]

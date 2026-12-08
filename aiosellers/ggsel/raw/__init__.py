from ..transport import GGSelTransport
from .account import RawAccount
from .advertising import RawAdvertising
from .categories import RawCategories
from .chats import RawChats
from .jobs import RawJobs
from .legacy_products import RawLegacyProducts
from .offers import RawOffers
from .options import RawOptions
from .orders import RawOrders
from .products import RawProducts
from .reviews import RawReviews


class RawAPI:
    """Low-level GGSel HTTP access."""

    def __init__(self, transport: GGSelTransport) -> None:
        self.offers = RawOffers(transport)
        self.products = RawProducts(transport)
        self.options = RawOptions(transport)
        self.categories = RawCategories(transport)
        self.advertising = RawAdvertising(transport)
        self.jobs = RawJobs(transport)
        self.account = RawAccount(transport)
        self.orders = RawOrders(transport)
        self.chats = RawChats(transport)
        self.reviews = RawReviews(transport)
        self.goods = RawLegacyProducts(transport)


__all__ = ["RawAPI"]

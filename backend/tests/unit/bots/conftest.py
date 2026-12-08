from barber.application.context import ShopContext
from barber.application.dialog import ChannelProfile, Dialog, DialogRunner
from barber.domain.assignment import LeastLoaded
from barber.domain.catalog import BarberLevel
from tests.fakes import TZ, FakeUowFactory, FixedClock, MemoryDialogStore, Store
from tests.unit.dialog.conftest import SHOP


def make_runner(profile: ChannelProfile) -> tuple[DialogRunner, Store]:
    store = Store()
    store.add_barber("Артём", BarberLevel.TOP)
    store.add_service("Стрижка", 60, 1800)
    ctx = ShopContext(tz=TZ, clock=FixedClock())
    dialog = Dialog(FakeUowFactory(store), ctx, LeastLoaded(), SHOP, profile)
    return DialogRunner(dialog, MemoryDialogStore()), store

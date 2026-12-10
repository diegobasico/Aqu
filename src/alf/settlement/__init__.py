from ..models import SettlementMethod
from .ishihara_yoshimine import ishihara_yoshimine
from .tokimatsu_seed import tokimatsu_seed

METHODS: dict[str, SettlementMethod] = {
    'ishihara-yoshimine': ishihara_yoshimine,
    'tokimatsu-seed': tokimatsu_seed,
}

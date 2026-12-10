from ..models import FSMethod
from .youd import youd
from .boulanger_idriss import boulanger_idriss
from .tokimatus_yoshimi import tokimatsu_yoshimi

METHODS: dict[str, FSMethod] = {
    'youd': youd,
    'boulanger-idriss-2014': boulanger_idriss,
    'tokimatsu-yoshimi-1983': tokimatsu_yoshimi,
}

# 配置模块
from .achievements import ACHIEVEMENTS
from .cow_config import COW_INTERACTIONS, COW_LEVELS, COW_NICKNAMES, DEFAULT_COW
from .lottery_items import LOTTERY_ITEMS
from .shop_items import DEFAULT_SHOP_ITEMS
from .spin_config import SPIN_CONFIG, SPIN_REWARDS

__all__ = [
    "ACHIEVEMENTS",
    "COW_INTERACTIONS",
    "COW_LEVELS",
    "COW_NICKNAMES",
    "DEFAULT_COW",
    "DEFAULT_SHOP_ITEMS",
    "LOTTERY_ITEMS",
    "SPIN_CONFIG",
    "SPIN_REWARDS",
]

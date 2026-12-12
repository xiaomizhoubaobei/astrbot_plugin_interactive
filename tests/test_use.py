"""使用物品命令测试：咖啡恢复次数、经验卡、未知物品。"""

from datetime import datetime

import pytest
from astrbot_plugin_interactive.commands.use import UseCommand
from astrbot_plugin_interactive.data.user_manager import UserManager
from astrbot_plugin_interactive.utils.logger_manager import PluginLogger


@pytest.fixture
def use(fake_star):
    return UseCommand(fake_star, UserManager(fake_star), PluginLogger("test"))


class TestUseItem:
    async def test_coffee_restores_daily_count(self, use, fake_event, fresh_user):
        fresh_user["inventory"].append(
            {"id": "coffee", "name": "提神咖啡", "description": "x", "count": 1}
        )
        fresh_user["daily_command_count"] = 6  # 命令计数控先 +1 → 7，咖啡 -5 → 2
        fresh_user["last_command_date"] = (
            f"{datetime.now().year}-{datetime.now().month}-{datetime.now().day}"  # 预置今天，避免每日计数被重置
        )
        await use.handle(fake_event, "coffee")
        user = await use.user_manager.get_user_data("user1", "qq")
        assert user["daily_command_count"] == 2  # 7 - 5
        assert "咖啡" in fake_event.message

    async def test_coffee_floors_at_zero(self, use, fake_event, fresh_user):
        fresh_user["inventory"].append(
            {"id": "coffee", "name": "提神咖啡", "description": "x", "count": 1}
        )
        fresh_user["daily_command_count"] = 3
        await use.handle(fake_event, "coffee")
        user = await use.user_manager.get_user_data("user1", "qq")
        assert user["daily_command_count"] == 0

    async def test_exp_card_message(self, use, fake_event, fresh_user):
        fresh_user["inventory"].append(
            {"id": "exp_card", "name": "经验卡", "description": "x", "count": 1}
        )
        await use.handle(fake_event, "exp_card")
        assert "经验卡已激活" in fake_event.message
        user = await use.user_manager.get_user_data("user1", "qq")
        # 使用后物品数量减一
        assert user["inventory"] == []

    async def test_use_missing_item(self, use, fake_event, fresh_user):
        await use.handle(fake_event, "ghost")
        assert "你没有该物品" in fake_event.message

    async def test_use_requires_item_id(self, use, fake_event, fresh_user):
        await use.handle(fake_event)
        assert "请输入要使用的物品ID" in fake_event.message

    async def test_use_any_item_generic_message(self, use, fake_event, fresh_user):
        fresh_user["inventory"].append(
            {"id": "x_item", "name": "神秘物品", "description": "不知道", "count": 1}
        )
        fresh_user["daily_command_count"] = 2
        await use.handle(fake_event, "x_item")
        assert "使用了 神秘物品" in fake_event.message

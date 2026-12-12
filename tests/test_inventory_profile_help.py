"""inventory / profile / help 命令测试：物品栏渲染、资料汇总、帮助文本。"""

import pytest
from astrbot_plugin_interactive.commands.help import HelpCommand
from astrbot_plugin_interactive.commands.inventory import InventoryCommand
from astrbot_plugin_interactive.commands.profile import ProfileCommand
from astrbot_plugin_interactive.data.user_manager import UserManager
from astrbot_plugin_interactive.utils.logger_manager import PluginLogger


@pytest.fixture
def inventory(fake_star):
    return InventoryCommand(UserManager(fake_star), PluginLogger("test"))


@pytest.fixture
def profile(fake_star):
    return ProfileCommand(UserManager(fake_star), PluginLogger("test"))


class TestInventory:
    async def test_empty_inventory(self, inventory, fake_event, fresh_user):
        await inventory.handle(fake_event)
        assert "物品栏空空如也" in fake_event.message

    async def test_lists_items_with_description(
        self, inventory, fake_event, fresh_user
    ):
        fresh_user["inventory"] = [
            {
                "id": "coffee",
                "name": "提神咖啡",
                "description": "恢复5次使用",
                "count": 2,
            }
        ]
        await inventory.handle(fake_event)
        msg = fake_event.message
        assert "[coffee]" in msg and "提神咖啡" in msg and "x2" in msg
        assert "恢复5次使用" in msg
        assert "use <物品ID>" in msg

    async def test_no_session_id(self, inventory, fake_event):
        fake_event.session_id = ""
        await inventory.handle(fake_event)
        assert "无法获取用户ID" in fake_event.message


class TestProfile:
    async def test_profile_summary(self, profile, fake_event, fresh_user):
        fresh_user["games_won"] = 3
        fresh_user["games_played"] = 5
        fresh_user["ssr_count"] = 2
        fresh_user["total_spent"] = 120
        fresh_user["daily_command_count"] = 4
        fresh_user["has_double_card"] = True
        fresh_user["hint_tokens"] = 2
        fresh_user["lucky_charm_count"] = 1
        fresh_user["inventory"] = [
            {"id": "coffee", "name": "提神咖啡", "description": "x", "count": 1}
        ]
        await profile.handle(fake_event)
        msg = fake_event.message
        assert "user1 的个人资料" in msg
        assert "积分: 100" in msg
        assert "3 胜 / 5 场" in msg
        assert "抽中SSR: 2 次" in msg
        assert "商店消费: 120 积分" in msg
        assert "双倍卡: 1 张" in msg
        assert "提示牌: 2 枚" in msg
        assert "幸运符: 1 个" in msg
        assert "提神咖啡 x1" in msg

    async def test_profile_defaults_for_missing_spin_fields(
        self, profile, fake_event, fresh_user
    ):
        """用户档案缺 spin 子字段时资料命令用 .get 兜底不崩。"""
        fresh_user.pop("total_spins", None)
        fresh_user.pop("free_spin_count", None)
        await profile.handle(fake_event)
        assert "幸运转盘: 0 次" in fake_event.message

    async def test_profile_empty_inventory(self, profile, fake_event, fresh_user):
        await profile.handle(fake_event)
        assert "物品栏:" in fake_event.message
        assert "无" in fake_event.message


class TestHelp:
    async def test_help_text_lists_all_commands(self, fake_event):
        cmd = HelpCommand()
        await cmd.handle(fake_event)
        msg = fake_event.message
        for section in (
            "猜数字游戏",
            "每日签到",
            "幸运抽奖",
            "幸运转盘",
            "积分商店",
            "使用物品",
            "牛牛系统",
            "成就系统",
            "个人资料",
        ):
            assert section in msg
        assert "guess start" in msg and "shop buy" in msg and "spin pay" in msg

"""签到命令测试：连续签到、双倍卡、周奖励、重复签到拦截。"""

from datetime import datetime, timedelta

import pytest

from astrbot_plugin_interactive.commands.sign import SignCommand
from astrbot_plugin_interactive.commands.achievements import AchievementManager

from astrbot_plugin_interactive.data.user_manager import UserManager
from astrbot_plugin_interactive.utils.logger_manager import PluginLogger


@pytest.fixture
def sign(fake_star):
    um = UserManager(fake_star)

    return SignCommand(
        fake_star,
        um,
        AchievementManager(um, PluginLogger("test")),
        PluginLogger("test"),
    )


class TestSignRewards:
    async def test_first_sign_reward(self, sign, fake_event, fresh_user):
        """首签：base 10 + 连续加成 2 = 12。"""
        await sign.handle(fake_event)
        user = await UserManager(sign.star).get_user_data("user1", "qq")
        assert user["consecutive_days"] == 1
        assert user["total_sign_days"] == 1
        assert user["points"] == 112  # 100 初始 + 12
        assert "签到成功" in fake_event.message

    async def test_double_sign_blocked(self, sign, fake_event, fresh_user):
        """当天重复签到被拦截，积分不重复发放。"""
        fresh_user["last_sign"] = datetime.now().strftime("%Y-%m-%d")
        await sign.handle(fake_event)
        user = await sign.user_manager.get_user_data("user1", "qq")
        assert user["points"] == 100

    async def test_consecutive_after_yesterday(self, sign, fake_event, fresh_user):
        """昨天签过：今天连续天数 +1。"""
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        fresh_user["last_sign"] = yesterday
        fresh_user["consecutive_days"] = 1  # 昨天已连签 1 天，今天 1+1
        await sign.handle(fake_event)
        user = await sign.user_manager.get_user_data("user1", "qq")
        assert user["consecutive_days"] == 2
        # 连续加成 min(100, 2*2) = 4 → 100+10+4=114
        assert user["points"] == 114

    async def test_streak_reset_after_gap(self, sign, fake_event, fresh_user):
        """中断签到后连续天数重置为 1。"""
        fresh_user["last_sign"] = "2020-1-1"
        fresh_user["consecutive_days"] = 99
        await sign.handle(fake_event)
        user = await sign.user_manager.get_user_data("user1", "qq")
        assert user["consecutive_days"] == 1

    async def test_double_card_doubles_base(self, sign, fake_event, fresh_user):
        """双倍卡：base 翻倍且消耗。"""
        fresh_user["has_double_card"] = True
        await sign.handle(fake_event)
        user = await sign.user_manager.get_user_data("user1", "qq")
        assert user["has_double_card"] is False
        # base 20 + 连续加成 2 = 22
        assert user["points"] == 122
        assert "双倍卡生效" in fake_event.message

    async def test_week7_bonus(self, sign, fake_event, fresh_user):
        """连续签到第 7 天额外 +50。"""
        fresh_user["consecutive_days"] = 6
        fresh_user["total_sign_days"] = 6
        # 聚焦签到奖励数学：预置成就全解锁，让真实成就管理器为 no-op
        from config import ACHIEVEMENTS

        fresh_user["achievements"] = [a["id"] for a in ACHIEVEMENTS]
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        fresh_user["last_sign"] = yesterday
        await sign.handle(fake_event)
        user = await sign.user_manager.get_user_data("user1", "qq")
        assert user["consecutive_days"] == 7
        # base 10 + 连续加成 14 + 周奖励 50 = 74
        assert user["points"] == 174
        assert "连续签到满 7 天" in fake_event.message

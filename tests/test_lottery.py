"""抽奖命令测试：免费券优先、积分消耗、幸运护符概率加成、各档奖励。"""

import pytest
from astrbot_plugin_interactive.commands.achievements import AchievementManager
from astrbot_plugin_interactive.commands.lottery import LotteryCommand
from astrbot_plugin_interactive.data.user_manager import UserManager
from astrbot_plugin_interactive.utils.logger_manager import PluginLogger


@pytest.fixture
def lottery(fake_star):
    um = UserManager(fake_star)

    return LotteryCommand(
        fake_star,
        um,
        AchievementManager(um, PluginLogger("test")),
        PluginLogger("test"),
    )


class TestFreeTicket:
    async def test_free_ticket_consumed_first(
        self, lottery, fake_event, fresh_user, monkeypatch
    ):
        """有免费券时优先消耗券、不扣积分。"""
        fresh_user["free_lottery_count"] = 1
        monkeypatch.setattr(
            "astrbot_plugin_interactive.commands.lottery.random.random", lambda: 0.9
        )  # 固定 N 档，无额外奖励
        await lottery.handle(fake_event)
        user = await lottery.user_manager.get_user_data("user1", "qq")
        assert user["free_lottery_count"] == 0
        assert user["points"] == 100
        assert "(使用免费券)" in fake_event.message

    async def test_paid_spin_costs_10_points(
        self, lottery, fake_event, fresh_user, monkeypatch
    ):
        monkeypatch.setattr(
            "astrbot_plugin_interactive.commands.lottery.random.random", lambda: 0.9
        )  # 固定 N 档，无额外奖励
        await lottery.handle(fake_event)
        user = await lottery.user_manager.get_user_data("user1", "qq")
        assert user["points"] == 90  # 100 - 10
        assert user["total_spent"] == 10

    async def test_insufficient_points(self, lottery, fake_event, fresh_user):
        fresh_user["points"] = 9
        await lottery.handle(fake_event)
        assert "积分不足" in fake_event.message
        user = await lottery.user_manager.get_user_data("user1", "qq")
        assert user["points"] == 9


class TestCharmEffect:
    async def test_charm_boosts_thresholds_and_consumes(
        self, lottery, fake_event, fresh_user, monkeypatch
    ):
        """幸运护符：SSR/SR/R 阈值 ×1.2，护符消耗。"""
        fresh_user["lucky_charm_count"] = 1
        monkeypatch.setattr(
            "astrbot_plugin_interactive.commands.lottery.random.random", lambda: 0.01
        )
        await lottery.handle(fake_event)
        user = await lottery.user_manager.get_user_data("user1", "qq")
        assert user["lucky_charm_count"] == 0
        assert "幸运护符生效" in fake_event.message
        # rand 0.01 < SSR 阈值 5%*1.2=6% → SSR 档 +100 积分
        assert user["points"] == 190  # 消耗10 后 +90，SSR 档 +100 积分

    async def test_no_charm_standard_thresholds(
        self, lottery, fake_event, fresh_user, monkeypatch
    ):
        """无护符：rand 落 SR 档（5%~15%）。"""
        monkeypatch.setattr(
            "astrbot_plugin_interactive.commands.lottery.random.random", lambda: 0.10
        )
        await lottery.handle(fake_event)
        user = await lottery.user_manager.get_user_data("user1", "qq")
        # SR 档 +30 积分
        assert user["points"] == 90 + 30


class TestTierRewards:
    @pytest.mark.parametrize(
        "rand, tier_index, pts_delta, extra",
        [
            (0.01, 0, 100, True),  # SSR：+100 积分 + 100 奖励
            (0.10, 1, 30, False),  # SR：+30 奖励
            (0.30, 2, 10, False),  # R：+10 奖励
            (0.90, 3, 0, False),  # N：无奖励
        ],
    )
    async def test_tier_rewards(
        self,
        lottery,
        fake_event,
        fresh_user,
        monkeypatch,
        rand,
        tier_index,
        pts_delta,
        extra,
    ):
        monkeypatch.setattr(
            "astrbot_plugin_interactive.commands.lottery.random.random", lambda: rand
        )
        await lottery.handle(fake_event)
        user = await lottery.user_manager.get_user_data("user1", "qq")
        assert user["points"] == 90 + pts_delta
        if tier_index == 0:
            assert user["ssr_count"] == 1

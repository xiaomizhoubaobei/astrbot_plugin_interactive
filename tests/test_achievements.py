"""成就系统测试：各成就判定条件、转盘成就（历史记录）、重复解锁去重。"""

import pytest
from astrbot_plugin_interactive.commands.achievements import (
    AchievementManager,
    AchievementsCommand,
)
from astrbot_plugin_interactive.data.user_manager import UserManager
from astrbot_plugin_interactive.utils.logger_manager import PluginLogger


@pytest.fixture
def am(fake_star):
    return AchievementManager(UserManager(fake_star), PluginLogger("test"))


class TestConditionChecks:
    async def test_first_blood(self, am, fake_event, fresh_user):
        fresh_user["games_won"] = 1
        await am.check("user1", "qq", fresh_user, fake_event)
        assert "first_blood" in fresh_user["achievements"]

    async def test_millionaire(self, am, fake_event, fresh_user):
        fresh_user["points"] = 500
        await am.check("user1", "qq", fresh_user, fake_event)
        assert "millionaire" in fresh_user["achievements"]

    async def test_sign_master(self, am, fake_event, fresh_user):
        fresh_user["consecutive_days"] = 7
        await am.check("user1", "qq", fresh_user, fake_event)
        assert "sign_master" in fresh_user["achievements"]

    async def test_game_addict(self, am, fake_event, fresh_user):
        fresh_user["games_played"] = 20
        await am.check("user1", "qq", fresh_user, fake_event)
        assert "game_addict" in fresh_user["achievements"]

    async def test_lottery_king(self, am, fake_event, fresh_user):
        fresh_user["ssr_count"] = 5
        await am.check("user1", "qq", fresh_user, fake_event)
        assert "lottery_king" in fresh_user["achievements"]

    async def test_shopper(self, am, fake_event, fresh_user):
        fresh_user["total_spent"] = 1000
        await am.check("user1", "qq", fresh_user, fake_event)
        assert "shopper" in fresh_user["achievements"]

    async def test_spin_beginner(self, am, fake_event, fresh_user):
        fresh_user["spin"] = {"total_spins": 1}
        await am.check("user1", "qq", fresh_user, fake_event)
        assert "spin_beginner" in fresh_user["achievements"]

    async def test_spin_regular(self, am, fake_event, fresh_user):
        fresh_user["spin"] = {"total_spins": 9}
        await am.check("user1", "qq", fresh_user, fake_event)
        assert "spin_regular" not in fresh_user["achievements"]
        fresh_user["spin"] = {"total_spins": 10}
        await am.check("user1", "qq", fresh_user, fake_event)
        assert "spin_regular" in fresh_user["achievements"]

    async def test_lucky_star_requires_tier1(self, am, fake_event, fresh_user):
        fresh_user["spin"] = {
            "history": [
                {"date": "2026-12-12", "tier": 3},
                {"date": "2026-12-11", "tier": 2},
            ]
        }
        await am.check("user1", "qq", fresh_user, fake_event)
        assert "lucky_star" not in fresh_user["achievements"]
        fresh_user["spin"] = {"history": [{"date": "2026-12-12", "tier": 1}]}
        await am.check("user1", "qq", fresh_user, fake_event)
        assert "lucky_star" in fresh_user["achievements"]


class TestSpinMaster:
    async def test_spin_master_needs_7_consecutive_days(
        self, am, fake_event, fresh_user
    ):
        """最近 7 天（含今天）都有转盘记录才解锁。"""
        from datetime import datetime, timedelta

        today = datetime.now().date()
        history = [
            {"date": (today - timedelta(days=i)).strftime("%Y-%m-%d"), "tier": 2}
            for i in range(7)
        ]
        fresh_user["spin"] = {"history": history, "total_spins": 7}
        await am.check("user1", "qq", fresh_user, fake_event)
        assert "spin_master" in fresh_user["achievements"]

    async def test_spin_master_gap_blocks(self, am, fake_event, fresh_user):
        from datetime import datetime, timedelta

        today = datetime.now().date()
        history = [
            {"date": (today - timedelta(days=i)).strftime("%Y-%m-%d"), "tier": 2}
            for i in range(6)
        ] + [{"date": "2020-1-1", "tier": 2}]  # 断档
        fresh_user["spin"] = {"history": history, "total_spins": 7}
        await am.check("user1", "qq", fresh_user, fake_event)
        assert "spin_master" not in fresh_user["achievements"]

    async def test_spin_master_bad_dates_skipped(self, am, fake_event, fresh_user):
        """坏日期记录被跳过不崩溃。"""
        from datetime import datetime, timedelta

        today = datetime.now().date()
        history = [{"date": "not-a-date", "tier": 2}]
        for i in range(7):  # 7 个有效日期 + 1 条坏日期（被跳过）
            history.append(
                {"date": (today - timedelta(days=i)).strftime("%Y-%m-%d"), "tier": 2}
            )
        fresh_user["spin"] = {"history": history}
        await am.check("user1", "qq", fresh_user, fake_event)
        assert "spin_master" in fresh_user["achievements"]


class TestUnlockBehavior:
    async def test_unlocked_once_not_repeated(self, am, fake_event, fresh_user):
        """已解锁成就不重复发奖。"""
        fresh_user["achievements"] = ["first_blood"]
        fresh_user["games_won"] = 1
        await am.check("user1", "qq", fresh_user, fake_event)
        assert fresh_user["achievements"] == ["first_blood"]

    async def test_unlock_grants_reward_and_message(self, am, fake_event, fresh_user):
        fresh_user["games_won"] = 1
        await am.check("user1", "qq", fresh_user, fake_event)
        assert "解锁成就" in fake_event.message
        assert fresh_user["points"] == 100 + 50  # first_blood 奖励 50


class TestAchievementsCommand:
    @pytest.fixture
    def acmd(self, fake_star):
        return AchievementsCommand(UserManager(fake_star), PluginLogger("test"))

    async def test_no_session_id(self, acmd, fake_event):
        fake_event.session_id = ""
        await acmd.handle(fake_event)
        assert "无法获取用户ID" in fake_event.message

    async def test_lists_unlocked_and_locked(self, acmd, fake_event, fresh_user):
        fresh_user["achievements"] = ["first_blood"]
        await acmd.handle(fake_event)
        msg = fake_event.message
        assert "已解锁成就" in msg
        assert "初出茅庐" in msg  # 成就名（first_blood）
        assert "未解锁成就" in msg
        assert "积分大亨" in msg  # 未解锁项也列出

"""转盘命令测试：免费次数优先、付费消耗、概率分层、奖品信息。"""

import pytest
from astrbot_plugin_interactive.commands.achievements import AchievementManager
from astrbot_plugin_interactive.commands.spin import SpinCommand
from astrbot_plugin_interactive.data.user_manager import UserManager
from astrbot_plugin_interactive.utils.logger_manager import PluginLogger


@pytest.fixture
def spin(fake_star):
    um = UserManager(fake_star)

    return SpinCommand(
        fake_star,
        um,
        AchievementManager(um, PluginLogger("test")),
        PluginLogger("test"),
    )


class TestSpinCost:
    async def test_free_spin_consumes_quota(
        self, spin, fake_event, fresh_user, monkeypatch
    ):
        """默认走免费次数并扣减。"""
        assert fresh_user["free_spin_count"] == 1
        import astrbot_plugin_interactive.commands.spin as spin_mod

        monkeypatch.setattr(spin_mod.random, "random", lambda: 0.99)
        await spin.handle(fake_event)
        user = await spin.user_manager.get_user_data("user1", "qq")
        assert user["free_spin_count"] == 0
        assert user["points"] == 100  # 免费不扣分
        assert "恭喜" in fake_event.message or "很遗憾" in fake_event.message

    async def test_paid_spin_costs_50(self, spin, fake_event, fresh_user, monkeypatch):
        fresh_user["free_spin_count"] = 0
        import astrbot_plugin_interactive.commands.spin as spin_mod

        monkeypatch.setattr(spin_mod.random, "random", lambda: 0.99)
        await spin.handle(fake_event)
        user = await spin.user_manager.get_user_data("user1", "qq")
        assert user["points"] == 50  # 100 - 50
        assert user["total_spent"] == 50

    async def test_explicit_pay_ignores_free_quota(
        self, spin, fake_event, fresh_user, monkeypatch
    ):
        """spin pay 即使还有免费次数也扣费。"""
        import astrbot_plugin_interactive.commands.spin as spin_mod

        monkeypatch.setattr(spin_mod.random, "random", lambda: 0.99)
        await spin.handle(fake_event, "pay")
        user = await spin.user_manager.get_user_data("user1", "qq")
        assert user["points"] == 50
        assert user["free_spin_count"] == 1  # 免费次数未动

    async def test_insufficient_points(self, spin, fake_event, fresh_user):
        fresh_user["free_spin_count"] = 0
        fresh_user["points"] = 49
        await spin.handle(fake_event)
        assert "积分不足" in fake_event.message

    async def test_no_such_session(self, spin, fake_event):
        """session_id 缺失直接拒绝。"""
        fake_event.session_id = ""
        await spin.handle(fake_event)
        assert fake_event.result is not None


class TestSpinWheel:
    @pytest.mark.parametrize(
        "rand, expected",
        [
            (0.005, "特等奖"),
            (0.03, "一等奖"),
            (0.10, "二等奖"),
            (0.20, "三等奖"),
            (0.40, "四等奖"),
            (0.65, "五等奖"),
            (0.99, "谢谢参与"),
        ],
    )
    def test_wheel_tiers(self, spin, rand, expected):
        prize = spin._spin_wheel()
        # _spin_wheel 直接用 random.random()，这里用注入模拟
        import astrbot_plugin_interactive.commands.spin as spin_mod

        original = spin_mod.random.random
        spin_mod.random.random = lambda: rand
        try:
            prize = spin._spin_wheel()
        finally:
            spin_mod.random.random = original
        assert prize["name"] == expected

    def test_wheel_fallback_to_lowest(self, spin):
        """概率累加超 1 时落最低档。"""
        import astrbot_plugin_interactive.commands.spin as spin_mod

        original = spin_mod.random.random
        spin_mod.random.random = lambda: 0.999999
        try:
            prize = spin._spin_wheel()
            assert prize["points"] == 0 or prize["name"] == "谢谢参与"
        finally:
            spin_mod.random.random = original

    def test_prizes_probabilities_sum_to_one(self, spin):
        assert abs(sum(p["probability"] for p in spin.prizes) - 1.0) < 1e-9

    def test_prizes_info(self, spin):
        info = spin.get_prizes_info()
        assert "特等奖" in info
        assert "1%" in info  # 0.01 → 1%
        assert "50 积分/次" in info


class TestSpinSubcommands:
    async def test_info_subcommand(self, spin, fake_event):
        await spin.handle(fake_event, "info")
        assert "幸运转盘奖品" in fake_event.message
        assert "1%" in fake_event.message  # 特等奖 1%

    async def test_help_subcommand(self, spin, fake_event):
        await spin.handle(fake_event, "help")
        assert "幸运转盘帮助" in fake_event.message
        assert "spin pay" in fake_event.message

    async def test_paid_spin_hits_top_prize(
        self, spin, fake_event, fresh_user, monkeypatch
    ):
        """付费转到特等奖：消息走'恭喜'正分支，积分 +500 - 50。"""
        fresh_user["free_spin_count"] = 0
        from config import ACHIEVEMENTS

        fresh_user["achievements"] = [a["id"] for a in ACHIEVEMENTS]  # 成就 no-op
        import astrbot_plugin_interactive.commands.spin as spin_mod

        monkeypatch.setattr(spin_mod.random, "random", lambda: 0.005)
        await spin.handle(fake_event, "pay")
        user = await spin.user_manager.get_user_data("user1", "qq")
        assert user["points"] == 550  # 100 - 50 + 500
        assert "恭喜" in fake_event.message
        assert "特等奖" in fake_event.message

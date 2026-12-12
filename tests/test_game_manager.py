"""GameManager 内存局内状态测试：创建/查询/删除、提示范围、计分。"""

import pytest

from astrbot_plugin_interactive.data.game_manager import GameManager
from astrbot_plugin_interactive.utils.logger_manager import PluginLogger


@pytest.fixture
def gm():
    return GameManager(PluginLogger("test"))


class TestGameLifecycle:
    def test_create_and_get(self, gm):
        game = gm.create_guess_game("qq:user1", 100)
        assert 1 <= game["target_number"] <= 100
        assert game["max_number"] == 100
        got = gm.get_game("qq:user1")
        assert got is game

    def test_get_missing_game(self, gm):
        assert gm.get_game("missing") is None

    def test_delete_game(self, gm):
        gm.create_guess_game("qq:user1")
        assert gm.delete_game("qq:user1") is True
        assert gm.get_game("qq:user1") is None
        assert gm.delete_game("missing") is False

    def test_update_attempts(self, gm):
        gm.create_guess_game("qq:user1")
        gm.update_game_attempts("qq:user1")
        assert gm.get_game("qq:user1")["attempts"] == 1
        gm.update_game_attempts("qq:user1")
        assert gm.get_game("qq:user1")["attempts"] == 2

    def test_update_missing_game_noop(self, gm):
        """不存在的 game_key 调 update 不报错、不建键。"""
        gm.update_game_attempts("missing")
        assert gm.get_game("missing") is None


class TestHintRange:
    def test_range_centered_on_target(self, gm):
        game = gm.create_guess_game("qq:user1", 100)
        game["target_number"] = 50
        lower, upper = gm.get_hint_range(game)
        # range_val = 100 // 10 = ±10
        assert lower == 40
        assert upper == 60

    def test_range_clamped_at_boundaries(self, gm):
        """目标贴边时范围被夹在 1~max_number 内。"""
        game = gm.create_guess_game("qq:user1", 100)
        game["target_number"] = 1
        lower, upper = gm.get_hint_range(game)
        assert lower == 1
        assert upper == 11
        game["target_number"] = 100
        lower, upper = gm.get_hint_range(game)
        assert lower == 90
        assert upper == 100

    def test_range_with_custom_max(self, gm):
        game = gm.create_guess_game("qq:user1", 10)
        game["target_number"] = 5
        lower, upper = gm.get_hint_range(game)
        assert lower == 4
        assert upper == 6


class TestScoreCalc:
    def test_score_bounds(self, gm):
        """attempts 越少分越高；刚开局用时≈0，时间加成取满。"""
        from datetime import datetime

        game = gm.create_guess_game("qq:user1")
        game["attempts"] = 0
        game["start_time"] = int(datetime.now().timestamp() * 1000)  # 刚开局
        base, bonus = gm.calculate_game_score(game)
        assert base == 50  # (10-0)*5
        assert bonus >= 118  # (60-秒)*2，秒数≈0~1

    def test_score_min_clamped(self, gm):
        """attempts>=10 与用时>=60s 时双双触底为 5 分。"""
        game = {"attempts": 99, "start_time": 0, "max_number": 100}
        base, bonus = gm.calculate_game_score(game)
        assert base == 5  # max(1, 10-99)*5 == 5
        assert bonus == 2  # max(1, 60-秒)*2，秒数远超 60 → 1*2

"""猜数字命令测试：开局/猜测/提示/放弃/计分/经验卡。"""

import pytest

from astrbot_plugin_interactive.commands.guess import GuessCommand
from astrbot_plugin_interactive.data.game_manager import GameManager
from astrbot_plugin_interactive.commands.achievements import AchievementManager

from astrbot_plugin_interactive.data.user_manager import UserManager
from astrbot_plugin_interactive.utils.logger_manager import PluginLogger


@pytest.fixture
def guess(fake_star):
    um = UserManager(fake_star)
    gm = GameManager(PluginLogger("test"))
    return GuessCommand(
        fake_star,
        um,
        gm,
        AchievementManager(um, PluginLogger("test")),
        PluginLogger("test"),
    )


class TestStart:
    async def test_start_increments_games_played(self, guess, fake_event, fresh_user):
        await guess.handle(fake_event, "start")
        user = await guess.user_manager.get_user_data("user1", "qq")
        assert user["games_played"] == 1
        assert user["daily_command_count"] == 1

    async def test_start_creates_game(self, guess, fake_event):
        await guess.handle(fake_event, "start")
        game = guess.game_manager.get_game("qq:user1")
        assert game is not None
        assert game["max_number"] == 100


class TestGuessFlow:
    async def test_win_awards_points(self, guess, fake_event, fresh_user):
        """猜中奖励积分并计入胜场。"""
        fresh_user["points"] = 100
        game = guess.game_manager.create_guess_game("qq:user1", 100)
        game["target_number"] = 42
        guess.game_manager.update_game_attempts("qq:user1")  # 1 次尝试
        await guess.handle(fake_event, "42")
        user = await guess.user_manager.get_user_data("user1", "qq")
        assert user["games_won"] == 1
        # base 45（attempts=1 → (10-1)*5）+ time_bonus ≥ 5
        assert user["points"] > 100
        assert "恭喜" in fake_event.message
        assert guess.game_manager.get_game("qq:user1") is None

    async def test_guess_feedback_big_diff(self, guess, fake_event, fresh_user):
        """差得远提示与方向反馈。"""
        game = guess.game_manager.create_guess_game("qq:user1", 100)
        game["target_number"] = 50
        await guess.handle(fake_event, "2")
        msg = fake_event.message
        assert "猜小了" in msg
        assert "差得远" in msg

    async def test_guess_feedback_close(self, guess, fake_event, fresh_user):
        game = guess.game_manager.create_guess_game("qq:user1", 100)
        game["target_number"] = 50
        await guess.handle(fake_event, "45")
        assert "接近了" in fake_event.message

    async def test_invalid_number_rejected(self, guess, fake_event, fresh_user):
        # 只需开局存在游戏局；目标数随机即可，不读取
        guess.game_manager.create_guess_game("qq:user1", 100)
        await guess.handle(fake_event, "abc")
        assert "请输入有效的数字" in fake_event.message
        await guess.handle(fake_event, "101")
        assert "1~100" in fake_event.message
        await guess.handle(fake_event, "0")
        assert "1~100" in fake_event.message

    async def test_guess_without_game(self, guess, fake_event, fresh_user):
        await guess.handle(fake_event, "50")
        assert "还没有开始游戏" in fake_event.message

    async def test_hint_requires_tokens(self, guess, fake_event, fresh_user):
        """无提示令牌时拒绝。"""
        game = guess.game_manager.create_guess_game("qq:user1", 100)
        game["target_number"] = 50
        fresh_user["hint_tokens"] = 0
        await guess.handle(fake_event, "hint")
        assert "提示令牌" in fake_event.message

    async def test_hint_shows_range_and_consumes_token(
        self, guess, fake_event, fresh_user
    ):
        game = guess.game_manager.create_guess_game("qq:user1", 100)
        game["target_number"] = 50
        fresh_user["hint_tokens"] = 2
        await guess.handle(fake_event, "hint")
        user = await guess.user_manager.get_user_data("user1", "qq")
        assert user["hint_tokens"] == 1
        assert "40" in fake_event.message and "60" in fake_event.message

    async def test_hint_without_game(self, guess, fake_event, fresh_user):
        await guess.handle(fake_event, "hint")
        assert "还没有开始游戏" in fake_event.message

    async def test_give_up_reveals_answer(self, guess, fake_event, fresh_user):
        game = guess.game_manager.create_guess_game("qq:user1", 100)
        game["target_number"] = 73
        await guess.handle(fake_event, "giveup")
        assert "73" in fake_event.message
        assert guess.game_manager.get_game("qq:user1") is None


class TestExpCardBonus:
    async def test_exp_card_adds_20_percent(self, guess, fake_event, fresh_user):
        """持有经验卡时猜中额外 +20%。"""
        fresh_user["points"] = 100
        fresh_user["inventory"].append(
            {"id": "exp_card", "name": "经验卡", "count": 1}
        )
        game = guess.game_manager.create_guess_game("qq:user1", 100)
        game["target_number"] = 42
        await guess.handle(fake_event, "42")
        user = await guess.user_manager.get_user_data("user1", "qq")
        # base 50 + time_bonus + 20% 经验加成，> 100+50+5 保底
        assert user["points"] > 155
        assert "经验卡加成" in fake_event.message

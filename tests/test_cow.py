"""牛牛系统测试：领养/喂食/玩耍/抚摸/改名/升级/状态条。"""

import pytest
from astrbot_plugin_interactive.commands.cow import CowCommand
from astrbot_plugin_interactive.data.user_manager import UserManager
from astrbot_plugin_interactive.utils.logger_manager import PluginLogger


@pytest.fixture
def cow(fake_star):
    return CowCommand(fake_star, UserManager(fake_star), PluginLogger("test"))


class TestGuardBranches:
    async def test_no_session_id_rejected(self, cow, fake_event):
        fake_event.session_id = ""
        await cow.handle(fake_event, action="feed")
        assert "无法获取用户 ID" in fake_event.message

    async def test_invalid_action(self, cow, fake_event, fresh_user):
        await cow.handle(fake_event, action="dance")
        assert "无效操作" in fake_event.message
        assert "adopt" in fake_event.message

    async def test_feed_levels_up(self, cow, fake_event, fresh_user):
        """exp 95 +10 → 105 达 Lv2 升级线，消息含升级提示。"""
        fresh_user["cow"] = {
            "name": "小花",
            "level": 1,
            "exp": 95,
            "favor": 50,
            "health": 100,
            "mood": 100,
            "hunger": 50,
        }
        await cow.handle(fake_event, action="feed")
        user = await cow.user_manager.get_user_data("user1", "qq")
        assert user["cow"]["level"] == 2
        assert "升级" in fake_event.message
        assert "成长牛" in fake_event.message


class TestAdopt:
    async def test_adopt_creates_cow(self, cow, fake_event, fresh_user):
        await cow.handle(fake_event, action="adopt", nickname="小花")
        user = await cow.user_manager.get_user_data("user1", "qq")
        assert user["cow"]["name"] == "小花"
        assert user["cow"]["level"] == 1
        assert "领养" in fake_event.message

    async def test_adopt_twice_blocked(self, cow, fake_event, fresh_user):
        fresh_user["cow"] = {
            "name": "旧牛",
            "level": 1,
            "exp": 0,
            "favor": 0,
            "health": 100,
            "mood": 100,
            "hunger": 50,
        }
        await cow.handle(fake_event, action="adopt", nickname="新牛")
        assert "不能再领养" in fake_event.message

    async def test_adopt_requires_nickname(self, cow, fake_event, fresh_user):
        await cow.handle(fake_event, action="adopt")
        assert "请输入牛牛的昵称" in fake_event.message


class TestFeedPlayPet:
    async def test_feed_requires_points(self, cow, fake_event, fresh_user):
        fresh_user["cow"] = {
            "name": "牛",
            "level": 1,
            "exp": 0,
            "favor": 0,
            "health": 100,
            "mood": 100,
            "hunger": 50,
        }
        fresh_user["points"] = 5
        await cow.handle(fake_event, action="feed")
        assert "积分不足" in fake_event.message

    async def test_feed_restores_hunger_and_gains(self, cow, fake_event, fresh_user):
        fresh_user["cow"] = {
            "name": "牛",
            "level": 1,
            "exp": 0,
            "favor": 0,
            "health": 100,
            "mood": 100,
            "hunger": 50,
        }
        await cow.handle(fake_event, action="feed")
        user = await cow.user_manager.get_user_data("user1", "qq")
        assert user["points"] == 90  # 100 - 10
        assert user["cow"]["hunger"] == 80  # 50 + 30
        assert user["cow"]["favor"] == 5
        assert user["cow"]["exp"] == 10
        assert "喂了" in fake_event.message

    async def test_feed_full_blocked(self, cow, fake_event, fresh_user):
        fresh_user["cow"] = {
            "name": "牛",
            "level": 1,
            "exp": 0,
            "favor": 0,
            "health": 100,
            "mood": 100,
            "hunger": 100,
        }
        await cow.handle(fake_event, action="feed")
        assert "吃饱" in fake_event.message

    async def test_play_raises_mood(self, cow, fake_event, fresh_user):
        fresh_user["cow"] = {
            "name": "牛",
            "level": 1,
            "exp": 0,
            "favor": 0,
            "health": 100,
            "mood": 50,
            "hunger": 50,
        }
        await cow.handle(fake_event, action="play")
        user = await cow.user_manager.get_user_data("user1", "qq")
        assert user["points"] == 95  # 100 - 5
        assert user["cow"]["mood"] == 80  # 50 + 30
        assert user["cow"]["favor"] == 8
        assert "玩得很开心" in fake_event.message

    async def test_play_high_mood_blocked(self, cow, fake_event, fresh_user):
        fresh_user["cow"] = {
            "name": "牛",
            "level": 1,
            "exp": 0,
            "favor": 0,
            "health": 100,
            "mood": 100,
            "hunger": 50,
        }
        await cow.handle(fake_event, action="play")
        assert "心情很好" in fake_event.message

    async def test_pet_free_raises_favor(self, cow, fake_event, fresh_user):
        fresh_user["cow"] = {
            "name": "牛",
            "level": 1,
            "exp": 0,
            "favor": 0,
            "health": 100,
            "mood": 100,
            "hunger": 50,
        }
        await cow.handle(fake_event, action="pet")
        user = await cow.user_manager.get_user_data("user1", "qq")
        assert user["points"] == 100  # 免费
        assert user["cow"]["favor"] == 3
        assert user["cow"]["exp"] == 5
        assert "好感度 +3" in fake_event.message

    async def test_actions_without_cow(self, cow, fake_event, fresh_user):
        for action in ("feed", "play", "pet"):
            await cow.handle(fake_event, action=action)
            assert "还没有领养牛牛" in fake_event.message


class TestRenameAndShow:
    async def test_rename(self, cow, fake_event, fresh_user):
        fresh_user["cow"] = {
            "name": "旧名",
            "level": 1,
            "exp": 0,
            "favor": 0,
            "health": 100,
            "mood": 100,
            "hunger": 50,
        }
        await cow.handle(fake_event, action="rename", nickname="新名")
        user = await cow.user_manager.get_user_data("user1", "qq")
        assert user["cow"]["name"] == "新名"
        assert "旧名" in fake_event.message

    async def test_rename_requires_cow_and_name(self, cow, fake_event, fresh_user):
        await cow.handle(fake_event, action="rename", nickname="x")
        assert "还没有领养" in fake_event.message
        fresh_user["cow"] = {
            "name": "牛",
            "level": 1,
            "exp": 0,
            "favor": 0,
            "health": 100,
            "mood": 100,
            "hunger": 50,
        }
        await cow.handle(fake_event, action="rename")
        assert "请输入新的昵称" in fake_event.message

    async def test_show_cow_info(self, cow, fake_event, fresh_user):
        fresh_user["cow"] = {
            "name": "牛",
            "level": 2,
            "exp": 120,
            "favor": 60,
            "health": 100,
            "mood": 100,
            "hunger": 50,
        }
        await cow.handle(fake_event)
        assert "成长牛" in fake_event.message  # Lv2 名称
        assert "120/300" in fake_event.message  # 下一级 exp
        assert "60/150" in fake_event.message

    async def test_show_without_cow(self, cow, fake_event, fresh_user):
        await cow.handle(fake_event)
        assert "还没有领养牛牛" in fake_event.message


class TestLevelUp:
    async def test_level_up_when_thresholds_met(self, cow, fake_event, fresh_user):
        """exp≥100 且 favor≥50 时升到 Lv2。"""
        fresh_user["cow"] = {
            "name": "牛",
            "level": 1,
            "exp": 100,
            "favor": 50,
            "health": 100,
            "mood": 100,
            "hunger": 50,
        }
        await cow.handle(fake_event, action="pet")
        user = await cow.user_manager.get_user_data("user1", "qq")
        assert user["cow"]["level"] == 2
        assert "升级" in fake_event.message

    async def test_level_up_requires_both(self, cow, fake_event, fresh_user):
        """exp 达标但 favor 不足不升级。"""
        fresh_user["cow"] = {
            "name": "牛",
            "level": 1,
            "exp": 100,
            "favor": 10,
            "health": 100,
            "mood": 100,
            "hunger": 50,
        }
        await cow.handle(fake_event, action="pet")
        user = await cow.user_manager.get_user_data("user1", "qq")
        assert user["cow"]["level"] == 1


class TestCowEdgeBranches:
    async def test_rename_without_cow(self, cow, fake_event, fresh_user):
        await cow.handle(fake_event, action="rename", nickname="新名")
        assert "还没有领养牛牛" in fake_event.message

    async def test_play_levels_up(self, cow, fake_event, fresh_user):
        """玩耍 +15exp/+8favor，85+15=100 且 42+8=50 双达标 → Lv2。"""
        fresh_user["cow"] = {
            "name": "小花",
            "level": 1,
            "exp": 85,
            "favor": 42,
            "health": 100,
            "mood": 50,
            "hunger": 50,
        }
        await cow.handle(fake_event, action="play")
        user = await cow.user_manager.get_user_data("user1", "qq")
        assert user["cow"]["level"] == 2
        assert "升级" in fake_event.message

    def test_level_info_max_level_fallback(self, cow):
        """_get_level_info 对未知等级兜底返回最高级。"""
        info = cow._get_level_info(99)
        assert info["level"] == 8
        assert cow._get_next_level(8) is None

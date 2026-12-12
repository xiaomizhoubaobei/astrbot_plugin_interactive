"""UserManager 数据层测试：KV 持久化、积分增减、限频与物品栏。"""

import pytest
from astrbot_plugin_interactive.data.user_manager import UserManager


@pytest.fixture
def um(fake_star):
    return UserManager(fake_star)


class TestUserInit:
    async def test_new_user_initialized(self, um, fake_star):
        """新用户 get_user_data 应初始化并落库默认档案。"""
        user = await um.get_user_data("user1", "qq")
        assert user["points"] == 100
        assert user["free_spin_count"] == 1
        assert user["hint_tokens"] == 0
        assert user["inventory"] == []
        assert "qq:user1" in fake_star.kv

    async def test_existing_user_returned(self, um, fake_star):
        """已存在用户直接返回存储数据，不再初始化。"""
        await um.get_user_data("user1", "qq")
        fake_star.kv["qq:user1"]["points"] = 250
        user = await um.get_user_data("user1", "qq")
        assert user["points"] == 250

    async def test_platform_key_isolation(self, um, fake_star):
        """平台前缀隔离：同 user_id 不同平台不串号。"""
        await um.get_user_data("user1", "qq")
        await um.get_user_data("user1", "web")
        assert "qq:user1" in fake_star.kv
        assert "web:user1" in fake_star.kv
        assert fake_star.kv["qq:user1"] is not fake_star.kv["web:user1"]


class TestPoints:
    async def test_add_points(self, um):
        await um.add_points("user1", "qq", 50)
        user = await um.get_user_data("user1", "qq")
        assert user["points"] == 150

    async def test_add_points_rejects_non_positive(self, um):
        """非正积分拒绝写入：警告后原值不变。"""
        await um.add_points("user1", "qq", 100)
        await um.add_points("user1", "qq", 0)
        await um.add_points("user1", "qq", -5)
        user = await um.get_user_data("user1", "qq")
        assert user["points"] == 200  # 100 初始 + 100 首次入账，拒绝的 0/-5 不入账

    async def test_consume_points_success(self, um):
        ok = await um.consume_points("user1", "qq", 30)
        assert ok is True
        user = await um.get_user_data("user1", "qq")
        assert user["points"] == 70

    async def test_consume_points_insufficient(self, um):
        """积分不足返回 False，不扣分。"""
        ok = await um.consume_points("user1", "qq", 999)
        assert ok is False
        user = await um.get_user_data("user1", "qq")
        assert user["points"] == 100

    async def test_consume_points_rejects_non_positive(self, um):
        ok = await um.consume_points("user1", "qq", 0)
        assert ok is False


class TestCommandLimits:
    async def test_cooldown_blocks_first_call_allowed(self, um, fake_event):
        """last_command_time=0 视为无冷却，首次放行并计数。"""
        allowed = await um.check_command_limits("user1", "qq", fake_event)
        assert allowed is True
        user = await um.get_user_data("user1", "qq")
        assert user["daily_command_count"] == 1

    async def test_cooldown_blocks_rapid_repeat(self, um, fake_event):
        """5000ms 冷却期内重复调用被拦截。"""
        await um.check_command_limits("user1", "qq", fake_event)
        blocked = await um.check_command_limits("user1", "qq", fake_event)
        assert blocked is False
        assert "操作太频繁" in fake_event.message

    async def test_daily_limit_blocks(self, um, fake_event):
        """daily_command_count 达上限（50 次）被拦截。"""
        user = await um.get_user_data("user1", "qq")
        user["daily_command_count"] = 50
        await um.update_user_data("user1", "qq", user)
        blocked = await um.check_command_limits("user1", "qq", fake_event)
        assert blocked is False
        assert "上限" in fake_event.message

    async def test_daily_counter_resets_on_new_day(self, um, fake_event):
        """跨天后 daily_command_count 重置。"""
        from datetime import datetime

        user = await um.get_user_data("user1", "qq")
        user["daily_command_count"] = 50
        user["last_command_date"] = "2000-1-1"
        await um.update_user_data("user1", "qq", user)
        allowed = await um.check_command_limits("user1", "qq", fake_event)
        assert allowed is True
        user = await um.get_user_data("user1", "qq")
        assert user["daily_command_count"] == 1
        assert user["last_command_date"] == datetime.now().strftime("%Y-%m-%d")


class TestInventory:
    async def test_add_new_item(self, um):
        item = {
            "id": "exp_card",
            "name": "经验卡",
            "description": "猜数字+20%",
            "price": 30,
        }
        await um.add_item_to_inventory("user1", "qq", item)
        user = await um.get_user_data("user1", "qq")
        assert user["inventory"][0]["id"] == "exp_card"
        assert user["inventory"][0]["count"] == 1

    async def test_add_existing_item_increments(self, um):
        item = {
            "id": "exp_card",
            "name": "经验卡",
            "description": "猜数字+20%",
            "price": 30,
        }
        await um.add_item_to_inventory("user1", "qq", item)
        await um.add_item_to_inventory("user1", "qq", item)
        user = await um.get_user_data("user1", "qq")
        assert user["inventory"][0]["count"] == 2

    async def test_add_item_cap_999(self, um):
        """物品数量上限 999，防溢出。"""
        item = {"id": "exp_card", "name": "经验卡", "description": "x", "price": 30}
        user = await um.get_user_data("user1", "qq")
        user["inventory"].append(
            {"id": "exp_card", "name": "经验卡", "description": "x", "count": 999}
        )
        await um.update_user_data("user1", "qq", user)
        await um.add_item_to_inventory("user1", "qq", item)
        user = await um.get_user_data("user1", "qq")
        assert user["inventory"][0]["count"] == 999

    async def test_remove_item_decrements(self, um):
        item = {"id": "exp_card", "name": "经验卡", "description": "x", "price": 30}
        await um.add_item_to_inventory("user1", "qq", item)
        await um.add_item_to_inventory("user1", "qq", item)
        ok = await um.remove_item_from_inventory("user1", "qq", "exp_card")
        assert ok is True
        user = await um.get_user_data("user1", "qq")
        assert user["inventory"][0]["count"] == 1

    async def test_remove_item_removes_when_zero(self, um):
        item = {"id": "exp_card", "name": "经验卡", "description": "x", "price": 30}
        await um.add_item_to_inventory("user1", "qq", item)
        ok = await um.remove_item_from_inventory("user1", "qq", "exp_card")
        assert ok is True
        user = await um.get_user_data("user1", "qq")
        assert user["inventory"] == []

    async def test_remove_missing_item(self, um):
        ok = await um.remove_item_from_inventory("user1", "qq", "ghost")
        assert ok is False

    async def test_get_inventory_item_by_id_or_name(self, um):
        item = {"id": "exp_card", "name": "经验卡", "description": "x", "price": 30}
        await um.add_item_to_inventory("user1", "qq", item)
        found = await um.get_inventory_item("user1", "qq", "exp_card")
        assert found is not None
        found = await um.get_inventory_item("user1", "qq", "经验卡")
        assert found is not None
        assert await um.get_inventory_item("user1", "qq", "ghost") is None

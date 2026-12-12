"""商店命令测试：列表/购买（可存储与即时生效）/积分不足/无效操作。"""

import pytest
from astrbot_plugin_interactive.commands.achievements import AchievementManager
from astrbot_plugin_interactive.commands.shop import ShopCommand
from astrbot_plugin_interactive.data.user_manager import UserManager
from astrbot_plugin_interactive.utils.logger_manager import PluginLogger


@pytest.fixture
def shop(fake_star):
    um = UserManager(fake_star)

    return ShopCommand(
        fake_star,
        um,
        AchievementManager(um, PluginLogger("test")),
        PluginLogger("test"),
    )


class TestShopList:
    async def test_shop_list_shows_all_items(self, shop, fake_event):
        await shop.handle(fake_event, action="list")
        from config import DEFAULT_SHOP_ITEMS

        for item in DEFAULT_SHOP_ITEMS:
            assert item["name"] in fake_event.message
            assert str(item["price"]) in fake_event.message


class TestBuy:
    async def test_buy_storable_item_adds_to_inventory(
        self, shop, fake_event, fresh_user
    ):
        fresh_user["points"] = 200
        await shop.handle(fake_event, action="buy", item_id="exp_card")
        user = await shop.user_manager.get_user_data("user1", "qq")
        assert any(i["id"] == "exp_card" for i in user["inventory"])
        assert "物品栏" in fake_event.message

    async def test_buy_effect_item_applies_immediately(
        self, shop, fake_event, fresh_user
    ):
        """双倍卡即时生效：has_double_card 置位。"""
        await shop.handle(fake_event, action="buy", item_id="double_card")
        user = await shop.user_manager.get_user_data("user1", "qq")
        assert user["has_double_card"] is True
        assert user["points"] == 50  # 100 - double_card 价格 50

    async def test_buy_hint_token_increases_count(self, shop, fake_event, fresh_user):
        await shop.handle(fake_event, action="buy", item_id="hint_token")
        user = await shop.user_manager.get_user_data("user1", "qq")
        assert user["hint_tokens"] == 1

    async def test_buy_insufficient_points(self, shop, fake_event, fresh_user):
        fresh_user["points"] = 5
        await shop.handle(fake_event, action="buy", item_id="exp_card")
        user = await shop.user_manager.get_user_data("user1", "qq")
        assert user["points"] == 5
        assert user["inventory"] == []
        assert "积分不足" in fake_event.message

    async def test_buy_missing_item(self, shop, fake_event, fresh_user):
        await shop.handle(fake_event, action="buy", item_id="ghost")
        assert "找不到该商品" in fake_event.message

    async def test_buy_requires_item_id(self, shop, fake_event, fresh_user):
        await shop.handle(fake_event, action="buy")
        assert "请输入要购买的商品ID" in fake_event.message

    async def test_invalid_action(self, shop, fake_event, fresh_user):
        await shop.handle(fake_event, action="hack")
        assert "无效操作" in fake_event.message

    async def test_buy_tracks_total_spent(self, shop, fake_event, fresh_user):
        fresh_user["points"] = 200
        await shop.handle(fake_event, action="buy", item_id="exp_card")
        user = await shop.user_manager.get_user_data("user1", "qq")
        assert user["total_spent"] == 120  # exp_card 价格 120


class TestShopGuardAndEffects:
    async def test_no_session_id(self, shop, fake_event):
        fake_event.session_id = ""
        await shop.handle(fake_event, action="list")
        assert "无法获取用户ID" in fake_event.message

    async def test_requires_action(self, shop, fake_event):
        await shop.handle(fake_event)
        assert "shop list" in fake_event.message

    async def test_buy_lottery_ticket_grants_free_ticket(
        self, shop, fake_event, fresh_user
    ):
        await shop.handle(fake_event, action="buy", item_id="lottery_ticket")
        user = await shop.user_manager.get_user_data("user1", "qq")
        assert user["free_lottery_count"] == 1
        assert "免费抽奖券" in fake_event.message

    async def test_buy_lucky_charm_grants_charm(self, shop, fake_event, fresh_user):
        fresh_user["points"] = 200
        await shop.handle(fake_event, action="buy", item_id="lucky_charm")
        user = await shop.user_manager.get_user_data("user1", "qq")
        assert user["lucky_charm_count"] == 1

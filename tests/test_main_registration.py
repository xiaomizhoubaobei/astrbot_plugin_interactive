"""main.py 命令注册层测试：薄封装方法应转发调用并回包，不写业务逻辑。"""

import pytest

from astrbot_plugin_interactive.main import Main


@pytest.fixture
async def main(fake_star):
    """Main(context=FakeStar)。

    Main 的 KV 本走 AstrBot 全局 sp 存储（PluginKVStoreMixin），
    全局状态会让冷却/计数跨用例串扰；注册层测试只关心转发逻辑，
    把 KV 绑定到用例私有的 FakeStar.kv 隔离干净。
    """
    m = Main(fake_star, {})

    async def _get_kv(key, default=None):
        return fake_star.kv.get(key, default)

    async def _put_kv(key, data):
        fake_star.kv[key] = data

    m.get_kv_data = _get_kv
    m.put_kv_data = _put_kv
    yield m


class TestRegistrationForwarding:
    async def test_guess_forwards_message(self, main, fake_event):
        await main.guess(fake_event, "start")
        assert "游戏开始" in fake_event.message

    async def test_sign_forwards(self, main, fake_event):
        await main.sign(fake_event)
        assert "签到成功" in fake_event.message

    async def test_lottery_forwards(self, main, fake_event):
        import astrbot_plugin_interactive.commands.lottery as lottery_mod

        original = lottery_mod.random.random
        lottery_mod.random.random = lambda: 0.9  # N 档，无额外奖励
        try:
            await main.lottery(fake_event)
        finally:
            lottery_mod.random.random = original
        assert "抽奖结果" in fake_event.message

    async def test_shop_list_forwards(self, main, fake_event):
        await main.shop(fake_event, action="list")
        assert "商店" in fake_event.message

    async def test_use_forwards(self, main, fake_event):
        await main.use_item(fake_event, "ghost_item")
        assert "你没有该物品" in fake_event.message

    async def test_inventory_forwards(self, main, fake_event):
        await main.inventory(fake_event)
        assert "物品栏" in fake_event.message

    async def test_achievements_forwards(self, main, fake_event):
        await main.achievements(fake_event)
        assert "成就系统" in fake_event.message

    async def test_profile_forwards(self, main, fake_event):
        await main.profile(fake_event)
        assert "个人资料" in fake_event.message

    async def test_interactive_help_forwards(self, main, fake_event):
        await main.interactive_help(fake_event)
        assert "互动功能菜单" in fake_event.message

    async def test_cow_forwards(self, main, fake_event):
        await main.cow(fake_event, action="adopt", nickname="小黑")
        assert "领养" in fake_event.message

    async def test_spin_info_forwards(self, main, fake_event):
        await main.spin(fake_event, "info")
        assert "幸运转盘奖品" in fake_event.message


class TestLifecycle:
    async def test_initialize_logs(self, main):
        await main.initialize()
        assert main.logger is not None

    async def test_terminate_logs(self, main):
        main.game_manager.create_guess_game("qq:user1")
        await main.terminate()
        assert main.game_manager.get_game("qq:user1") is not None

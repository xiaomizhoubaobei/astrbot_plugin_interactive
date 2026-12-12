"""日志管理器测试：key=value 结构化字段拼装、各级别透传、UserActionLogger 全家桶。"""

from astrbot_plugin_interactive.utils.logger_manager import (
    PluginLogger,
    UserActionLogger,
)


class TestPluginLoggerFormatting:
    def test_plain_message(self):
        p = PluginLogger("test")
        assert p._format("hello") == "[test] hello"

    def test_kwargs_appended_as_key_value(self):
        p = PluginLogger("test")
        out = p._format("创建新用户", user_id="u1", platform="qq")
        assert out == "[test] 创建新用户 user_id='u1' platform='qq'"

    def test_none_kwargs_omitted(self):
        p = PluginLogger("test")
        out = p._format("积分修正", user_id="u1", platform=None)
        assert "platform=None" not in out
        assert "user_id='u1'" in out

    def test_all_levels_accept_kwargs(self, caplog):
        import logging

        p = PluginLogger("test")
        # astrbot logger 自带级别，需对其单独放开 DEBUG
        caplog.set_level(logging.DEBUG, logger="astrbot")
        p.info("i", user_id="u1")
        p.debug("d", count=2)
        p.warning("w", item="coffee")
        p.error("e")
        messages = [r.getMessage() for r in caplog.records]
        assert messages[0] == "[test] i user_id='u1'"
        assert messages[1] == "[test] d count=2"
        assert messages[2] == "[test] w item='coffee'"
        assert messages[3] == "[test] e"


class TestUserActionLogger:
    def test_every_method_invokes_without_error(self, caplog):
        ul = UserActionLogger(PluginLogger("test"))
        with caplog.at_level("DEBUG"):
            ul.log_sign("u1", "qq", 10)
            ul.log_lottery("u1", "qq", "SSR")
            ul.log_shop_buy("u1", "qq", "双倍卡", 50)
            ul.log_game_start("u1", "qq", "猜数字")
            ul.log_game_end("u1", "qq", "猜数字", 60, True)
            ul.log_item_use("u1", "qq", "提神咖啡")
            ul.log_cow_action("u1", "qq", "喂食")
            ul.log_generic("u1", "qq", "自定义")
            ul.log_transaction("u1", "qq", "earn", 10, 110, reason="game_reward")
            ul.log_transaction("u1", "qq", "spend", 50, 50)
        joined = "\n".join(r.getMessage() for r in caplog.records)
        assert "签到" in joined and "提神咖啡" in joined
        assert "积分收入" in joined and "积分支出" in joined
        assert "game_reward" in joined

    def test_log_transaction_earn_vs_spend(self):
        ul = UserActionLogger(PluginLogger("test"))
        msgs = []

        class Recording(PluginLogger):
            def info(self, message, **kwargs):
                msgs.append(message)

        rec = Recording("test")
        ul = UserActionLogger(rec)
        ul.log_transaction("u1", "qq", "earn", 10, 110)
        ul.log_transaction("u1", "qq", "spend", 30, 70)
        assert "earn 10 -> 余额 110" in msgs[0]
        assert "spend 30 -> 余额 70" in msgs[1]

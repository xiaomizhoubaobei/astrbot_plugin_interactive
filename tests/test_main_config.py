"""main.py 配置合并测试：缺项回填默认、部分配置保留、get_config 路径读取。"""

from astrbot_plugin_interactive.main import Main


def make_main(config=None):
    """绕过 Star 初始化，只测配置合并逻辑。"""
    m = Main.__new__(Main)
    m.config = config if config is not None else {}
    return m


class TestInitConfig:
    def test_empty_config_gets_all_defaults(self):
        m = make_main()
        m._init_config()
        assert m.config["points"]["initial_points"] == 100
        assert m.config["sign"]["base_reward"] == 10
        assert m.config["sign"]["week_bonus"] == 50
        assert m.config["lottery"]["ssr_rate"] == 5.0
        assert m.config["shop"]["exp_card_price"] == 120
        assert m.config["cow_system"]["feed_cost"] == 10

    def test_partial_config_keeps_user_values_and_fills_missing(self):
        """用户配置保留的值不动，缺失的子项回填默认。"""
        m = make_main({"sign": {"base_reward": 20}})
        m._init_config()
        assert m.config["sign"]["base_reward"] == 20  # 用户值保留
        assert m.config["sign"]["consecutive_bonus"] == 2  # 缺项回填
        assert m.config["points"]["initial_points"] == 100  # 整组缺失回填

    def test_custom_points_override_keeps_defaults_elsewhere(self):
        m = make_main({"points": {"initial_points": 500}})
        m._init_config()
        assert m.config["points"]["initial_points"] == 500
        assert m.config["points"]["daily_command_limit"] == 50
        assert m.config["lottery"]["cost"] == 10

    def test_non_dict_config_value_not_mutated(self):
        """用户给整组传非 dict 值时不深合并（防意外覆盖）。"""
        m = make_main({"sign": "oops"})
        m._init_config()
        assert m.config["sign"] == "oops"
        assert m.config["points"]["initial_points"] == 100


class TestGetConfig:
    def test_get_config_reads_nested_paths(self):
        m = make_main()
        m._init_config()
        assert m.get_config("points", "initial_points") == 100
        assert m.get_config("sign", "week_bonus") == 50
        assert m.get_config("lottery", "r_reward") == 10

    def test_get_config_missing_returns_none(self):
        m = make_main()
        m._init_config()
        assert m.get_config("ghost", "key") is None
        assert m.get_config("points", "ghost") is None

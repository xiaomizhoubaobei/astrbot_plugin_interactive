"""pytest 共享夹具：单测基建。

设计要点（2026-12 起改为真实 AstrBot 单测，废弃打桩）：
- CNB 开发容器会把上游 AstrBot 的 ``astrbot/`` 包复制到仓库根，
  pytest 直接跑真实 AstrBot（真实 Star/Event/AstrMessageEvent 等
  API 对象可用），不再依赖 ``pip install -e AstrBot`` 预装。
- 本地/CI 都没有 astrbot 包时：``_ensure_astrbot`` 自动克隆上游
  AstrBot 到 ``~/.cache/astrbot-dev`` 并 ``pip install -e``（与
  .cnb.yml PR 门禁同口径），装好后照常跑真实单测；克隆目录缓存复用，
  仅首次付出网络成本。装不上则以清晰信息退出，不静默跳过。
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _ensure_astrbot() -> None:
    """astrbot 包缺失时自动克隆上游 AstrBot 并 pip install -e。

    与 .cnb.yml PR 门禁同口径（pip install -e /tmp/AstrBot）；
    克隆目录 ``~/.cache/astrbot-dev`` 缓存复用，仅首次付网络成本。
    安装后 astrbot 仍不可导入则以清晰信息退出（returncode=1），
    不静默跳过测试制造假绿。
    """
    try:
        import astrbot

        return
    except ImportError:
        pass

    cache = Path.home() / ".cache" / "astrbot-dev"
    src = cache / "AstrBot"
    try:
        if not src.is_dir():
            cache.mkdir(parents=True, exist_ok=True)
            print(f"[conftest] astrbot 缺失，克隆上游 AstrBot 至 {src} …")
            subprocess.run(
                [
                    "git",
                    "clone",
                    "--depth",
                    "1",
                    "https://github.com/AstrBotDevs/AstrBot.git",
                    str(src),
                ],
                check=True,
            )
        print(f"[conftest] pip install -e {src} …")
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q", "-e", str(src)],
            check=True,
        )
        # editable 安装的 .pth finder 在解释器启动时加载，进程内
        # pip install 写的新 finder 不会生效，故直接把克隆目录插进
        # sys.path——不依赖 .pth 机制，本进程内立即可 import。
        if str(src) not in sys.path:
            sys.path.insert(0, str(src))
        import astrbot  # noqa: F401
    except Exception as e:  # 克隆/安装/导入任一环失败
        pytest.exit(
            f"[conftest] astrbot 自动安装失败：{type(e).__name__}: {e}\n"
            "可手动执行：git clone --depth 1 "
            "https://github.com/AstrBotDevs/AstrBot.git ~/.cache/astrbot-dev/AstrBot"
            " && pip install -e ~/.cache/astrbot-dev/AstrBot",
            returncode=1,
        )


_ensure_astrbot()

# 插件源码使用相对导入（``from ..utils...``）——运行时整个目录是
# astrbot_plugin_interactive 包。测试环境没有 AstrBot 的插件加载器，
# 在此注册合成包视图，让 ``astrbot_plugin_interactive.*`` 可导入，
# 相对导入随之成立。
_PLUGIN_PACKAGE = "astrbot_plugin_interactive"
if _PLUGIN_PACKAGE not in sys.modules:
    _pkg = ModuleType(_PLUGIN_PACKAGE)
    _pkg.__path__ = [str(ROOT)]
    sys.modules[_PLUGIN_PACKAGE] = _pkg


class FakeEvent:
    """伪造 AstrMessageEvent：记录 set_result 结果，提供身份方法。"""

    def __init__(self, user_id: str = "user1", platform: str = "qq"):
        self.session_id = "session-1"
        self._user_id = user_id
        self._platform = platform
        self.result = None

    def get_sender_id(self) -> str:
        return self._user_id

    def get_platform_id(self) -> str:
        return self._platform

    def set_result(self, result) -> None:
        self.result = result

    @property
    def message(self) -> str:
        """set_result 写入的是 MessageEventResult。

        MessageEventResult.message 是 builder 方法（返回 self），真正的
        文本在 chain 里的 Plain 组件，按顺序拼接即回包全文。
        """
        if self.result is None:
            return ""
        # Plain 懒导入：断言回包文本才需要它，
        # 避免无 astrbot 环境下 FakeStar/FakeEvent 内存模式不可用。
        from astrbot.core.message.components import Plain

        return "".join(
            comp.text for comp in self.result.chain if isinstance(comp, Plain)
        )


class FakeStar:
    """伪造 Star 实例：KV 存储走内存 dict；同时充当 Context。

    源码以 ``self.star.context.send_message(...)`` 触发动画（AstrBot 中
    Star.context 即构造时传入的 Context），故 FakeStar 自身需暴露
    async send_message，``.context`` 属性返回自身。
    """

    def __init__(self):
        self.kv: dict[str, dict] = {}

    async def get_kv_data(self, key: str, default=None):
        return self.kv.get(key, default)

    async def put_kv_data(self, key: str, data) -> None:
        self.kv[key] = data

    async def send_message(self, event, text):
        """动画 no-op；源码直接 await 返回值，必须可 await。"""
        return

    @property
    def context(self):
        return self


@pytest.fixture
def fake_star() -> FakeStar:
    return FakeStar()


@pytest.fixture
def fake_event() -> FakeEvent:
    return FakeEvent()


@pytest.fixture
async def fresh_user(fake_star):
    """预置一个新用户档案（跳过 UserManager 初始化分支），返回 user dict。"""
    from astrbot_plugin_interactive.data.user_manager import UserManager

    um = UserManager(fake_star)
    user = {
        "id": "user1",
        "platform": "qq",
        "points": 100,
        "last_sign": "",
        "consecutive_days": 0,
        "total_sign_days": 0,
        "games_played": 0,
        "games_won": 0,
        "achievements": [],
        "has_double_card": False,
        "free_lottery_count": 0,
        "free_spin_count": 1,
        "hint_tokens": 0,
        "lucky_charm_count": 0,
        "last_command_time": 0,
        "daily_command_count": 0,
        "last_command_date": "",
        "total_spent": 0,
        "ssr_count": 0,
        "inventory": [],
    }
    await um.update_user_data("user1", "qq", user)
    return user

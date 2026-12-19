# REVIEW.md

本仓库为 AstrBot 插件 `astrbot_plugin_interactive`（群内小游戏与积分经济系统）。
评审围绕本仓库特有约定展开；通用正确性、安全性问题按常规标准处理。

## What matters in this repository

评审人员必须保留的业务约定：

- **命令注册四步走**：新增命令 = `commands/xxx.py` 新 Command 类 → `commands/__init__.py` 导出 → `Main.__init__` 实例化 → `main.py` 薄封装方法注册（`@command`）。注册方法内只取 sender_id 记日志，**禁止写业务逻辑**；业务逻辑全部在 `commands/` 内。
- **配置双写**：新增配置项必须 `_conf_schema.json`（后台声明）与 `main.py _init_config` defaults 两处同步修改，缺一即不一致。
- **游戏数值常量化**：商品/奖品池/牛牛规则/成就等数值走 `config/` 常量模块，Command 内散落硬编码数值视为缺陷。
- **用户数据键带平台前缀**：`f"{platform}:{user_id}"`，防跨平台串号；长期数据只走 UserManager 的 KV 持久化，局内状态（猜数字目标数/尝试次数）只在内存，不落 KV。
- **冷却前置不可绕过**：命令入口先过 UserManager 的 `command_cooldown` / `daily_command_limit` 检查，再进业务逻辑；任何绕过冷却的路径（新入口、直调 handle）都视为缺陷。
- **修改 AstrBot API 契约前先查上游源码**：涉及 `event.set_result` / `MessageEventResult` / `register_command` / `Star` / `get_kv_data` 的改动，以工作区 `AstrBot/` 上游源码契约为唯一事实（`astrbot/core/platform/astr_message_event.py`、`astrbot/core/message/message_event_result.py`、`astrbot/api/all.py`）。
- **docs/ 多 roadmap**：`docs/` 子系统文档多为 FEATURE_ROADMAP.md 迭代规划，**不是实现现状**；不得以文档描述推断代码缺失，也不得把 roadmap 内容当已有功能要求测试。
- **无第三方运行时依赖**：业务逻辑无状态、不调外部 API；任何新引入的运行时第三方依赖都需专门说明理由。
- **提交规范**：中文 Angular 格式（`type(scope): subject`），GPG 签名；CNB 推送禁止直推主分支，需 GitHub 镜像同内容 PR 双建。

## Severity calibration

- **Critical**：积分经济漏洞（负积分、积分凭空增减、可重复领取的签到/抽奖/转盘）、冷却或限频被绕过、跨平台用户数据串号、新用户档案初始化缺失导致的经济侧绕过、AstrBot API 用法与上游契约不符导致的运行时崩溃。
- **Warning**：入参校验缺失（无效数字、越界购物、库存不足仍扣分）、未测试的边界分支、配置双写不同步、数值硬编码、文档与实现漂移被当成事实引用。
- **不标记**：ruff / ruff-format 已强制的格式差异、注释与 docstring 风格分歧、`docs/` roadmap 文档自身的滞后（它本来就不是现状记录）、help 帮助文本的措辞打磨。

## Verification expectations

- 改动业务逻辑必须跑通单测：`pytest`（`conftest.py` 提供 FakeStar/FakeEvent，本地无 AstrBot 时以内存 dict 模拟 KV，数据层行为真实）；CI 侧另有 ruff 门禁。
- 新命令 / 新业务规则需补测试，且断言**可观察结果**：回包全文（`fake_event.message`，即 `MessageEventResult` chain 中 Plain 组件按序拼接）与用户数据字段（积分、计数、库存），与既有测试风格一致。
- 涉及冷却/限频/每日重置的改动需覆盖边界：同日重复触发、跨日重置、冷却中触发。
- 涉及 AstrBot API 的改动需确认真实对象可用（CI 开发容器会复制上游 `astrbot/` 包到仓库根）。

## Security and performance notes

- KV 数据为用户长期档案（积分、成就、库存）：写入必须走 UserManager，禁止绕过它直接操作 `star.get_kv_data`/`put_kv_data`。
- 抽奖/转盘等概率流程需保证随机源与权重配置一致，奖品池权重总和与概率计算不得脱节。
- 牛牛养成等累积型玩法需检查数值溢出与上限钳制；积分计算链路（奖励 − 消耗）警惕整数下溢。
- 插件加载即注册全部命令，勿在模块导入期做副作用（如读文件、发消息）。

## Review summary and comment style

- 摘要按 Critical / Warning / Nit 分组，每条给文件与行号；先结论后理由。
- 行内评论用中文（与本仓库团队语言一致），一句话指出问题 + 建议方向，不重写整段代码。
- 评审结论给出明确可执行项：改哪、怎么验证（命令或测试名）。

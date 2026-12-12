# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目速览

AstrBot 插件 `astrbot_plugin_interactive`：群内小游戏与积分经济插件，涵盖猜数字、每日签到、抽奖、积分商店、物品栏、成就系统、牛牛养成、幸运转盘等，玩法由统一积分（points）串联。无第三方依赖（无状态游戏逻辑，无外部 API 调用）。

> 详细的项目约定（提交规范、GPG 签名、编码规范、CNB 流水线、记忆库、业务逻辑指导等）见仓库根目录 **`AGENTS.md`**，那是权威规范来源，本文件不重复其全文；项目上下文细节见 AGENTS.md §10。

## 常用命令

```bash
# 无第三方依赖跳过安装；把插件目录放进 AstrBot 的 data/plugins/astrbot_plugin_interactive/ 即可运行

# GPG 签名环境初始化（commit 前必须执行一次，AGENTS.md 1.5 强制要求）
bash install_gpg_keys.sh
git commit -S -- <files>
git log --show-signature   # 确认签名落在个人密钥上
```

本项目无 `tests/`、无 `.pre-commit-config.yaml`、无 CI 本地 lint 钩子；提交规范以 AGENTS.md §1 为准（社区 CI 侧由 `.github/workflows/` 覆盖，仅作用于 GitHub 镜像仓库）。

## 架构与数据流

```
用户消息 "/guess start" 或 "/sign" 等
  └─ main.py: Main(Star)
       ├─ @command("xxx")（register_command）注册薄封装方法（get_sender_id + 日志）
       └─ 委托 commands/xxx.py XxxCommand.handle(event, ...)
            ├─ UserManager   # star.get_kv_data/set_kv_data，键 f"{platform}:{user_id}"
            │                # 新用户档案初始化、冷却/限频前置、积分增减
            ├─ GameManager   # 内存 dict 局内状态（猜数字 target_number/attempts，重启即丢）
            └─ event.set_result(MessageEventResult().message(...)) 统一友好回包
```

关键文件：

| 文件 | 职责 |
| --- | --- |
| `main.py` | `Main(Star)`：命令注册薄封装（`@command`）、`_init_config` 配置合并（`_conf_schema.json` 同构默认值）、`get_config(*keys)` 统一读取入口 |
| `commands/` | 11 个 Command 类（guess/sign/lottery/shop/use/inventory/achievements/profile/help/cow/spin），真实业务逻辑全部在此 |
| `data/` | `UserManager`（KV 持久化用户档案 + 冷却检查）、`GameManager`（内存局内状态）、`AchievementManager`（成就判定） |
| `config/` | 静态游戏数值常量模块（shop_items / lottery_items / cow_config / spin_config / achievements） |
| `_conf_schema.json` | AstrBot 后台可编辑配置的唯一声明源 |

> 细节（目录结构、命令全集、CI/CD 要点、业务约定）见 AGENTS.md §10 与 §5。

## 修改时的注意点

- **新增命令四步走**：`commands/xxx.py` 新 Command 类 → `commands/__init__.py` 导出 → `Main.__init__` 实例化 → `main.py` 注册薄封装方法（`@command`，命令名与方法名可不同）；注册方法里只取 sender_id 记日志，**禁止写业务逻辑**；同步更新 `commands/help.py` 帮助文本与 README。
- **配置双写**：新增配置项必须 `_conf_schema.json`（后台声明）与 `main.py _init_config` defaults（代码默认值）两处同步修改；游戏数值（商品/奖品池/牛牛规则）走 `config/` 常量模块，不要在 Command 里散落硬编码。
- **用户数据键带平台前缀**：`f"{platform}:{user_id}"`，防跨平台串号；局内状态只在内存，不要把长期数据写进 GameManager。
- **冷却前置不可绕过**：命令入口先过 UserManager 的 `command_cooldown` / `daily_command_limit` 检查再进业务逻辑。
- **改源码前先查 AstrBot 上游源码（强制）**：涉及 `event.set_result` / `MessageEventResult` / `command`（register_command）/ `Star` / `get_kv_data` 等 AstrBot API 修改，动手前先查上游源码（`AstrBot/` 目录已在本工作区，重点 `astrbot/core/platform/astr_message_event.py`、`astrbot/core/message/message_event_result.py`、`astrbot/api/all.py` 对外导出清单），以源码契约为唯一事实（AGENTS.md §3.6）。注意 AstrBot 4.x 起旧路径 `astrbot.api.star` / `astrbot.api.event.filter` 已移除，导入一律走 `astrbot.core.star` / `astrbot.core.star.register`（`astrbot.api.event` 兼容层仍导出 `AstrMessageEvent` / `MessageEventResult`）。
- **文档 vs 实现**：`docs/` 下 30+ 子系统文档多为 FEATURE_ROADMAP.md 迭代规划，**不可当现状**——动手前先确认该文档对应功能是否已实现。
- **提交必须是中文**（Angular 格式 `type(scope): subject`，AGENTS.md §1）；`docs`/`chore` 等提交同样走签名流程。
- **CNB 推送约束**：禁止直接 push 主分支，走 PR。`.cnb.yml` 的 `main: push` 事件是 git-sync 镜像同步；由于存在这个同步 stage，按 AGENTS.md §3.5 **必须在 GitHub 镜像仓库创建完全一致的 PR**（同名、同分支、同内容），双侧 PR 一次建齐，不建 GitHub PR 则双端不同步。
- **两侧 CI 别混淆**：`.cnb.yml` 是 CNB 云端流水线（dev 工作区 + push 镜像同步）；`.github/workflows/`（trufflehog、CodeQL 等）仅作用于 GitHub 镜像仓库，排查流水线问题时先确认改的是哪一侧。
- **版本与存证**：CNB 侧不打 git tag，tag 只在 GitHub 镜像（DEPOSIT.md 以镜像 tag 为真源）；发版时按 DEPOSIT.md 流程另存证，版本记录进 CHANGELOG.md（Keep a Changelog + 语义化版本）。

## 任务收尾记忆纪律（每次任务必做）

**每次任务收尾时，自动判断本轮是否产出「跨会话仍成立」的记忆，需要则写入记忆库**（AGENTS.md §9.2 的收尾启发式；本地环境即 OpenViking 记忆库，经 `mcp__openviking__write`/`search` 读写）：

> **记忆库唯一通道为 OpenViking**（`mcp__openviking__write` 写入、`search`/`read` 检索），**禁止**将记忆写入本地 memory 文件（如 `/root/.claude/projects/*/memory/` 下的任何路径）——那边无人读取，写了等于丢失。

- **要存**：跨会话成立的踩坑结论、调试路径。平台约定、用户长期偏好、可复用手法。
- **不存**：逐次流水、命令日志、本次 PR 上下文、只在本仓库成立的临时信息（放 `meta_data`）。
- **已有归属不重复**：AGENTS.md / git 提交 / `.cnb.yml` 已记录的内容/skills 的仓库文档已覆盖的，不进记忆库。
- **每次只补新增的判断**：上轮刚判过的结论不重复判；收尾时简单汇报「本轮新增 / 未新增（判断依据一句）」，用户可否决。

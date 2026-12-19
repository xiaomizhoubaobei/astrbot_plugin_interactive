# `astrbot_plugin_interactive` 迭代计划表

## 1. 计划目标

本计划针对项目当前的配置、数据、积分经济、命令限频、转盘、物品、测试和 CI/CD 问题制定分阶段修复路线。

总体目标：

1. 先恢复 CI 和基础质量门禁；
2. 再统一配置和用户数据模型；
3. 然后修复积分经济的限频、原子性和并发问题；
4. 最后收敛转盘、物品、成就及文档；
5. 每个迭代都有明确的验收条件和测试边界。

## 2. 当前基线

| 项目 | 当前状态 | 说明 |
|---|---|---|
| 插件入口 | 已具备 | `main.py` 使用 `Main(Star)` 注册命令 |
| 命令模块 | 已具备 | 11 个命令模块，业务已从入口层拆出 |
| KV 持久化 | 已具备 | `UserManager` 使用 `platform:user_id` 隔离用户 |
| 局内状态 | 已具备 | `GameManager` 以内存字典保存猜数字状态 |
| 配置 Schema | 已具备但未闭环 | `_conf_schema.json` 和 `main.py` 有配置，业务大量使用硬编码 |
| 测试基础 | 已具备 | 14 个测试文件，约 127 个测试函数 |
| CI | 不完整 | `requirements.txt` 已存在但为空，CNB PR 未直接执行 pytest，流水线仍需统一依赖校验 |
| 经济系统 | 高风险 | 限频、并发、写入顺序和奖励消费存在问题 |
| 文档 | 有漂移 | README、路线图、元数据和实际代码不完全一致 |

## 3. 迭代总览

| 迭代 | 主题 | 优先级 | 主要目标 | 预计产出 |
|---|---|---:|---|---|
| Iteration 0 | CI 与基线恢复 | P0 | 让质量检查能够稳定启动 | 依赖清单、基础门禁、可复现测试入口 |
| Iteration 1 | 配置与数据模型统一 | P0 | 消除配置失效和旧数据崩溃 | 配置访问层、用户模型、数据迁移 |
| Iteration 2 | 积分经济与限频治理 | P0 | 防止重复消费、绕过限制和并发丢写 | 经济服务、用户锁、统一限频 |
| Iteration 3 | 转盘与物品系统修复 | P0 | 修复转盘断链和经验卡错误 | 统一奖励模型、效果状态、转盘历史 |
| Iteration 4 | 命令体验与成就系统 | P1 | 保证业务回复完整、日志正确、类型清晰 | 回复组合、日志重构、类型补全 |
| Iteration 5 | 文档、测试与发布收口 | P1 | 使代码、测试、文档和流水线一致 | 文档同步、CI 门禁、发布检查 |

---

## 4. Iteration 0：CI 与基线恢复

### 4.1 目标

先解决流水线无法安装依赖、无法稳定运行测试的问题。此迭代不改变游戏业务规则。

### 4.2 任务表

| ID | 优先级 | 问题 | 修改内容 | 涉及文件 | 验收条件 |
|---|---:|---|---|---|---|
| I0-01 | P0 | 运行时依赖策略未显式校验 | 确认 `requirements.txt` 存在，并明确空文件或实际运行时依赖与开发依赖的边界 | `requirements.txt`、`.cnb.yml`、`.github/workflows/coverage.yml` | 干净环境可以安装依赖，依赖策略与 CI 行为一致 |
| I0-02 | P0 | CNB PR 流程没有直接执行 pytest | 在 PR 门禁中增加定向测试和完整测试命令 | `.cnb.yml` | Python 代码 PR 必须运行测试 |
| I0-03 | P1 | 测试 FakeStar 返回可变对象，可能掩盖 KV 覆盖问题 | FakeStar 改为复制后返回、复制后写入，模拟序列化边界 | `conftest.py` | 商店写入顺序问题能够被测试复现 |
| I0-04 | P1 | 安全扫描结果不阻断合并 | 区分报告型扫描和阻断型扫描，至少对高危 Bandit 问题阻断 | `.github/workflows/security-scan.yml` | 高危安全问题有明确失败状态 |
| I0-05 | P1 | 测试入口和覆盖率口径分散 | 固定统一的 pytest、coverage、junit 输出命令 | `pytest.ini`、`tests/run_coverage.py`、CI 配置 | 本地与 CI 使用同一测试入口 |

### 4.3 具体开发任务

| ID | 开发任务 | 实施步骤 | 交付物 |
|---|---|---|---|
| D0-01 | 验证运行时依赖入口 | 检查 `requirements.txt`、`requirements-dev.txt` 与 CI 安装命令；确认运行时依赖与开发依赖边界 | 可验证的依赖策略 |
| D0-02 | 统一 CI 安装与测试命令 | 抽取重复 shell 逻辑；在 CNB PR 阶段安装 AstrBot、安装插件依赖并运行 pytest | CNB PR 流程 |
| D0-03 | 修复 FakeStar 存储语义 | `get_kv_data()` 返回深拷贝，`put_kv_data()` 保存深拷贝，避免测试依赖对象引用 | 真实 KV 边界测试夹具 |
| D0-04 | 建立基础测试命令 | 固定 `python -m pytest`、覆盖率和 JUnit 输出入口 | 本地 / CI 一致的测试入口 |
| D0-05 | 调整安全扫描策略 | 把报告型扫描和阻断型扫描分开，高危 Bandit 结果返回非零状态 | 安全门禁规则 |

### 4.4 测试用例

| 用例 ID | 场景 | 测试步骤 | 关键断言 |
|---|---|---|---|
| T0-01 | 干净环境安装 | 在无缓存环境执行依赖安装命令 | `requirements.txt` 存在且可安装；AstrBot 可导入 |
| T0-02 | 全量测试入口 | 执行 `python -m pytest -q` | 测试成功收集并执行；失败返回非零 |
| T0-03 | KV 隔离语义 | 获取档案后修改返回对象，不调用写入 | FakeStar 中的原档案不改变 |
| T0-04 | 写入后持久化 | 修改档案并调用 `put_kv_data()` | 再次读取能得到修改值，且返回新对象 |
| T0-05 | 存储商品回归 | 购买咖啡或经验卡 | 积分扣减一次，物品库存保留一次 |
| T0-06 | YAML / Schema 基础校验 | 解析 `.cnb.yml`、工作流 YAML 和 `_conf_schema.json` | 文件可解析，关键路径存在 |

### 4.5 退出标准

- `pip install -r requirements.txt` 成功；
- `pytest` 能在干净环境中启动；
- CNB PR 和 GitHub coverage 都能进入测试阶段；
- FakeStar 不再依赖共享可变引用才能通过测试。

---

## 5. Iteration 1：配置与数据模型统一

### 5.1 目标

解决 `_conf_schema.json`、`Main._init_config()` 和实际业务硬编码三者不一致的问题，同时保证老用户数据升级后不会崩溃。

### 5.2 任务表

| ID | 优先级 | 问题 | 修改内容 | 涉及文件 | 验收条件 |
|---|---:|---|---|---|---|
| I1-01 | P0 | 后台配置修改不影响业务 | 增加统一配置访问层，所有 Command 和 Manager 通过该层读取运行时配置 | `main.py`、`data/`、`commands/` | 修改后台配置后，实际奖励、价格、限制发生对应变化 |
| I1-02 | P0 | 初始积分、每日限制、冷却时间硬编码 | 将 `100`、`50`、`5000ms` 改为配置读取 | `data/user_manager.py` | 配置值与提示文本均一致 |
| I1-03 | P0 | 签到奖励硬编码 | 使用 `sign` 配置中的基础奖励、连续奖励上限和周奖励 | `commands/sign.py` | 修改签到配置后数学结果变化 |
| I1-04 | P0 | 抽奖配置未生效 | 使用抽奖成本、概率、奖励和幸运护符加成配置 | `commands/lottery.py` | 自定义概率总和校验，奖励结果与配置一致 |
| I1-05 | P0 | 猜数字配置未生效 | 使用最大范围、基础奖励、时间奖励系数和尝试惩罚 | `commands/guess.py`、`data/game_manager.py` | 非 100 的最大范围能够完整工作 |
| I1-06 | P1 | 牛牛和商店配置未接入 | 使用 `cow_system` 和 `shop` 配置，移除重复价格常量 | `commands/cow.py`、`commands/shop.py`、`config/shop_items.py` | 后台价格和牛牛数值可实际修改 |
| I1-07 | P0 | 用户档案无类型模型 | 增加 `TypedDict` 或 `dataclass`，明确用户、背包和效果字段 | `data/models.py` 或 `data/user_manager.py` | 公共数据函数拥有明确类型 |
| I1-08 | P0 | 旧用户缺字段会触发 `KeyError` | 增加默认字段补全和版本化迁移函数 | `data/user_manager.py` | 旧档案缺少新字段时可正常使用全部命令 |
| I1-09 | P1 | `Main.get_config()` 返回类型错误 | 将 `-> any` 改为正确的类型注解，并补充 `keys` 类型 | `main.py` | Ruff / mypy 通过，公共方法类型明确 |
| I1-10 | P1 | 元数据缺少 AstrBot 兼容范围 | 补充 `astrbot_version` 或项目实际支持范围 | `metadata.yaml` | 安装时可以识别兼容版本 |

### 5.3 推荐用户数据结构

```python
{
    "schema_version": 2,
    "points": 100,
    "sign": {
        "last_date": "",
        "consecutive_days": 0,
        "total_days": 0
    },
    "games": {
        "played": 0,
        "won": 0
    },
    "spin": {
        "total_spins": 0,
        "free_spin_count": 1,
        "history": []
    },
    "active_effects": {},
    "achievements": [],
    "inventory": []
}
```

### 5.4 具体开发任务

| ID | 开发任务 | 实施步骤 | 交付物 |
|---|---|---|---|
| D1-01 | 建立用户数据类型 | 新增用户、背包、牛牛、转盘和效果的 `TypedDict` 或 dataclass | `data/models.py` 或等价模块 |
| D1-02 | 建立配置访问层 | 封装 `get_config()`，定义默认值、类型转换和缺失值回退 | 配置访问服务 |
| D1-03 | 实现数据迁移 | 增加 `schema_version`；按版本补齐字段；迁移旧的顶层转盘字段 | `migrate_user_data()` |
| D1-04 | 改造 UserManager | 新用户初始化、旧用户读取和更新全部经过模型 / 迁移层 | 稳定的数据读写入口 |
| D1-05 | 改造业务命令 | 依次替换积分、签到、抽奖、猜数字、牛牛和商店中的硬编码 | 配置真正影响运行时行为 |
| D1-06 | 补全元数据 | 增加 AstrBot 兼容版本和必要展示字段 | 可校验的 `metadata.yaml` |

### 5.5 测试用例

| 用例 ID | 场景 | 测试步骤 | 关键断言 |
|---|---|---|---|
| T1-01 | 默认配置 | 使用空配置初始化 `Main` | 所有默认值存在且类型正确 |
| T1-02 | 配置覆盖 | 设置自定义初始积分、冷却、每日限制 | 新用户和限频提示使用自定义值 |
| T1-03 | 签到配置 | 修改基础奖励、连续奖励和周奖励 | 签到积分按配置计算 |
| T1-04 | 抽奖配置 | 修改成本、概率和奖励；固定随机数 | 消耗、奖级和积分符合配置 |
| T1-05 | 猜数字范围 | 将最大数字改为非 100 的值 | 开局、输入校验、提示范围和胜利结算一致 |
| T1-06 | 旧档案迁移 | 写入缺少新字段的旧用户数据后读取 | 自动补齐字段，不抛 `KeyError`，原数据保留 |
| T1-07 | 重复迁移 | 对同一档案连续执行两次迁移 | 结果幂等，不重复发奖励或重置统计 |
| T1-08 | 非法配置 | 传入负价格、概率总和不为 1 或错误类型 | 明确拒绝或回退默认值，不产生负积分 |

### 5.6 退出标准

- `_conf_schema.json` 中的每个业务配置都有实际读取点；
- 新用户和旧用户都能生成完整的规范档案；
- 数据字段有类型定义；
- 配置相关测试覆盖默认值、覆盖值和缺失值。

---

## 6. Iteration 2：积分经济与限频治理

### 6.1 目标

解决积分、库存和次数操作的绕过、丢写和并发问题。此迭代是整个项目最重要的稳定性迭代。

### 6.2 任务表

| ID | 优先级 | 问题 | 修改内容 | 涉及文件 | 验收条件 |
|---|---:|---|---|---|---|
| I2-01 | P0 | 只有部分命令执行限频 | 统一封装有副作用命令的前置检查 | `data/user_manager.py`、`commands/*.py` | 所有写操作都经过限频；只读操作不强制消耗次数 |
| I2-02 | P0 | 猜数字 hint / giveup / 猜测绕过限频 | 明确游戏动作是否计数，并在入口统一检查 | `commands/guess.py` | 快速连续操作得到统一冷却提示 |
| I2-03 | P0 | 商店购买绕过限频 | 购买前执行限频检查 | `commands/shop.py` | 连续购买遵守冷却和每日限制 |
| I2-04 | P0 | 牛牛互动绕过限频 | 领养、喂食、玩耍、抚摸、改名统一治理 | `commands/cow.py` | 所有会改变档案的操作都受控 |
| I2-05 | P0 | 转盘绕过限频 | 抽奖前执行限频、免费次数和付费次数检查 | `commands/spin.py` | 转盘无法通过快速请求绕过限制 |
| I2-06 | P0 | 经济操作读改写非原子 | 增加统一用户变更方法，集中处理积分、库存和次数 | `data/user_manager.py` 或 `data/economy.py` | 业务命令不再自行散落修改积分 |
| I2-07 | P0 | 并发请求导致重复奖励或丢失扣款 | 增加按用户维度的 `asyncio.Lock`；明确多实例部署限制 | `data/locks.py`、`data/economy.py` | 并发购买、抽奖、签到测试结果稳定 |
| I2-08 | P0 | 商店可存储物品可能被旧快照覆盖 | 一次读取、一次修改、一次写回；不再嵌套读取写入 | `commands/shop.py`、`data/user_manager.py` | 购买咖啡和经验卡后物品始终存在 |
| I2-09 | P1 | 多处直接修改 `points` | 统一使用 `add_points()`、`consume_points()` 或事务式方法 | `commands/sign.py`、`lottery.py`、`shop.py`、`cow.py`、`spin.py` | 所有积分流水都有统一记录 |
| I2-10 | P1 | 经济边界测试不足 | 增加余额不足、并发、重复消费、每日上限和跨日测试 | `tests/` | 关键经济边界均有可观察断言 |

### 6.3 需要统一的经济操作

```text
用户限频
  ↓
读取并锁定用户
  ↓
校验余额 / 次数 / 库存
  ↓
执行积分与物品变更
  ↓
写入完整用户档案
  ↓
记录流水
  ↓
生成回复
```

### 6.4 具体开发任务

| ID | 开发任务 | 实施步骤 | 交付物 |
|---|---|---|---|
| D2-01 | 定义副作用命令策略 | 标注只读命令和写命令；统一确定哪些操作消耗每日次数 | 命令策略表 / 常量 |
| D2-02 | 实现用户变更 API | 提供校验、修改、持久化和流水记录的一体化方法 | `mutate_user()` 或经济服务 |
| D2-03 | 实现按用户锁 | 按 `platform:user_id` 建立锁注册表，处理异常释放和清理 | `data/locks.py` |
| D2-04 | 接入所有写命令 | 猜数字动作、商店购买、牛牛互动、转盘、签到和物品使用统一走守卫 | 统一限频入口 |
| D2-05 | 收敛积分修改 | 删除命令层直接修改 `user["points"]` 的路径，统一使用经济服务 | 积分变更审计清单 |
| D2-06 | 修复商店写回顺序 | 单次读取、单次修改、单次写回；库存与积分在同一变更中提交 | 商店事务式购买 |
| D2-07 | 明确多实例边界 | 文档说明进程锁只保证单进程；如需多实例，设计存储层原子更新 | 部署约束说明 |

### 6.5 测试用例

| 用例 ID | 场景 | 测试步骤 | 关键断言 |
|---|---|---|---|
| T2-01 | 冷却边界 | 第一次执行写命令，立即执行第二次 | 第二次被拒绝；积分、库存和次数不变 |
| T2-02 | 每日上限边界 | 将次数置为 `limit - 1`、`limit`，分别执行命令 | 前者成功一次，后者被拒绝 |
| T2-03 | 跨日重置 | 将 `last_command_date` 设为昨天后执行命令 | 次数归零后再计数，日期更新为今天 |
| T2-04 | 只读命令 | 在冷却期间查看 profile、inventory 或 shop list | 不修改积分、每日次数和冷却时间 |
| T2-05 | 猜数字动作限频 | 连续执行 start、hint、猜测和 giveup | 每个纳入策略的写操作都遵守限制 |
| T2-06 | 余额不足 | 余额低于购买、抽奖、转盘或牛牛成本 | 操作失败，积分和库存保持原值 |
| T2-07 | 免费券单次消费 | 并发或重复使用一张免费券 | 只成功消费一次 |
| T2-08 | 并发购买 | 同一用户并发购买多个高价商品 | 结果串行一致，不出现负积分或超额扣款 |
| T2-09 | 并发签到 / 抽奖 | 同一用户同时触发两次有奖励命令 | 不重复发放签到奖励或抽奖券 |
| T2-10 | 存储商品持久化 | 购买咖啡、经验卡后重新读取用户 | 商品存在、积分只扣一次、总消费正确 |
| T2-11 | 积分不变量 | 执行所有消费和奖励路径 | `points >= 0`，失败操作不改变余额 |

### 6.6 退出标准

- 所有有副作用命令统一经过限频；
- 用户余额不会因并发请求出现负数或重复扣款；
- 免费券、免费转盘次数和库存不能重复消费；
- 经济操作统一经过数据层；
- 关键并发测试通过。

> 如果未来使用多进程或多实例部署，进程内锁不能替代数据库事务，需要在此迭代中明确部署限制，或引入支持原子更新的存储。

---

## 7. Iteration 3：转盘与物品系统修复

### 7.1 目标

打通转盘配置、用户数据、奖励发放、成就检查和个人资料，修复经验卡的激活与消费逻辑。

### 7.2 任务表

| ID | 优先级 | 问题 | 修改内容 | 涉及文件 | 验收条件 |
|---|---:|---|---|---|---|
| I3-01 | P0 | `SPIN_CONFIG` 未使用 | 统一使用 `config/spin_config.py` 的成本、免费次数、次数上限和冷却 | `commands/spin.py`、`config/spin_config.py` | 代码中不再存在第二套转盘规则 |
| I3-02 | P0 | `SPIN_REWARDS` 未使用 | 转盘奖励统一从配置读取，支持积分和物品奖励 | `commands/spin.py` | 奖品、概率和物品与配置一致 |
| I3-03 | P0 | 转盘不写入 `spin.total_spins` | 每次成功转盘更新总次数 | `commands/spin.py`、`data/models.py` | “转盘新手”和“转盘常客”可以解锁 |
| I3-04 | P0 | 转盘不写入 `history` | 记录日期、tier、奖励和消费方式 | `commands/spin.py` | 连续 7 天和特等奖成就可以判断 |
| I3-05 | P0 | 个人资料读取错误字段 | 统一从 `user["spin"]` 读取转盘统计 | `commands/profile.py` | 资料中的转盘次数与实际次数一致 |
| I3-06 | P0 | 经验卡使用后不能生效 | 使用经验卡时设置 `active_effects.exp_card` | `commands/use.py`、`commands/guess.py` | 使用后下一局获得一次 20% 加成 |
| I3-07 | P0 | 经验卡未使用却持续生效 | 猜数字结算时只读取激活效果，不读取背包持有量 | `commands/guess.py` | 未使用的经验卡不会自动生效 |
| I3-08 | P0 | 经验卡使用后没有消费激活状态 | 结算成功后移除激活状态 | `commands/guess.py` | 一张经验卡只加成一局 |
| I3-09 | P1 | 转盘奖励物品未统一进入背包 | 奖励物品通过统一背包接口入库 | `commands/spin.py`、`data/user_manager.py` | 配置中声明的奖励物品可以在背包看到 |
| I3-10 | P1 | 概率总和和实际奖品池可能脱节 | 启动时校验概率；抽奖使用同一奖励池 | `config/spin_config.py`、`commands/spin.py` | 概率总和不是 1 时明确失败 |

### 7.3 具体开发任务

| ID | 开发任务 | 实施步骤 | 交付物 |
|---|---|---|---|
| D3-01 | 统一转盘规则源 | 删除 `SpinCommand` 内部奖品和价格副本，统一读取 `SPIN_CONFIG` / `SPIN_REWARDS` | 单一转盘配置 |
| D3-02 | 实现奖励应用器 | 根据奖励配置发放积分和物品，统一调用经济与背包服务 | `SpinRewardService` 或等价模块 |
| D3-03 | 完善转盘统计 | 更新 `total_spins`、免费次数、付费次数和历史记录 | 标准化 `user["spin"]` |
| D3-04 | 接入转盘成就 | 使用历史记录中的日期和 tier 判断连续参与、特等奖等成就 | 可触发的转盘成就 |
| D3-05 | 实现效果状态 | 使用 `active_effects` 保存经验卡等一次性效果 | 效果激活 / 消费协议 |
| D3-06 | 修复经验卡流程 | `/use exp_card` 激活；猜数字胜利消费；未激活不加成 | 一次性经验卡 |
| D3-07 | 统一资料展示 | profile、inventory 和 achievements 使用同一数据模型 | 一致的用户展示 |
| D3-08 | 迁移旧转盘字段 | 将旧顶层 `free_spin_count` 等字段迁移到 `spin` | 兼容旧用户 |

### 7.4 测试用例

| 用例 ID | 场景 | 测试步骤 | 关键断言 |
|---|---|---|---|
| T3-01 | 免费转盘 | 新用户执行一次免费转盘 | 免费次数减一，积分不减少，次数增加一 |
| T3-02 | 付费转盘 | 免费次数为零时执行付费转盘 | 按配置扣款，`total_spent` 增加 |
| T3-03 | 付费次数上限 | 在同日达到付费次数上限后继续执行 | 操作被拒绝，不扣积分 |
| T3-04 | 概率边界 | 固定随机数为每个累计概率边界附近的值 | 每个随机区间返回正确奖级 |
| T3-05 | 概率配置校验 | 修改奖励概率使总和不为 1 | 配置加载失败或明确拒绝 |
| T3-06 | 奖励物品 | 固定随机结果为含物品的奖级 | 积分和所有奖励物品均进入用户档案 |
| T3-07 | 转盘历史 | 连续执行转盘并检查用户档案 | 日期、tier、奖励和消费方式正确写入 |
| T3-08 | 转盘成就 | 预置 1 次、10 次、连续 7 天和 tier=1 历史 | 对应成就分别解锁且只解锁一次 |
| T3-09 | 经验卡激活 | 购买并执行 `/use exp_card`，随后赢得猜数字 | 仅下一局获得 20% 加成，结算后效果清除 |
| T3-10 | 未激活经验卡 | 只把经验卡放在背包，不执行 use | 猜数字不获得经验卡加成 |
| T3-11 | 旧转盘档案 | 读取仅有顶层免费次数的旧数据 | 迁移后转盘命令和 profile 均正常 |

### 7.5 退出标准

- 转盘只存在一套规则来源；
- 免费转盘、付费转盘、历史记录和成就数据一致；
- 经验卡可以正确激活、使用一次并自动失效；
- 奖励积分、奖励物品和统计字段都可从用户档案验证。

---

## 8. Iteration 4：命令体验与成就系统

### 8.1 目标

修复命令回复覆盖、日志混乱、类型注解不完整等命令层问题，同时不改变核心经济规则。

### 8.2 任务表

| ID | 优先级 | 问题 | 修改内容 | 涉及文件 | 验收条件 |
|---|---:|---|---|---|---|
| I4-01 | P1 | 成就检查直接调用 `event.set_result()` | 改为返回解锁成就列表，由命令组合最终回复 | `commands/achievements.py`、各业务命令 | 用户同时看到业务结果和成就提示 |
| I4-02 | P1 | 成就奖励和业务结果写入次数多 | 统一由一次用户变更完成积分、成就和统计写入 | `commands/achievements.py`、经济服务 | 同一命令不重复覆盖用户档案 |
| I4-03 | P1 | 日志使用 `self.logger` 对象插值 | 统一使用插件名或结构化字段 | `commands/*.py`、`utils/logger_manager.py` | 日志不出现 Logger 对象 repr |
| I4-04 | P1 | `terminate()` 日志缺少 f-string | 修复活跃游戏数变量展开 | `main.py` | 卸载日志显示实际游戏数量 |
| I4-05 | P1 | 公共构造函数缺少类型注解 | 为 Star、Manager、Command、事件参数补充类型 | `main.py`、`commands/`、`data/` | Ruff / mypy 通过 |
| I4-06 | P2 | `UserActionLogger` 使用不一致 | 统一业务流水记录，删除无效实例化或补齐调用 | `utils/logger_manager.py`、`commands/` | 日志职责清晰，没有死代码 |
| I4-07 | P1 | 输入处理不统一 | 统一子命令大小写、空白、数字和昵称校验 | `commands/guess.py`、`shop.py`、`cow.py`、`spin.py` | 同一命令的边界输入行为一致 |

### 8.3 具体开发任务

| ID | 开发任务 | 实施步骤 | 交付物 |
|---|---|---|---|
| D4-01 | 改造成就检查接口 | 从直接修改事件改为返回 `AchievementUnlock` 列表 | 可组合的成就结果 |
| D4-02 | 统一消息组合 | 业务结果、成就提示和奖励汇总由命令一次性生成 | 完整命令回复 |
| D4-03 | 统一日志格式 | 删除 `f"[{self.logger}]"` 等对象插值，统一字段和插件名 | 可检索日志 |
| D4-04 | 修复生命周期日志 | 修复 `terminate()` 中未展开的游戏数量 | 正确卸载日志 |
| D4-05 | 补充类型注解 | 为 Command、Manager、事件和用户数据补齐类型 | 类型检查结果 |
| D4-06 | 统一输入规范 | 子命令统一 `strip().lower()`；数字、范围和昵称统一校验 | 输入校验工具 |
| D4-07 | 清理日志死代码 | 检查 `UserActionLogger` 的实例化和实际调用，删除无效路径 | 简化日志职责 |

### 8.4 测试用例

| 用例 ID | 场景 | 测试步骤 | 关键断言 |
|---|---|---|---|
| T4-01 | 业务结果 + 成就 | 触发一次同时解锁成就的签到 / 抽奖 / 游戏 | 回复同时包含业务结果和成就提示 |
| T4-02 | 成就幂等 | 重复运行已经满足条件的命令 | 成就只解锁一次，奖励不重复发放 |
| T4-03 | 无成就普通流程 | 执行不满足成就条件的命令 | 回复保持原业务内容，不出现空成就段落 |
| T4-04 | 日志字段 | 捕获签到、购买和转盘日志 | 不含 Logger 对象 repr，包含用户、平台和动作 |
| T4-05 | 生命周期日志 | 创建活跃游戏后调用 terminate | 日志显示真实活跃游戏数量 |
| T4-06 | 子命令空白和大小写 | 输入 ` SPIN PAY `、` SHOP LIST ` 等 | 规范化后正常分发 |
| T4-07 | 非法数字 | 猜数字输入字母、小数、越界整数 | 返回友好错误，不修改尝试次数或积分 |
| T4-08 | 非法昵称 | 牛牛昵称为空、过长或含禁止字符 | 拒绝写入并返回明确提示 |
| T4-09 | 静态质量 | 执行 Ruff、格式化和类型检查 | 检查通过，无新增类型错误 |

### 8.5 退出标准

- 核心命令回复不会被成就提示覆盖；
- 日志内容可读且字段一致；
- 关键公共接口拥有类型注解；
- 子命令和非法输入有统一提示。

---

## 9. Iteration 5：文档、测试与发布收口

### 9.1 目标

使源码、测试、配置、README、路线图、元数据和 CI/CD 保持一致，形成稳定发布闭环。

### 9.2 任务表

| ID | 优先级 | 问题 | 修改内容 | 涉及文件 | 验收条件 |
|---|---:|---|---|---|---|
| I5-01 | P1 | README 目录名称与真实文件不一致 | 修正 `UserManager.py` / `GameManager.py` 等路径 | `README.md` | README 中的目录可直接定位源码 |
| I5-02 | P1 | README 仍描述不可用的可配置行为 | 按实际接入的配置更新命令说明 | `README.md` | 文档中的价格、概率、命令与代码一致 |
| I5-03 | P1 | 路线图版本滞后 | 将版本更新为当前版本，清理失效链接 | `FEATURE_ROADMAP.md`、`docs/` | 路线图链接全部有效 |
| I5-04 | P1 | 帮助文本与实际命令可能漂移 | 将帮助文本和 README 纳入命令变更检查 | `commands/help.py`、`README.md` | 新增或修改命令必须同步文档 |
| I5-05 | P1 | 元数据缺少兼容范围 | 补充 AstrBot 版本范围、短描述等发布字段 | `metadata.yaml` | 插件市场元数据完整 |
| I5-06 | P1 | CNB PR 未直接执行 pytest | 将测试、覆盖率和 lint 纳入 PR 门禁 | `.cnb.yml` | PR 流程能阻断失败测试 |
| I5-07 | P1 | GitHub coverage 依赖策略未验证 | 验证运行时与开发依赖安装命令一致 | `.github/workflows/coverage.yml`、`requirements*.txt` | coverage workflow 能完成测试和报告 |
| I5-08 | P2 | 经济边界测试不足 | 增加限频、跨日、并发、旧数据、转盘和物品效果测试 | `tests/` | 核心用户可观察行为均有测试 |
| I5-09 | P2 | 测试没有覆盖真实 KV 边界 | 保留 FakeStar，同时增加复制语义和覆盖写回测试 | `conftest.py`、`tests/` | 测试不会依赖可变引用巧合通过 |
| I5-10 | P2 | 安全扫描仅报告不阻断 | 明确安全等级和阻断策略 | `.github/workflows/security-scan.yml` | 高危问题无法静默进入主分支 |

### 9.3 具体开发任务

| ID | 开发任务 | 实施步骤 | 交付物 |
|---|---|---|---|
| D5-01 | 全量文档审计 | 对照命令注册、配置和测试逐项更新 README | 与源码一致的 README |
| D5-02 | 修复路线图 | 更新版本号，删除或补齐失效文档链接 | 可导航的 roadmap |
| D5-03 | 同步帮助文本 | 建立命令清单，确认 README、help 和 metadata 术语一致 | 统一用户文档 |
| D5-04 | 固化 CI 门禁 | PR 中执行测试、Ruff、Schema 校验和必要安全扫描 | 可阻断的质量门禁 |
| D5-05 | 固化发布检查 | 检查版本、metadata、CHANGELOG、依赖和测试结果 | 发布检查清单 |
| D5-06 | 增加覆盖率与回归报告 | 保留 JUnit、coverage XML 和关键回归结果 | 可追踪的 CI 工件 |
| D5-07 | 清理一次性兼容代码 | 确认迁移完成后删除无效字段、旧别名和重复常量 | 干净的最终实现 |

### 9.4 测试用例

| 用例 ID | 场景 | 测试步骤 | 关键断言 |
|---|---|---|---|
| T5-01 | 全量回归 | 执行完整 pytest 和覆盖率入口 | 所有测试通过并生成 coverage XML |
| T5-02 | 命令注册回归 | 实例化 `Main`，逐个调用 11 个命令入口 | 每个命令正确转发并产生预期回复 |
| T5-03 | 配置 Schema 校验 | 解析 `_conf_schema.json` 并比对默认配置键 | Schema、代码默认值和读取点无遗漏 |
| T5-04 | 文档链接检查 | 扫描 README、路线图和 docs 内部链接 | 不存在失效的仓库内链接 |
| T5-05 | CI YAML 校验 | 解析 `.cnb.yml` 和 `.github/workflows/*.yml` | YAML 可解析，测试 stage 和依赖安装存在 |
| T5-06 | 元数据校验 | 解析 `metadata.yaml`，检查名称、版本、作者、仓库和兼容范围 | 元数据字段完整且格式正确 |
| T5-07 | 发布前安全检查 | 执行 Bandit、依赖审计和敏感信息扫描 | 高危问题阻断；报告工件可下载 |
| T5-08 | 多 Python 版本回归 | 在项目声明支持的 Python 版本矩阵运行测试 | 所有支持版本通过 |
| T5-09 | 清洁工作区回归 | 在无 AstrBot 本地包的干净环境执行 CI 同等安装流程 | 依赖安装和导入路径不依赖工作区残留 |

### 9.5 退出标准

- README、帮助文本、路线图和源码一致；
- `requirements.txt`、`requirements-dev.txt` 和 CI 安装逻辑一致；
- CNB 和 GitHub 均执行测试、格式检查和必要安全检查；
- 关键经济边界和异常路径全部有测试覆盖；
- 可以基于单一版本号和元数据发布插件。

---

## 10. 测试文件与函数级映射

以下映射覆盖前文全部 `T0-01` 至 `T5-09` 测试用例。

- `复用`：仓库中已有同名测试函数，按新行为扩展断言；
- `调整`：仓库中已有相关函数，但需要改名或扩展场景；
- `新增`：当前不存在，需要在对应文件中创建。

### 10.1 Iteration 0 测试映射

| 用例 ID | 测试文件 | 测试函数 | 状态 |
|---|---|---|---|
| T0-01 | `tests/test_ci_config.py` | `test_runtime_requirements_file_exists_and_is_installable` | 新增 |
| T0-02 | `tests/test_ci_config.py` | `test_pytest_entrypoint_runs` | 新增 |
| T0-03 | `tests/test_test_infrastructure.py` | `test_fake_star_get_returns_isolated_copy` | 新增 |
| T0-04 | `tests/test_test_infrastructure.py` | `test_fake_star_put_persists_copy` | 新增 |
| T0-05 | `tests/test_shop.py` | `test_buy_storable_item_adds_to_inventory` | 复用并扩展重新读取断言 |
| T0-06 | `tests/test_ci_config.py` | `test_configuration_files_parse` | 新增 |

### 10.2 Iteration 1 测试映射

| 用例 ID | 测试文件 | 测试函数 | 状态 |
|---|---|---|---|
| T1-01 | `tests/test_main_config.py` | `test_empty_config_gets_all_defaults` | 复用并扩展配置键断言 |
| T1-02 | `tests/test_user_manager.py` | `test_configured_limits_apply` | 新增 |
| T1-03 | `tests/test_sign.py` | `test_custom_sign_config_changes_reward` | 新增 |
| T1-04 | `tests/test_lottery.py` | `test_custom_lottery_config_changes_cost_and_reward` | 新增 |
| T1-05 | `tests/test_guess.py` | `test_guess_uses_configured_max_number` | 新增 |
| T1-06 | `tests/test_user_manager.py` | `test_migrates_legacy_user_data` | 新增 |
| T1-07 | `tests/test_user_manager.py` | `test_user_data_migration_is_idempotent` | 新增 |
| T1-08 | `tests/test_main_config.py` | `test_invalid_config_is_rejected_or_defaulted` | 新增 |

### 10.3 Iteration 2 测试映射

| 用例 ID | 测试文件 | 测试函数 | 状态 |
|---|---|---|---|
| T2-01 | `tests/test_user_manager.py` | `test_cooldown_blocks_rapid_repeat` | 复用并扩展状态不变断言 |
| T2-02 | `tests/test_user_manager.py` | `test_daily_limit_blocks` | 复用并覆盖 `limit - 1` 边界 |
| T2-03 | `tests/test_user_manager.py` | `test_daily_counter_resets_on_new_day` | 复用 |
| T2-04 | `tests/test_command_limits.py` | `test_read_only_commands_do_not_consume_limits` | 新增 |
| T2-05 | `tests/test_guess.py` | `test_guess_mutating_actions_respect_command_limits` | 新增 |
| T2-06 | `tests/test_economy_guards.py` | `test_mutating_commands_reject_insufficient_points` | 新增参数化测试 |
| T2-07 | `tests/test_economy.py` | `test_free_ticket_is_consumed_once_under_concurrency` | 新增 |
| T2-08 | `tests/test_economy.py` | `test_concurrent_purchases_are_serialized` | 新增 |
| T2-09 | `tests/test_economy.py` | `test_concurrent_rewards_are_not_duplicated` | 新增 |
| T2-10 | `tests/test_shop.py` | `test_buy_storable_item_persists_after_reload` | 调整现有 `test_buy_storable_item_adds_to_inventory` |
| T2-11 | `tests/test_economy.py` | `test_points_never_become_negative` | 新增参数化测试 |

### 10.4 Iteration 3 测试映射

| 用例 ID | 测试文件 | 测试函数 | 状态 |
|---|---|---|---|
| T3-01 | `tests/test_spin.py` | `test_free_spin_consumes_quota` | 复用并改为读取配置 |
| T3-02 | `tests/test_spin.py` | `test_paid_spin_uses_configured_cost` | 调整现有 `test_paid_spin_costs_50` |
| T3-03 | `tests/test_spin.py` | `test_paid_spin_respects_daily_limit` | 新增 |
| T3-04 | `tests/test_spin.py` | `test_wheel_tiers` | 复用并改为读取 `SPIN_REWARDS` |
| T3-05 | `tests/test_spin.py` | `test_invalid_probability_sum_is_rejected` | 新增 |
| T3-06 | `tests/test_spin.py` | `test_spin_awards_configured_items` | 新增 |
| T3-07 | `tests/test_spin.py` | `test_spin_records_history` | 新增 |
| T3-08 | `tests/test_achievements.py` | `test_spin_achievements_unlock_from_history` | 新增，覆盖次数、连续日期和 tier |
| T3-09 | `tests/test_guess.py` | `test_exp_card_bonus_consumed_after_one_win` | 调整现有 `test_exp_card_adds_20_percent` |
| T3-10 | `tests/test_guess.py` | `test_unactivated_exp_card_does_not_apply` | 新增 |
| T3-11 | `tests/test_user_manager.py` | `test_migrates_legacy_spin_fields` | 新增 |

### 10.5 Iteration 4 测试映射

| 用例 ID | 测试文件 | 测试函数 | 状态 |
|---|---|---|---|
| T4-01 | `tests/test_achievements.py` | `test_business_reply_includes_achievement_notice` | 新增 |
| T4-02 | `tests/test_achievements.py` | `test_unlocked_once_not_repeated` | 复用并增加积分不重复断言 |
| T4-03 | `tests/test_achievements.py` | `test_business_reply_without_achievement_is_unchanged` | 新增 |
| T4-04 | `tests/test_logger.py` | `test_command_log_contains_structured_fields` | 新增 |
| T4-05 | `tests/test_main_registration.py` | `test_terminate_logs` | 复用并捕获实际活跃游戏数量 |
| T4-06 | `tests/test_command_input.py` | `test_subcommands_normalize_whitespace_and_case` | 新增 |
| T4-07 | `tests/test_guess.py` | `test_invalid_guess_inputs_do_not_mutate_game` | 新增，覆盖字母、小数和越界值 |
| T4-08 | `tests/test_cow.py` | `test_invalid_nickname_is_rejected_without_write` | 新增 |
| T4-09 | `tests/test_quality.py` | `test_static_quality_checks_pass` | 新增，调用项目规定的 Ruff / 类型检查 |

### 10.6 Iteration 5 测试映射

| 用例 ID | 测试文件 | 测试函数 | 状态 |
|---|---|---|---|
| T5-01 | `tests/test_regression.py` | `test_all_command_regressions` | 新增回归入口 |
| T5-02 | `tests/test_main_registration.py` | `test_all_registered_commands_forward` | 新增，覆盖 11 个命令入口 |
| T5-03 | `tests/test_ci_config.py` | `test_schema_matches_runtime_defaults` | 新增 |
| T5-04 | `tests/test_documentation.py` | `test_internal_documentation_links_exist` | 新增 |
| T5-05 | `tests/test_ci_config.py` | `test_ci_yaml_files_are_valid` | 新增 |
| T5-06 | `tests/test_ci_config.py` | `test_metadata_contains_required_fields` | 新增 |
| T5-07 | `tests/test_security_config.py` | `test_security_workflows_fail_on_high_severity` | 新增，验证门禁配置 |
| T5-08 | `tests/test_compatibility.py` | `test_supported_python_version_behavior` | 新增；同时由 CI 矩阵执行 |
| T5-09 | `tests/test_ci_config.py` | `test_clean_environment_install_contract` | 新增 |

### 10.7 测试文件新增清单

| 测试文件 | 主要覆盖范围 |
|---|---|
| `tests/test_ci_config.py` | 依赖文件、YAML、Schema、metadata 和 CI 合约 |
| `tests/test_test_infrastructure.py` | FakeStar / FakeEvent 的隔离和复制语义 |
| `tests/test_command_limits.py` | 只读命令与写命令的限频策略 |
| `tests/test_economy_guards.py` | 余额、成本、失败不变等经济守卫 |
| `tests/test_economy.py` | 用户锁、并发消费、积分不变量 |
| `tests/test_command_input.py` | 子命令规范化和输入边界 |
| `tests/test_quality.py` | Ruff、格式化和类型检查调用约定 |
| `tests/test_regression.py` | 跨命令回归入口 |
| `tests/test_documentation.py` | 仓库内文档链接 |
| `tests/test_security_config.py` | 安全扫描阻断策略 |
| `tests/test_compatibility.py` | 支持 Python 版本的兼容性行为 |

> 这些函数名是迭代计划中的目标测试接口。标记为“新增”的函数当前尚未实现；标记为“复用”或“调整”的函数以现有测试为基础扩展，不代表本次计划已经完成实现。

## 11. 问题到迭代的完整映射

| 原问题 | 对应任务 |
|---|---|
| 配置声明未连接业务 | I1-01 至 I1-06 |
| 初始积分、冷却、每日限制硬编码 | I1-02、I2-01 |
| 签到奖励硬编码 | I1-03 |
| 抽奖概率和奖励硬编码 | I1-04 |
| 猜数字规则硬编码 | I1-05 |
| 牛牛和商店配置未接入 | I1-06 |
| 用户数据没有类型模型 | I1-07 |
| 旧用户缺字段会崩溃 | I1-08 |
| `get_config()` 类型注解不正确 | I1-09 |
| 元数据缺少兼容范围 | I1-10、I5-05 |
| 猜数字动作绕过限频 | I2-02 |
| 商店购买绕过限频 | I2-03 |
| 牛牛操作绕过限频 | I2-04 |
| 转盘绕过限频 | I2-05 |
| 积分与库存读改写不原子 | I2-06、I2-08 |
| 并发请求导致重复奖励或丢写 | I2-07 |
| 经济操作散落修改积分 | I2-09 |
| 经济边界测试不足 | I2-10、I5-08 |
| 转盘配置未使用 | I3-01、I3-02 |
| 转盘次数和历史不写入 | I3-03、I3-04 |
| 转盘成就无法解锁 | I3-03、I3-04 |
| 个人资料转盘次数错误 | I3-05 |
| 经验卡无法正确激活 | I3-06 至 I3-08 |
| 转盘奖励物品未入背包 | I3-09 |
| 成就回复覆盖业务回复 | I4-01、I4-02 |
| 日志格式错误 | I4-03、I4-04 |
| 公共接口缺少类型注解 | I4-05 |
| 死代码和日志职责不清 | I4-06 |
| 输入处理不统一 | I4-07 |
| README 路径和行为漂移 | I5-01、I5-02 |
| 路线图版本和链接过期 | I5-03 |
| 帮助文本与代码可能漂移 | I5-04 |
| 运行时依赖清单与 CI 安装策略不一致 | I0-01、I5-07 |
| CNB PR 未执行 pytest | I0-02、I5-06 |
| FakeStar 掩盖 KV 覆盖问题 | I0-03、I5-09 |
| 安全扫描不阻断 | I0-04、I5-10 |

---

## 12. 推荐实施顺序

```text
Iteration 0：恢复 CI 基线
        ↓
Iteration 1：统一配置和用户数据模型
        ↓
Iteration 2：治理积分经济、限频和并发
        ↓
Iteration 3：修复转盘、物品和奖励链路
        ↓
Iteration 4：修复命令体验、成就和日志
        ↓
Iteration 5：收口文档、测试、发布和安全门禁
```

不建议在 Iteration 1 和 Iteration 2 完成前继续大规模增加新玩法。否则新增功能会继续复制当前的硬编码、直接改字典、绕过限频和多次写回模式，进一步扩大维护成本。

## 13. 每个迭代的统一交付要求

每个迭代完成时必须满足：

1. 代码修改集中在明确的模块范围内；
2. 新增或改变的业务规则有对应测试；
3. 涉及限频、跨日、余额、库存或概率时覆盖边界分支；
4. 运行 Ruff / 格式化检查；
5. 运行相关测试文件；
6. 更新 README、帮助文本或 CHANGELOG（如果用户可见行为发生变化）；
7. 检查配置 Schema、代码默认值和实际读取逻辑是否一致。

> 本计划基于项目静态分析整理，当前仅完成计划设计，未执行上述迭代任务或测试命令。

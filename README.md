# Product Doctor

Product Doctor 是一个 Codex 技能，开发前查找可复用的方案，交付前验证用户能否完成任务。

| 直接对 Codex 说 | 它会怎么做 |
| --- | --- |
| 想做字幕工具，先看看有没有现成的。 | 查本地、同类产品和 GitHub，说明能复用什么。 |
| 按定好的方案做完导出功能。 | 实现逻辑、适配界面，实测导出和失败恢复。 |
| 报告生成了却找不到，只查原因。 | 沿操作路径找出卡点，给出证据和复测方法。 |
| 上次修过的问题又出现了，帮我修好。 | 复现旧错，修复后补上回归测试或项目检查。 |

收到纠正后，项目细节留在本地。通用经验经脱敏、去重和验证后，仅在[获得授权](INSTALL.md#通用经验同步)时同步到 GitHub。

## 安装或换机

把这句话发给 Codex，完成后重开会话。

> 请从 https://github.com/Ann5t/product-doctor 安装 Product Doctor，按 INSTALL.md 设为软件开发默认技能，保留已有配置并验证。

[按需调用与更新](INSTALL.md) · [走查示例](references/walkthrough.md) · [更新记录](CHANGELOG.md)

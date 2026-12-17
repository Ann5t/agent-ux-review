# Product Doctor

一个从真实任务入手的 Codex Skill。把你用到一半想关掉的页面、对话或项目交给它，找出用户在哪一步开始替软件操心。

[安装](#安装) · [走查示例](references/walkthrough.md) · [可选工具](references/integrations.md) · [更新记录](CHANGELOG.md)

如果你拿不准还要不要做下一版，也可以问它「这几轮优化，用户到底少做了什么？」它会对照原来的任务，指出哪些改动值得留下，哪些实验可以停，以及什么情况值得再试。

## 一次审查长什么样

> 视频总结已经生成了，为什么我还得自己去找文件？先查原因，别改代码。

在 [B 站视频回顾](https://github.com/Ann5t/dsh-bili-recap) 的一次实测中，文件已经写到磁盘，聊天里却只剩一串标识和链接。用户重新发一遍视频，很可能只是想找回刚才的结果。

沿着这条请求查下去，问题出在最后一步。主会话漏掉了卡片标记，界面就没把已有的图文展示出来。

**最小改动**是让界面用本轮任务的完成记录找回卡片。正常回复已经带卡片时，界面就不再补一张。验收时重开那条出错的会话，确认只出现一个入口，点开是同一条视频，整个过程没有重新分析。

这也是 Product Doctor 审查 Agent 的方式。模型判断视频里什么值得讲，程序负责把结果交到用户手里。

## 安装

用 Git 把仓库克隆到个人技能目录。下面的命令适用于默认的 Codex 目录，已安装的用户请先检查原目录。

**Windows · PowerShell**

```powershell
git clone https://github.com/Ann5t/product-doctor.git "$HOME/.codex/skills/product-doctor"
```

**macOS / Linux**

```sh
git clone https://github.com/Ann5t/product-doctor.git ~/.codex/skills/product-doctor
```

重新打开 Codex，在项目里新建对话，输入下面这句话。把「导出」换成你自己的任务。

> $product-doctor 从第一次打开项目到导出第一份文件，走一遍最常用的路径。只告诉我最想放弃的那一步、证据和怎么复测。先别改代码。

通过 Git 安装后，可在技能目录运行 `git pull --ff-only` 更新。手动安装的副本请先备份自己的改动，避免直接覆盖。

## 给它什么材料

| 你手上有 | 可以这样问 |
| --- | --- |
| 一张截图 | 我只想知道结果。第一眼应该先看哪里？哪些东西可以等我点开再说？ |
| 一段 Agent 对话 | 它为什么反复读同一份材料？哪些复核有必要？ |
| 能运行的项目 | 做完以后关掉窗口再回来。刚才的结果还找得到吗？ |

只有截图时，审查只能说明看得见的问题。要核实点击、等待或恢复行为，需要可用的运行环境和操作权限。审查本身不授权修改、付费或外发数据。

## 可选工具与打包

基础走查可以独立使用。需要检查视觉层级、复现交互或做网页回归时，技能会按[选择规则](references/integrations.md)使用当前可用的 Impeccable、OpenAI Product Design 或 gstack。无需记住它们各自的命令。

核心规则在 [SKILL.md](SKILL.md)。维护者可用 Python 3 运行 `python package_skill.py`，在 `dist/` 生成独立技能包和 Codex 插件包。脚本会逐个校验压缩包内的文件。

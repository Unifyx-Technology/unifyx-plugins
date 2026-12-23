# Unifyx Agent 工作流目录

集中管理研发 Agent 可以查阅的工作流。项目按任务读取固定版本的 [Cursor Plugins 原文](https://github.com/cursor/plugins) 和[自研资料](plugins/unifyx_plugins/)。项目指令与[公司规范](https://github.com/Unifyx-Technology/unifyx-docs)约束实际操作。

[工作流清单](registry.toml) · [贡献指南](CONTRIBUTING.md) · [发行索引](https://github.com/Unifyx-Technology/unifyx-plugins/releases) · [安全报告](SECURITY.md)

## 插件来源

[插件目录](plugins/README.md)按来源分组。每个第三方仓库独立锁定版本。

```text
plugins/
├── unifyx_plugins/       公司自研
│   └── unifyx-delivery/
└── cursor_plugins/       cursor/plugins 子模块
    ├── pstack/
    └── …
```

## 项目交付

`unifyx-delivery` 随目录提供。按当前任务选读，未检出上游资料时也能使用。

| 任务 | Agent 工作 |
| --- | --- |
| [首次提出需求](plugins/unifyx_plugins/unifyx-delivery/intake.md) | 从用户描述起草范围与可观察的验收条件，核对关键决策 |
| [规划与实施](plugins/unifyx_plugins/unifyx-delivery/planning.md) | 拆分里程碑，关联需求、组件和测试 |
| [验收与交接](plugins/unifyx_plugins/unifyx-delivery/delivery.md) | 核实测试证据、交付状态、未测风险和后续反馈 |

## 在项目中使用

在通用模板或 ERP 模板生成的项目根目录运行。需要 Git、Make 和 Python 3.13。

```sh
make setup
make plugins-plan
```

`make setup` 准备开发环境和两层子模块。只需查阅资料时可分步执行 `make modules-init` 与 `make plugins-fetch`。这两个命令可能联网，首次从模板建库时核对补建的一级指针。获取上游资料不会安装插件、注册市场、执行上游脚本或更改客户端配置。

| 命令 | 用途 |
| --- | --- |
| `make plugins-list` | 查看登记条目、选用状态和限制 |
| `make plugins` | 按编号切换，`s` 保存，`q` 取消。非交互环境只展示计划 |
| `make plugins-plan` | 列出当前选用的原文路径、固定提交及检出状态 |
| `make plugins-restore` | 清空本地偏好，恢复项目组合 |
| `make plugins-check` | 离线核对团队配置和来源指针，忽略个人偏好 |

例如，排查重复写入时，先确认项目授权和验收条件，再按计划查阅 `pstack` 的 `bug-fix.md`。复现、修复和验证使用目标项目登记的命令，只汇报有证据的结果。

## 团队与个人选择

项目通过 `unifyx.toml` 声明团队组合。`include` 可追加经审核的条目。

```toml
[plugins]
profiles = ["base", "engineering"]
# include = ["thermos"]
```

| 选用方式 | 条目 |
| --- | --- |
| 必选 | `unifyx-delivery`，个人无法关闭 |
| 默认 | `pstack`、`cursor-team-kit`、`agent-compatibility` |
| 可选 | `thermos`、`teaching`、`create-plugin` |
| 受限 | `orchestrate`、`continual-learning`，仅展示登记信息 |

个人勾选保存在当前 Git 工作区的 `unifyx-workflows.json` 元数据中，仅记录相对项目配置的差异。个人偏好不改变团队规则、CI、公司规范或访问权限。上游仓库可能包含其他文件，目录仅列出已审核的 Markdown 入口。

## 维护与分发

- [来源](.gitmodules)通过 `plugins/cursor_plugins` 固定上游提交。更新时核对许可、内容、权限边界及回退点，通过版本 PR 采用。
- [清单](registry.toml)定义组合、条目和参考路径。自研内容在 `plugins/unifyx_plugins/` 中维护。
- Release 的 ZIP 提供可追溯到具体提交的原文链接、清单和本库许可证。查阅上游文件应遵循相应的许可。目录工具随仓库分发。

## 开发人员

| 开发者 |
| --- |
| [@Pineapple274](https://github.com/Pineapple274) |
| [OpenAI Codex (@codex)](https://github.com/codex) |

[Apache-2.0](LICENSE)

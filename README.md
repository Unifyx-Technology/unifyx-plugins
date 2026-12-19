# Unifyx Plugins

面向 Codex、Claude Code 和 Cursor 的研发工作流。三个客户端共用一个 [unifyx-flow 技能](plugins/unifyx-dev/skills/unifyx-flow/SKILL.md)，按任务读取操作步骤。插件只提供文本指引，无运行时依赖、自动钩子或外部服务。

[发行版](https://github.com/Unifyx-Technology/unifyx-plugins/releases) · [公司规范](https://github.com/Unifyx-Technology/unifyx-docs) · [贡献指南](https://github.com/Unifyx-Technology/unifyx-plugins/blob/main/CONTRIBUTING.md) · [Apache-2.0](LICENSE)

## 使用

在目标项目调用 `unifyx-flow`，说明任务、边界和验收编号。只读任务可以直接提供脱敏材料。涉及变更时按项目指令核对版本分支与授权。

| 场景 | 请求示例 |
| --- | --- |
| [规划](plugins/unifyx-dev/skills/unifyx-flow/references/plan.md) | 为重复提交保护制定方案，列出失败场景，只做设计 |
| [实现](plugins/unifyx-dev/skills/unifyx-flow/references/feature.md) | 按任务单实现 AC-01，空白名称不得发起请求 |
| [缺陷](plugins/unifyx-dev/skills/unifyx-flow/references/bugfix.md) | 排查重试后通知重复发送，用原入口验证修复 |
| [审阅](plugins/unifyx-dev/skills/unifyx-flow/references/review.md) | 只读评审差异，按影响列出权限和兼容风险 |
| [验证](plugins/unifyx-dev/skills/unifyx-flow/references/verify.md) | 核对 AC-01 的交付证据，区分通过、失败和未验证 |

## 按需安装

从项目根目录运行 `make plugins-init`，核对指针后进入 `plugins/unifyx-plugins/`。独立使用时可检出已审核的提交或解压发行包，保留隐藏目录。进入包含 `plugins/` 的根目录，只执行所选客户端的步骤。安装会写入个人配置。更新时核对来源、版本和差异，在新会话验证加载结果。

**Codex**　使用支持 [插件目录](https://developers.openai.com/codex/plugins/build/) 的 CLI。安装后用 `$unifyx-dev:unifyx-flow` 选择技能。

```sh
codex plugin marketplace add "$PWD"
codex plugin add unifyx-dev@unifyx
codex plugin list --marketplace unifyx
```

**Claude Code**　使用[插件市场](https://code.claude.com/docs/en/plugin-marketplaces)，安装后调用 `/unifyx-dev:unifyx-flow`。仅试用可用 `claude --plugin-dir "$PWD/plugins/unifyx-dev"` 启动单次会话。

```sh
claude plugin marketplace add "$PWD"
claude plugin install unifyx-dev@unifyx
claude plugin list
```

**Cursor**　按[团队插件目录](https://cursor.com/docs/plugins)导入本仓库，核对 `unifyx-dev` 来源、版本与团队权限。支持本地插件且组织允许时，可将发行包中的 `plugins/unifyx-dev` 完整目录放到 `~/.cursor/plugins/local/unifyx-dev`，保留隐藏文件。重启后在技能列表查找 `unifyx-flow`。

## 兼容与升级

项目规则由目标仓库的 `AGENTS.md`、局部指令和固定的 `docs/unifyx-docs` 提供。通用模板负责项目入口，ERP 模板补充行业验收。两个模板均在 `plugins/unifyx-plugins/` 固定本库提交。检出子模块不会安装插件。未启用时可直接阅读[技能入口](plugins/unifyx-dev/skills/unifyx-flow/SKILL.md)，按项目命令执行。

项目先在版本分支复核插件指针与 `submodule.plugins.bootstrap`，合并后再按需更新客户端。记录当前版本，确认所选客户端只加载一份技能。用同一条只读请求复测。发现冲突时停用插件，按客户端流程恢复已验证版本。安装不授予项目写入、审批或发布权限。

工作流组织方式参考 [Cursor Plugins](https://github.com/cursor/plugins) 与 [pstack](https://github.com/cursor/plugins/tree/main/pstack) 的按任务分流和按需加载设计。

## 开发人员

| 开发者 |
| --- |
| [@Pineapple274](https://github.com/Pineapple274) |
| [OpenAI Codex (@codex)](https://github.com/codex) |

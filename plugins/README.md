# 插件来源

按 `plugins/<来源>_plugins/<条目>/` 组织内容。来源标识使用小写字母、数字和下划线。条目保留原名，在[清单](../registry.toml)中登记唯一标识和相对条目目录的 Markdown 入口。

| 来源 | 目录 | 维护方式 |
| --- | --- | --- |
| `unifyx` | [unifyx_plugins/](unifyx_plugins/) | 在本库维护公司专用工作流，如 [unifyx-delivery](unifyx_plugins/unifyx-delivery/) |
| `cursor` | [cursor_plugins/](https://github.com/cursor/plugins) | 以子模块引用原仓库，如 `pstack`，只读取已审核的入口 |

新增第三方来源时，按[贡献指南](../CONTRIBUTING.md)核对许可和权限，登记独立子模块、可信目录和原文链接规则，验证固定提交、离线行为与发行索引。目录中未登记的内容不会自动启用。

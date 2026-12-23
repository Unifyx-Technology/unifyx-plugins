# 贡献指南

按[公司规范](https://github.com/Unifyx-Technology/unifyx-docs/blob/main/CONTRIBUTING.md)使用唯一的 `X.Y.Z` 分支与 PR，提交首行及 PR 标题采用 `vX.Y.Z-动作：简述`。仅仓库负责人可在三项 PR 检查通过、讨论解决后合入。禁止直接在主线开发。

## 登记与升级

1. 用 Issue 记录任务、适用范围与期望结果。在版本分支核对 `.gitmodules` 和原始提交。只从已核实的来源读取资料，不运行上游代码。
2. 审阅变更中的许可证、权限、数据去向与适用项目。升级时在 `plugins/cursor_plugins` 检出已审核的提交，暂存该 gitlink。子模块提交是上游版本依据。
3. [清单](registry.toml)中每个条目以目录名标识。`paths` 只接受相对条目根目录的 Markdown 路径。来源默认是 `cursor`，公司自研资料用 `origin = "unifyx"`。`policy` 可取 `required`、`optional`、`restricted`、`blocked`，默认可选。受限或禁用条目不参与选择。`profiles` 定义默认组合。
4. 更新清单版本，运行下列检查，在 PR 记录指针变化、配置兼容性、验证结果和回退方案。公司仓库只维护来源、选用策略和自研内容。

## 验证

使用 Git 和 Python 3.13。`fetch` 可能联网，仅检出已固定的二级来源。`check` 默认允许离线核对，`--sources` 要求真实原文均可读。

```sh
python3 -B tools/catalog.py fetch
python3 -B tools/catalog.py check --sources
python3 -B tools/catalog.py plan --json
python3 -B tools/package.py lint
python3 -B tools/package.py build
python3 -B -m unittest discover -s tools -v
```

从项目根调用 `python3 -B plugins/unifyx-plugins/tools/catalog.py select --project . --enable thermos` 可显式增加本地选项。`--disable` 取消可调整的条目。使用隔离项目确认还原后个人选择与团队默认一致，受限条目无法启用。另用真实任务核对 Agent 是否引述正确入口，工具检查只证明配置、路径和指针有效。

主线及正式标签的检查通过后，按授权发布 `dist/` 中的 ZIP 索引与 SHA-256 文件。回退时在新版本 PR 中恢复上一组登记项、上游指针与模板配置，复验后再分发。

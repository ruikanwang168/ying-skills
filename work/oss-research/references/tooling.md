# 脚本与平台边界

适用：

- 需要稳定获取 GitHub 仓库结构化数据
- 需要补充单个 GitHub 仓库详情
- 需要明确当前 GitHub / Gitee 调研能力边界
- 需要在实际调研前做环境预检

当前脚本：

- `scripts/github-search.mjs`
- `scripts/repo-detail.mjs`

当前脚本负责：

- 调 GitHub Search API 搜索仓库
- 按关键词、语言、stars、更新时间筛选
- 输出表格、JSON、CSV
- 获取单个 GitHub 仓库详情

当前脚本不负责：

- Gitee API 检索
- 自动生成最终调研结论
- 替代需求补充和人工筛选

环境预检顺序：

1. 先确认用户是否愿意配置 `GITHUB_TOKEN`
2. 如果未配置，明确说明 GitHub API 速率较低，但仍可继续
3. 再检测 Gitee MCP 是否可用
4. 如果 Gitee MCP 不可用，提示用户：
   - 是否现在安装
   - 或者本轮先退回页面检索 / 搜索引擎补充方案

预检结论必须明确告诉用户：

- GitHub 当前走脚本 + API，还是低速匿名模式
- Gitee 当前走 MCP，还是走页面检索降级方案

当用户问“怎么配置”时，必须明确说明：

- `GITHUB_TOKEN` 需要用户自己去 GitHub `Settings -> Developer settings -> Personal access tokens` 创建
- 创建后通过环境变量 `GITHUB_TOKEN` 注入
- Gitee MCP 需要按用户当前客户端 / Agent 平台的 MCP 安装方式配置
- 如果用户当前不想配置 Gitee MCP，要明确告知可以退回页面检索方案

使用建议：

- GitHub 候选池收集优先走脚本
- Gitee 优先走 MCP；不可用时再按 `references/gitee-search.md` 的多轮搜索策略补充
- 拿到结果后再做人工去重、匹配度判断和推荐分层

环境说明：

- 未配置 `GITHUB_TOKEN` 时，GitHub API 速率较低
- 批量调研时优先配置 `GITHUB_TOKEN`
- 如果命中 GitHub 匿名限流，脚本应明确报错并提示用户配置 `GITHUB_TOKEN`

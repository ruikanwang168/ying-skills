# oss-research

## 怎么使用

当你想调研 GitHub 和 Gitee 上的开源项目时，直接描述你的需求即可。

推荐描述方式：

1. 先说你要找哪类系统
2. 再说你最看重哪些功能
3. 再说技术栈、部署方式、许可证等限制

示例：

```text
我想调研一批开源低代码平台。

要求：
- 支持私有化部署
- 最好有表单、流程、权限
- 技术栈优先 Java 或 TypeScript
- GitHub 和 Gitee 都看
- 最后给我 10 到 20 个项目和对比表
```

再例如：

```text
帮我找开源工作流引擎。

要求：
- 偏企业内部审批和流程
- 要求中文文档加分
- License 尽量商用友好
- 最后给推荐顺序和候选表
```

## 使用流程

这个 skill 一般会按下面顺序工作：

1. 先做环境预检
2. 再补齐你的需求
3. GitHub 先检索
4. Gitee 再补充
5. 最后生成 Markdown 调研文档，并在聊天窗口里给摘要

## 开始前会先确认

- 你是否要配置 `GITHUB_TOKEN`
- 你的环境里是否已经可用 Gitee MCP

如果你没有指定：

- GitHub 可以先用匿名模式继续
- Gitee 可以先退回页面检索方案

## 怎么配置 `GITHUB_TOKEN`

1. 登录 GitHub
2. 打开 `Settings`
3. 进入 `Developer settings`
4. 进入 `Personal access tokens`
5. 创建 token
6. 在终端里设置：

```bash
export GITHUB_TOKEN="your_token"
```

验证方式：

```bash
echo $GITHUB_TOKEN
node scripts/github-search.mjs "low code platform" --limit 3
```

## Gitee 怎么用

- 优先使用 Gitee MCP
- 如果 Gitee MCP 不可用，这个 skill 会退回页面检索方案
- 如果你想接入 Gitee MCP，需要按你当前客户端或 Agent 平台的 MCP 安装方式配置

## 最终会输出什么

默认会输出：

- 一个 Markdown 调研文档
- 聊天窗口里的摘要

调研文档通常包含：

- 调研结论
- 推荐分层
- 10 到 20 个候选项目
- 对比表
- 选型建议

## 想看细节规则时

- 需求补充规则：`references/questioning.md`
- 输出模板：`references/output-template.md`
- 环境预检和平台边界：`references/tooling.md`
- Gitee 搜索策略：`references/gitee-search.md`

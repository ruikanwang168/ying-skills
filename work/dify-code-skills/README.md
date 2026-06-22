# dify-code-skills

## 怎么使用

当你要写 Dify 工作流里的 Python 代码执行节点时，直接描述你的节点需求即可。

推荐描述方式：

1. 先说输入参数名和类型
2. 再说返回字段名和类型
3. 再说你要做什么处理

示例：

```text
输入参数：
- text: str

返回参数：
- cleaned_text: str

需求：
清洗 HTML 标签，去掉多余空格
```

再例如：

```text
输入参数：
- data_array: list

返回参数：
- items: list
- count: int

需求：
过滤掉空对象，并返回过滤后的数组和数量
```

## 使用规则

- 如果你已经明确给出了输入输出约定，skill 会直接生成代码
- 如果你没给全，skill 会先追问输入参数、返回字段和类型
- 如果你没有指定主返回字段名，默认使用 `result`

## 生成代码时默认遵守

- 函数入口是 `main`
- 返回值类型是 `dict`
- 模块导入写在函数内部
- 自动补输入校验
- 自动补 `try-except`
- 不写本地测试入口
- 不写文件读写、网络请求、系统命令

## 想看规则或示例时

- 固定规则：`references/RULES.md`
- JSON 示例：`references/patterns/json.md`
- 文本示例：`references/patterns/text.md`
- 数组示例：`references/patterns/array.md`
- 正则示例：`references/patterns/regex.md`
- 业务示例：`references/examples/`

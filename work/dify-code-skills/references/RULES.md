# Dify 代码节点核心规则

这个文件只回答两件事：

- Dify Python 代码节点有哪些必须遵守的固定规则。
- 输出代码前应该检查哪些高频错误。

## 固定骨架

最小可用结构：

```python
def main(param: str) -> dict:
    try:
        if not param:
            return {"result": ""}
        return {"result": param}
    except Exception as e:
        return {"result": f"错误: {str(e)}"}
```

说明：

- 返回值必须是 `dict`
- 返回字段名优先使用用户指定
- 如果用户没有明确指定返回字段名，才默认使用 `result`
- 本文中使用 `result` 的示例，默认都表示“用户未指定返回字段名”

## 必须遵守的规则

- 函数名必须是 `main`
- 返回类型必须是 `dict`
- 返回字段名必须与用户约定一致；如果未约定，可默认用 `result`
- 模块导入必须在函数内部
- 必须使用 `try-except`
- 必须先做输入校验，避免空值、空数组、异常类型直接报错

## 辅助函数规则

可以定义辅助函数，但要注意：

- `main` 仍然是唯一入口
- 辅助函数如需导入模块，也放在函数内部
- 不要把整个逻辑拆得过碎，优先保证节点代码可读

示例：

下面示例使用 `result`，因为这里假设用户未指定返回字段名。

```python
def clean_text(text: str) -> str:
    import re
    return re.sub(r'\s+', ' ', text).strip()

def main(text: str) -> dict:
    try:
        if not text:
            return {"result": ""}
        return {"result": clean_text(text)}
    except Exception as e:
        return {"result": f"错误: {str(e)}"}
```

## 返回值规则

基础返回：

`return {"field_name": value}`

多字段返回：

```python
def main() -> dict:
    try:
        return {
            "content": main_value,
            "field1": value1,
            "field2": value2
        }
    except Exception as e:
        return {"error": f"错误: {str(e)}"}
```

## 返回字段选择规则

默认原则：

- 先按用户指定的字段名返回
- 用户明确要求多个字段时，按约定返回多个字段
- 只有用户没指定字段名时，才默认使用 `result`

## 返回字段类型规则

默认原则：

- 下游需要字符串时，对应字段返回字符串
- 下游需要对象时，对应字段返回 `dict`
- 下游需要数组时，对应字段返回 `list`
- 只有下游明确要求字符串，或必须把结构化数据塞进文本字段时，才使用 `json.dumps(...)`

错误示例：

```python
def main() -> dict:
    try:
        import json
        return {"items": json.dumps(items, ensure_ascii=False)}
    except Exception as e:
        return {"error": f"错误: {str(e)}"}
```

正确示例：

```python
def main() -> dict:
    try:
        return {"items": items}
    except Exception as e:
        return {"items": [], "error": f"错误: {str(e)}"}
```

只有在下游明确要求字符串时才这样做：

```python
def main() -> dict:
    try:
        import json
        return {"items": json.dumps(items, ensure_ascii=False)}
    except Exception as e:
        return {"error": f"错误: {str(e)}"}
```

## 常见类型映射

| Dify 类型 | Python 返回 |
| :--- | :--- |
| String | `{"field": "text"}` |
| Number | `{"field": 123}` |
| Boolean | `{"field": True}` |
| Array[String] | `{"field": ["a", "b"]}` |
| Array[Object] | `{"field": [{"k": "v"}]}` |
| Object | `{"field": {"k": "v"}}` |

## 环境边界

这是 Dify 节点代码，不是通用 Python 脚本。

默认不要做这些事：

- 文件读写
- 网络请求
- 系统命令
- 依赖安装
- 本地测试入口

明确禁止：

- `if __name__ == "__main__":`
- `open(...)`
- `requests.get(...)`
- `os.system(...)`
- `subprocess.*`

## 常见错误

| 错误 | 正确做法 |
| :--- | :--- |
| 在函数外 `import json` | 把导入放到函数内部 |
| 返回原始字符串而不是 dict | 返回 `{"field": value}` |
| 漏写 `try-except` | 用统一错误兜底 |
| 输出对象或数组时默认 `json.dumps`，导致下游类型不对 | 先确认下游需要对象 / 数组还是字符串，默认返回原生类型 |
| 不管用户怎么定义都写成 `result` | 优先按用户指定字段名和字段数量返回 |
| 写本地测试代码 | 只保留节点执行代码 |

## 输出前检查清单

- [ ] 函数名是 `main`
- [ ] 返回类型是 `dict`
- [ ] 返回字段名与用户约定一致，未约定时才默认 `result`
- [ ] 模块导入在函数内部
- [ ] 有输入校验
- [ ] 有 `try-except`
- [ ] 没有本地测试入口
- [ ] 没有文件 / 网络 / 系统操作

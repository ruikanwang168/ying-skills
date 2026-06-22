# JSON 处理模式

适用：

- 输入是 JSON 字符串或对象数组
- 目标是解析字段、转换结构或输出 JSON 字符串

输出约束：

- 返回字段名优先按用户指定
- 如果用户没有明确指定，才默认使用 `result`
- 先确认下游需要对象、数组还是字符串
- 默认返回原生 `dict` 或 `list`
- 如果返回 JSON 字符串，保持 `ensure_ascii=False`

## 解析 JSON 字符串

```python
def main(json_str: str) -> dict:
    try:
        import json
        import re

        if not isinstance(json_str, str) or not json_str.strip():
            return {"content": "", "key1": "", "key2": ""}

        # 去除 Markdown 代码块标记
        json_str = re.sub(r'^```\w*\s*\n', '', json_str)
        json_str = re.sub(r'\n```\s*$', '', json_str)

        # 处理双重转义
        if json_str.startswith("{\\n"):
            json_str = json.loads(f'"{json_str}"')

        data = json.loads(json_str)
        return {
            "content": data.get("key", ""),
            "key1": data.get("field1", ""),
            "key2": data.get("field2", "")
        }
    except Exception as e:
        return {"content": f"解析错误: {str(e)}"}
```

## JSON 转 HTML

```python
def main(json_data: str) -> dict:
    try:
        import json

        if not isinstance(json_data, str) or not json_data.strip():
            return {"html_content": ""}

        data = json.loads(json_data)
        html = '<div class="items">\n'
        for item in data:
            html += f'  <div>{item.get("name", "")}</div>\n'
        html += '</div>'
        return {"html_content": html}
    except Exception as e:
        return {"html_content": f"错误: {str(e)}"}
```

## 对象数组转 JSON 字符串

只有下游明确要求字符串时，才使用这个模式。

```python
def main(data_array: list) -> dict:
    try:
        import json

        if not isinstance(data_array, list) or not data_array:
            return {"items_json": "[]"}

        filtered = [
            item for item in data_array
            if isinstance(item, dict) and any(item.values())
        ]

        return {"items_json": json.dumps(filtered, ensure_ascii=False)}
    except Exception as e:
        return {"items_json": f"错误: {str(e)}"}
```

## 对象数组过滤并返回原生数组

这是更常用的默认模式，适合下游继续按数组处理。

```python
def main(data_array: list) -> dict:
    try:
        if not isinstance(data_array, list) or not data_array:
            return {"items": [], "count": 0}

        filtered = [
            item for item in data_array
            if isinstance(item, dict) and any(item.values())
        ]

        return {"items": filtered, "count": len(filtered)}
    except Exception as e:
        return {"items": [], "error": f"错误: {str(e)}"}
```

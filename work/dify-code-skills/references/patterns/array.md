# 数组处理模式

适用：

- 输入是数组
- 目标是取值、过滤、合并、去重

输出约束：

- 返回字段名优先按用户指定
- 如果用户没有明确指定，才默认使用 `result`
- 先确认下游需要数组对象还是 JSON 字符串
- 默认返回原生数组
- 如果输出计数，可作为额外字段一起返回

## 获取数组元素

```python
def main(items: list, index: int) -> dict:
    try:
        if not items or index < 0 or index >= len(items):
            return {"selected_item": ""}
        return {"selected_item": items[index]}
    except Exception as e:
        return {"selected_item": "", "error": f"错误: {str(e)}"}
```

## 数组过滤

```python
def main(items: list, keyword: str = "") -> dict:
    try:
        if not isinstance(items, list) or not items:
            return {"filtered_items": [], "count": 0}

        filtered = [item for item in items if keyword in str(item)]

        return {
            "filtered_items": filtered,
            "count": len(filtered)
        }
    except Exception as e:
        return {"filtered_items": [], "error": f"错误: {str(e)}"}
```

## 数组合并

```python
def main(list1: list, list2: list) -> dict:
    try:
        if not isinstance(list1, list):
            list1 = []
        if not isinstance(list2, list):
            list2 = []

        merged = list1 + list2
        return {
            "merged_items": merged,
            "count": len(merged)
        }
    except Exception as e:
        return {"merged_items": [], "error": f"错误: {str(e)}"}
```

## 数组去重

```python
def main(items: list) -> dict:
    import json

    try:
        if not isinstance(items, list) or not items:
            return {"unique_items": []}

        seen = set()
        unique = []
        for item in items:
            key = json.dumps(item, sort_keys=True) if isinstance(item, dict) else str(item)
            if key not in seen:
                seen.add(key)
                unique.append(item)
        return {"unique_items": unique}
    except Exception as e:
        return {"unique_items": [], "error": f"错误: {str(e)}"}
```

## 数组转 JSON 字符串

只有下游明确要求字符串时，才使用这个模式。

```python
def main(items: list) -> dict:
    try:
        import json

        if not isinstance(items, list) or not items:
            return {"items_json": "[]"}

        return {"items_json": json.dumps(items, ensure_ascii=False)}
    except Exception as e:
        return {"items_json": f"错误: {str(e)}"}
```

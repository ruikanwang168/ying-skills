# 关键信息提取示例

适用：

- 输入是文档文本数组
- 目标是从文本里提取固定字段
- 输出希望返回结构化结果

输出特点：

- 返回字段名可按用户节点配置调整
- 下面示例使用 `items` 作为主返回字段，适合下游继续按数组处理

```python
def main(document_texts: list) -> dict:
    import re

    try:
        if not isinstance(document_texts, list) or not document_texts:
            return {"items": [], "count": 0}

        patterns = {
            "被保证人": r'(?:投标人|乙方)[：:]\s*([\u4e00-\u9fa5]+?(?:公司|集团))',
            "受益人": r'(?:招标人|甲方)[：:]\s*([\u4e00-\u9fa5]+?(?:公司|集团|局|处))',
            "金额": r'([¥￥]?\s*\d{1,3}(?:,\d{3})*(?:\.\d+)?元)'
        }

        results = []
        for text in document_texts:
            if not isinstance(text, str) or not text.strip():
                continue

            doc_result = {}
            for key, pattern in patterns.items():
                matches = re.findall(pattern, text)
                if matches:
                    doc_result[key] = matches[0]

            if doc_result:
                results.append(doc_result)

        return {"items": results, "count": len(results)}
    except Exception as e:
        return {"items": [], "error": f"错误: {str(e)}"}
```

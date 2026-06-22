# 文本处理模式

适用：

- 输入是普通文本
- 目标是清洗、统计、检测、截断

输出约束：

- 文本处理优先返回简单值或清洗后的字符串
- 返回字段名优先按用户指定
- 如果用户没有明确指定，才默认使用 `result`

## 基础文本处理

```python
def main(text: str) -> dict:
    try:
        import re
        from collections import Counter

        if not text:
            return {"text_length": 0, "word_count": 0, "unique_words": 0}

        # 分词
        words = re.findall(r'\b\w+\b', text.lower())

        # 统计
        word_count = Counter(words)

        return {
            "text_length": len(text),
            "word_count": len(words),
            "unique_words": len(word_count)
        }
    except Exception as e:
        return {"error": f"错误: {str(e)}"}
```

## 中文检测

```python
def main(text: str) -> dict:
    try:
        import re

        if not isinstance(text, str) or not text.strip():
            return {"has_target_text": "没有"}

        has_chinese = bool(re.search(r'[\u4e00-\u9fff]', text))
        has_company = any(k in text for k in ["公司", "集团", "企业"])

        return {"has_target_text": "有" if (has_chinese and has_company) else "没有"}
    except Exception as e:
        return {"has_target_text": f"错误: {str(e)}"}
```

## 文本清洗

```python
def main(text: str) -> dict:
    try:
        import re

        if not isinstance(text, str) or not text.strip():
            return {"cleaned_text": ""}

        cleaned = re.sub(r'<[^>]+>', '', text)
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()

        return {"cleaned_text": cleaned}
    except Exception as e:
        return {"cleaned_text": f"错误: {str(e)}"}
```

## 字符串截断

```python
def main(text: str, max_len: int = 100) -> dict:
    try:
        if not isinstance(text, str) or not text:
            return {"short_text": ""}

        if not isinstance(max_len, int) or max_len <= 0:
            max_len = 100

        if len(text) <= max_len:
            return {"short_text": text}
        return {"short_text": text[:max_len] + "..."}
    except Exception as e:
        return {"short_text": f"错误: {str(e)}"}
```

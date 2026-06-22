# 正则提取模式

适用：

- 输入是文本
- 目标是提取邮箱、手机号、URL、日期、金额等模式化字段

输出约束：

- 返回字段名优先按用户指定
- 如果用户没有明确指定，才默认使用 `result`
- 单值提取和多值提取要分清
- 多个匹配结果默认去重后返回
- 默认返回原生数组或对象

## 常用正则模式

| 用途 | 模式 |
|------|------|
| 邮箱 | `r'[\w\.-]+@[\w\.-]+\.\w+'` |
| 手机号 | `r'1[3-9]\d{9}'` |
| URL | `r'https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+'` |
| 日期 | `r'\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?'` |
| 金额 | `r'[¥￥]?\s*\d{1,3}(?:,\d{3})*(?:\.\d+)?元'` |
| 中文 | `r'[\u4e00-\u9fff]+'` |

## 基础提取

```python
def main(text: str, pattern: str = r'[\w\.-]+@[\w\.-]+\.\w+') -> dict:
    try:
        import re

        if not isinstance(text, str) or not text.strip():
            return {"matches": [], "count": 0}

        matches = re.findall(pattern, text)
        unique = list(dict.fromkeys(matches))
        return {
            "matches": unique,
            "count": len(unique)
        }
    except Exception as e:
        return {"matches": [], "error": f"错误: {str(e)}"}
```

## 多模式提取

```python
def main(text: str) -> dict:
    try:
        import re

        if not isinstance(text, str) or not text.strip():
            return {"contacts": {"emails": [], "phones": [], "urls": []}}

        patterns = {
            "emails": r'[\w\.-]+@[\w\.-]+\.\w+',
            "phones": r'1[3-9]\d{9}',
            "urls": r'https?://[^\s]+'
        }

        result = {}
        for name, pattern in patterns.items():
            matches = re.findall(pattern, text)
            result[name] = list(dict.fromkeys(matches))

        return {"contacts": result}
    except Exception as e:
        return {"contacts": {}, "error": f"错误: {str(e)}"}
```

## 提取并返回结构化数据

```python
def main(text: str) -> dict:
    try:
        import re

        if not isinstance(text, str) or not text.strip():
            return {"extracted_data": {"amounts": [], "dates": []}}

        money_pattern = r'([¥￥]?\s*\d{1,3}(?:,\d{3})*(?:\.\d+)?元)'
        amounts = re.findall(money_pattern, text)

        date_pattern = r'(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)'
        dates = re.findall(date_pattern, text)

        return {
            "extracted_data": {
                "amounts": amounts,
                "dates": dates
            }
        }
    except Exception as e:
        return {"extracted_data": {}, "error": f"错误: {str(e)}"}
```

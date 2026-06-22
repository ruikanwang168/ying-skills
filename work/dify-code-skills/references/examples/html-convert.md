# HTML 转 Markdown 示例

适用：

- 输入是简单 HTML 文本
- 目标是提取正文并转成基础 Markdown
- 不追求完整 HTML 语义保留

输出特点：

- 返回字段名可按用户节点配置调整
- 下面示例使用 `markdown_content` 作为返回字段
- 适合轻量内容转换，不适合复杂富文本还原

```python
def main(html_content: str) -> dict:
    try:
        import re
        from html.parser import HTMLParser

        if not isinstance(html_content, str) or not html_content.strip():
            return {"markdown_content": ""}

        class MdConverter(HTMLParser):
            def __init__(self):
                super().__init__()
                self.result = ""
                self.skip_tags = {"script", "style"}
                self.skip_depth = 0

            def handle_starttag(self, tag, attrs):
                if tag in self.skip_tags:
                    self.skip_depth += 1
                    return
                if tag == "h1":
                    self.result += "# "
                elif tag == "h2":
                    self.result += "## "
                elif tag == "h3":
                    self.result += "### "

            def handle_endtag(self, tag):
                if tag in self.skip_tags and self.skip_depth > 0:
                    self.skip_depth -= 1
                    return
                if tag in ("h1", "h2", "h3", "p"):
                    self.result += "\n\n"

            def handle_data(self, data):
                if self.skip_depth > 0:
                    return
                self.result += data

        parser = MdConverter()
        parser.feed(html_content)
        markdown = re.sub(r"\n{3,}", "\n\n", parser.result).strip()
        return {"markdown_content": markdown}
    except Exception as e:
        return {"markdown_content": f"错误: {str(e)}"}
```

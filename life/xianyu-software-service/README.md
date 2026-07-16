# 闲鱼软件服务商品策划系统

## 一、系统介绍

### 系统是什么

`xianyu-software-service` 是一个面向 Codex 的闲鱼软件服务商品策划 Skill。

它已经内置 `xianyu_spider` 的 Playwright 搜索能力，可直接搜索闲鱼当前公开的软件服务商品，无需再安装或启动独立爬虫项目。系统筛除源码、毕设、教程、资料、外挂等污染或高风险内容，再根据多条合格样本中共有的客户场景、痛点、功能词和标题结构，原创生成可用于闲鱼发布的商品策划方案。

系统适用于以下方向：

- 办公自动化和表格处理。
- 进销存、会员、订单、库存等管理系统。
- 小程序、前端、后端和系统定制。
- AI 编程工具和业务自动化。
- 需求分析、原型梳理和软件方案设计。

### 解决的问题

#### 1. 数据来源固定为内置采集脚本

本系统只读取 Skill 内置采集脚本返回的本次闲鱼搜索样本，用站内商品表达作为选题依据，不调用通用网页搜索或其他联网来源补充数据。采集失败或样本不足时会明确停止，不使用外部资料兜底。

#### 2. 软件服务搜索结果污染严重

闲鱼搜索结果中经常混入源码包、毕设代做、教程、自动发货资料和高风险服务。本系统会对样本分类和去噪，避免把污染流量误判为真实服务需求。

#### 3. 直接模仿竞品容易同质化

系统不复制某一条商品文案，而是综合多条合格样本，提炼共有的流量入口词、人群、场景、痛点和功能，再结合用户的真实能力生成差异化商品。

#### 4. AI 生成的文案结构容易失控

系统将每个商品固定为“纯标题 + 适用人群 + 痛点分析 + 功能介绍 + 售后服务 + 自我介绍”的结构，并用校验脚本检查模块数量和顺序。

#### 5. 文案和主图需要分开反复处理

系统会根据每个商品的定位生成独立主图提示词，再调用 OpenAI 兼容的图像 API 生成对应的 PNG 主图，保存到同一交付目录。

### 系统工作流程

1. 根据服务主题组合闲鱼搜索词。
2. 调用 Skill 内置的 `collect_xianyu_samples.py` 获取当前公开商品。
3. 对样本进行分类、筛选和去噪。
4. 归纳真实场景、客户痛点、功能词和标题结构。
5. 生成默认 3 个有实质差异的商品选题和完整文案。
6. 校验文案格式、真实性和风险内容。
7. 为每个商品生成独立主图。
8. 统一保存调研、样本、文案、提示词和图片。

### 最终产出

```text
outputs/YYYY-MM-DD-主题/
├── 市场调研.md
├── 闲鱼原始样本.json
├── 商品文案.md
└── assets/
    ├── 商品主图-01.png
    ├── 商品主图-02.png
    ├── 商品主图-03.png
    └── 主图提示词.md
```

本系统只负责调研、选题、文案和主图，不会自动发布商品、联系买家、报价或代表用户作出交易承诺。

## 二、使用说明

### 1. 准备环境

支持 macOS 和 Windows，需要 Python 3.10 或更高版本。只需要安装 `xianyu-software-service/` 一个目录。

macOS：

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install -r xianyu-software-service/requirements.txt
python3 -m playwright install chromium
```

Windows PowerShell：

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r xianyu-software-service\requirements.txt
python -m playwright install chromium
```

### 2. 安装 Skill

将 `xianyu-software-service` 放入 Codex 的 skills 目录，或建立指向当前目录的链接。

macOS：

```bash
mkdir -p ~/.codex/skills
ln -s "/absolute/path/to/xianyu-software-service" \
  ~/.codex/skills/xianyu-software-service
```

Windows CMD：

```bat
mkdir "%USERPROFILE%\.codex\skills"
mklink /J "%USERPROFILE%\.codex\skills\xianyu-software-service" "D:\absolute\path\to\xianyu-software-service"
```

如果 Codex 已经能识别 `$xianyu-software-service`，则不需要重复安装。

### 3. 配置生图 API

直接对 Codex 说：

```text
配置 xianyu-software-service 的生图 API。
```

Codex 会打开 macOS Terminal 或 Windows 命令窗口。请在新窗口中依次输入 API 根地址和 token，输入内容不会回显。

API 根地址应填写不带 `/v1` 的根路径，例如：

```text
https://your-api.example.com/codex
```

脚本会自动请求：

```text
https://your-api.example.com/codex/v1/images/generations
```

API 配置保存在 `xianyu-software-service/.env`，该文件已被 `.gitignore` 排除。不要把 `.env` 或 token 发到聊天中，也不要提交到 Git。

如需修改或删除，直接对 Codex 说：

```text
修改 xianyu-software-service 的生图 API。
```

```text
删除 xianyu-software-service 的生图 API 配置。
```

### 4. 生成商品

在 Codex 中直接描述服务方向和商品数量。

例如：

```text
使用 $xianyu-software-service 搜索闲鱼当前的办公自动化服务，
筛选后给我策划 3 个差异化商品，生成完整文案和独立主图。
```

```text
使用 $xianyu-software-service 调研门店管理、会员管理和库存管理相关商品，
只策划 2 个商品。
```

```text
使用 $xianyu-software-service 为小微企业策划 AI 业务自动化服务商品，
不写价格和工期，强调全国远程沟通。
```

如果首次搜索时打开闲鱼浏览器，请由用户手动完成登录。登录状态默认保存在 Skill 的 `.runtime/playwright-data/` 中，后续自动复用；不要将账号、密码、Cookie 或登录数据发给 Codex，也不要复制该运行目录。

### 5. 查看结果

任务完成后，在当前工作目录的 `outputs/` 中查看结果。

- `市场调研.md`：本次搜索来源、筛选结果和选题依据。
- `闲鱼原始样本.json`：本次采集的原始数据。
- `商品文案.md`：可进一步人工确认后发布的商品文案。
- `assets/`：每个商品对应的主图和生图提示词。

发布前建议再人工确认服务范围、售后承诺和图片文字是否符合自己的实际情况。

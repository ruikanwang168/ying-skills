---
name: pigx-doc
description: "PigX 企业级微服务框架（Spring Boot 3.x + Spring Cloud）的技术文档查询。提供：数据权限控制（DataScope）、缓存使用（Spring Cache/RedisTemplate）、Excel导入导出（EasyExcel）、开发规范、模块架构等信息。当用户询问：(1) PigX 框架的模块结构和功能，(2) 数据权限怎么用，(3) 缓存如何配置，(4) Excel导入导出怎么实现，(5) 业务代码开发规范，(6) 数据��表标准字段时触发。"
license: MIT
---

# PigX 框架文档

## 快速索引

| 问题 | 参考文档 |
| --- | --- |
| 项目有哪些模块？业务代码写在哪？ | `references/architecture.md` |
| DataScope 如何使用？如何跳过数据权限？ | `references/data-permission.md` |
| 缓存过期怎么设置？什么是全局缓存？ | `references/caching.md` |
| Excel导入导出怎么实现？如何处理枚举转换？ | `references/excel.md` |
| Controller/Service 怎么写？表结构有什么规范？ | `references/development-guide.md` |

## 核心原则

所有业务代码只能在 `[业务模块]-server` 模块实现，严禁修改框架模块。

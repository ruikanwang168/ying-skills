# PigX 项目架构

## 核心技术栈

- **Java**: JDK 21
- **框架**: Spring Boot 3.4.3, Spring Cloud 2024.0.0, Spring Cloud Alibaba 2023.0.3.2
- **数据库**: MySQL + MyBatis Plus
- **缓存**: Redis
- **安全**: Spring Security OAuth2
- **工作流**: Flowable 7.0.0
- **定时任务**: Quartz + XXL-Job 3.0.0
- **容器**: Undertow

## 项目模块结构

### 框架模块（禁止修改）

```
├── pigx-common/               # PigX框架公共组件库
│   ├── pigx-common-core       # 核心工具类
│   ├── pigx-common-security   # 安全组件
│   ├── pigx-common-data       # 数据持久化组件
│   ├── pigx-common-feign      # Feign客户端组件
│   ├── pigx-common-log        # 日志组件
│   └── pigx-common-swagger    # API文档组件
│
├── pigx-auth/                 # 认证授权服务
│   └── src/main/java/com/pig4cloud/pigx/auth/
│       ├── PigxAuthApplication.java         # 认证服务启动类
│       ├── config/                          # OAuth2配置
│       ├── endpoint/                        # 认证端点
│       │   ├── ImageCodeEndpoint.java       # 图形验证码端点
│       │   └── PigxTokenEndpoint.java       # 令牌管理端点
│       ├── support/                         # 认证支持组件
│       │   ├── core/                        # 核心认证组件
│       │   ├── filter/                      # 认证过滤器
│       │   ├── handler/                     # 认证处理器
│       │   ├── password/                    # 密码认证
│       │   ├── sms/                         # 短信认证
│       │   └── openapi/                     # OpenAPI认证
│       └── utils/                           # 认证工具类
│
├── pigx-upms/                 # 用户权限管理
│   ├── pigx-upms-api/         # UPMS API接口层
│   │   └── src/main/java/com/pig4cloud/pigx/admin/api/
│   │       ├── constant/                    # 常量定义
│   │       ├── dto/                         # 数据传输对象
│   │       ├── entity/                      # 系统实体类
│   │       │   ├── SysUser.java             # 用户实体
│   │       │   ├── SysRole.java             # 角色实体
│   │       │   ├── SysMenu.java             # 菜单实体
│   │       │   ├── SysDept.java             # 部门实体
│   │       │   └── ...                      # 其他系统实体
│   │       ├── feign/                       # Feign客户端接口
│   │       ├── vo/                          # 视图对象
│   │       └── utils/                       # 工具类
│   └── pigx-upms-biz/         # UPMS 业务逻辑层
│       └── src/main/java/com/pig4cloud/pigx/admin/
│           ├── PigxAdminApplication.java    # UPMS服务启动类
│           ├── config/                      # 配置类
│           ├── controller/                  # 控制器层
│           │   ├── SysUserController.java   # 用户管理控制器
│           │   ├── SysRoleController.java   # 角色管理控制器
│           │   ├── SysMenuController.java   # 菜单管理控制器
│           │   ├── SysDeptController.java   # 部门管理控制器
│           │   └── ...                      # 其他系统控制器
│           ├── handler/                     # 登录处理器
│           ├── mapper/                      # MyBatis映射接口
│           └── service/                     # 服务层
│               └── impl/                    # 服务实现
│
├── pigx-visual/               # 可视化服务
│   ├── pigx-codegen           # 代码生成器
│   ├── pigx-monitor           # Spring Boot Admin监控
│   ├── pigx-xxl-job-admin     # 分布式任务调度
│   ├── pigx-mp-platform       # 微信公众号平台
│   └── pigx-pay-platform      # 支付平台
│
└── pigx-boot/                 # 单体应用启动模块
```

### 业务模块（可开发）

```
└── [业务自定义模块]-server/           # 业务自定义模块 (所有业务代码在此实现)
    ├── [业务自定义模块]-server-api/   # API接口定义模块
    └── [业务自定义模块]-server-biz/   # 业务逻辑实现模块
```

## 包结构约定

### 标准模块包结构
```
com.pig4cloud.pigx.{模块名}/
├── controller/     # 控制器层
├── service/        # 服务层
├── mapper/         # 数据访问层
├── entity/         # 实体类
├── dto/           # 数据传输对象
└── config/        # 配置类
```

### 企业数据模块包结构
```
com.zszc.enterprise.platform/
├── controller/
├── service/
├── mapper/
└── entity/
```

## MyBatis 配置

- Mapper文件位置: `classpath*:/mapper/*Mapper.xml`
- 实体类扫描: 各模块的entity包
- 主键策略: 数据库自增

## 重要约束

1. **框架模块禁令**: 除 `[业务自定义模块]-server` 外的所有模块为PigX框架自带，**严禁随意修改**
2. **业务代码限制**: 所有业务逻辑必须在 `[业务自定义模块]-server` 模块内实现
3. **包结构规范**: 严格遵循现有包结构，新增功能应放置在相应的包下
4. **配置文件管理**: 业务相关配置只能修改 `[业务自定义模块]-server` 模块的配置文件

## 注意事项

- **JDK版本**: 项目使用JDK 21，请确保开发环境版本一致
- **Maven Profile**: 开发时建议使用boot profile，生产环境使用cloud profile
- **配置加密**: 使用jasypt对敏感配置进行加密
- **日志配置**: 使用logback-spring.xml配置日志输出
- **容器选择**: 默认使用Undertow容器，已排除Tomcat依赖
- **代码扫描**: 单体应用启动类已配置扫描 `com.pig4cloud.pigx` 和 `com.zszc.enterprise.platform` 包

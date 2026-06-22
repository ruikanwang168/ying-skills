# PigX 开���规范指南

## 业务代码开发原则

**核心原则**: 所有业务代码只能在 `[业务自定义模块]-server` 模块中实现，严禁修改 PigX 框架模块。

## 新增业务功能流程

### 1. API 设计
在 `[业务自定义模块]-server-api` 中定义：
- entity（实体类）
- dto（数���传输对象）
- req（请求对象）
- resp（响应对象）
- enums（枚举）

### 2. 数据访问层
在 `[业务自定义模块]-server-biz/mapper` 中创建：
- Mapper 接口
- XML 映射文件

### 3. 业务逻辑层
在 `[业务自定义模块]-server-biz/service` 中创建：
- Service 接口
- 实现类（impl）

### 4. 控制器层
在 `[业务自定义模块]-server-biz/controller` 中创建 Controller 类

### 5. 配置管理
在 `[业务自定义模块]-server-biz/config` 中添加相关配置类

## 代码模板

### Controller 示例

```java
@RestController
@RequestMapping("/api/enterprise")
@Api(tags = "企业数据API")
public class CompanyInfoController {

    @Autowired
    private CompanyMainDataService companyMainDataService;

    @GetMapping("/list")
    @ApiOperation("分页查询企业列表")
    public R getCompanyList(Page page, CompanyMainDataDTO dto) {
        return R.ok(companyMainDataService.page(page, dto));
    }

    @GetMapping("/{id}")
    @ApiOperation("查询企业详情")
    public R getCompanyById(@PathVariable Long id) {
        return R.ok(companyMainDataService.getById(id));
    }
}
```

### Service 接口示例

```java
public interface CompanyMainDataService extends IService<CompanyMainData> {

    /**
     * 分页查询企业数据
     *
     * @param page 分页对象
     * @param dto  查询条件
     * @return 分页结果
     */
    IPage<CompanyMainData> page(Page page, CompanyMainDataDTO dto);
}
```

### Service 实现示例

```java
@Service
public class CompanyMainDataServiceImpl
    extends ServiceImpl<CompanyMainDataMapper, CompanyMainData>
    implements CompanyMainDataService {

    @Override
    public IPage<CompanyMainData> page(Page page, CompanyMainDataDTO dto) {
        LambdaQueryWrapper<CompanyMainData> wrapper = new LambdaQueryWrapper<>();
        // 构建查询条件
        wrapper.like(StringUtils.isNotBlank(dto.getName()),
                     CompanyMainData::getName, dto.getName());
        return baseMapper.selectPage(page, wrapper);
    }
}
```

### Mapper 接口示例

```java
@Mapper
public interface CompanyMainDataMapper extends PigxBaseMapper<CompanyMainData> {

    /**
     * 自定义查询方法
     *
     * @param page 分页对象
     * @param dto  查询条件
     * @return 分页结果
     */
    IPage<CompanyMainData> selectCustomPage(Page page, CompanyMainDataDTO dto);
}
```

### Mapper XML 示例

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE mapper PUBLIC "-//mybatis.org//DTD Mapper 3.0//EN"
        "http://mybatis.org/dtd/mybatis-3-mapper.dtd">
<mapper namespace="com.pig4cloud.pigx.yourmodule.mapper.CompanyMainDataMapper">

    <resultMap id="BaseResultMap" type="com.pig4cloud.pigx.yourmodule.entity.CompanyMainData">
        <id column="id" property="id"/>
        <result column="name" property="name"/>
        <!-- 其他字段映射 -->
    </resultMap>

    <select id="selectCustomPage" resultMap="BaseResultMap">
        SELECT * FROM your_table_name
        WHERE del_flag = '0'
        <if test="dto.name != null and dto.name != ''">
            AND name LIKE CONCAT('%', #{dto.name}, '%')
        </if>
    </select>

</mapper>
```

## 数据库设计规范

### 表命名规范

- 数据库表以 `[业务自定义前缀]_` 为前缀
- 使用小写字母和下划线
- 表名应能清晰表达其含义

示例：`zszc_company_info`

### 标准表结构模板

```sql
CREATE TABLE `[业务自定义前缀]_xxxx` (
  -- 主键
  `id` bigint(20) NOT NULL COMMENT '主键',

  -- 业务字段
  `field_name` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci
    DEFAULT NULL COMMENT '字段描述',

  -- 标准审计字段（必须包含）
  `create_by` varchar(64) CHARACTER SET utf8 COLLATE utf8_general_ci
    NOT NULL DEFAULT ' ' COMMENT '创建人',
  `create_time` datetime
    DEFAULT NULL COMMENT '创建时间',
  `update_by` varchar(64) CHARACTER SET utf8 COLLATE utf8_general_ci
    NOT NULL DEFAULT ' ' COMMENT '修改人',
  `update_time` datetime
    DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `del_flag` char(1) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci
    DEFAULT '0' COMMENT '删除标志，0未删除，1已删除',
  `tenant_id` bigint(20) unsigned
    DEFAULT NULL COMMENT '租户ID',

  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci COMMENT='表描述';
```

### 必须包含的字段说明

| 字段名 | 类型 | 说明 | 示例 |
| --- | --- | --- | --- |
| `id` | bigint(20) | 主键 | 自增ID |
| `create_by` | varchar(64) | 创建人 | 创建记录的用户ID |
| `create_time` | datetime | 创建时间 | 记录创建时间 |
| `update_by` | varchar(64) | 修改人 | 最后修改记录的用户ID |
| `update_time` | datetime | 更新时间 | 最后修改时间，自动更新 |
| `del_flag` | char(1) | 删除标志 | 0:未删除, 1:已删除 |
| `tenant_id` | bigint(20) | 租户ID | 多租户隔离 |

## 架构分层说明

### API 层 (`[业务自定义模块]-server-api`)
对外接口定义，包含：
- 实体类（Entity）
- 数据传输对象（DTO）
- 请求对象（Request）
- 响应对象（Response）
- 枚举（Enum）
- 常量（Constant）

### 业务层 (`[业务自定义模块]-server-biz`)
具体业务逻辑实现，包含：
- Controller（控制器）
- Service（服务接口）
- Service Impl（服务实现）
- Mapper（数据访问接口）
- Mapper XML（SQL 映射）
- Config（配置类）

### 框架层（其他 pigx 模块）
提供基础设施支持，**禁止修改**

## 数据库操作规范

### 1. 使用 MyBatis Plus 简化 CRUD

```java
// 查询单个
CompanyMainData company = companyMainDataService.getById(id);

// 查询列表
List<CompanyMainData> list = companyMainDataService.list();

// 条件查询
LambdaQueryWrapper<CompanyMainData> wrapper = new LambdaQueryWrapper<>();
wrapper.eq(CompanyMainData::getStatus, 1);
List<CompanyMainData> list = companyMainDataService.list(wrapper);

// 分页查询
Page<CompanyMainData> page = new Page<>(1, 10);
IPage<CompanyMainData> result = companyMainDataService.page(page);
```

### 2. 复杂查询使用自定义 Mapper

对于复杂的查询，建议在 Mapper XML 中编写 SQL：

```xml
<select id="selectByComplexCondition" resultMap="BaseResultMap">
    SELECT
        a.*,
        b.name as dept_name
    FROM
        table_a a
    LEFT JOIN table_b b ON a.dept_id = b.id
    WHERE
        a.del_flag = '0'
        AND b.status = 1
</select>
```

### 3. 使用 Lombok 简化实体类

```java
@Data
@TableName("zszc_company_info")
public class CompanyMainData {

    @TableId(type = IdType.AUTO)
    private Long id;

    @TableField("name")
    private String name;

    @TableField("create_by")
    private String createBy;

    @TableField("create_time")
    private LocalDateTime createTime;

    @TableField("update_by")
    private String updateBy;

    @TableField("update_time")
    private LocalDateTime updateTime;

    @TableField("del_flag")
    @TableLogic
    private String delFlag;

    @TableField("tenant_id")
    private Long tenantId;
}
```

## 集成外部系统

### 企业数据中台 SDK 集成

项目已集成企业数据中台 SDK：

```xml
<dependency>
    <groupId>com.zszc.interfaceintegration</groupId>
    <artifactId>data-interface-external-sdk</artifactId>
    <version>1.0.1-SNAPSHOT</version>
</dependency>
```

## 开发注意事项

1. **JDK 版本**: 项目使用 JDK 21
2. **代码扫描**: 单体应用启动类已配置扫描 `com.pig4cloud.pigx` 和 `com.zszc.enterprise.platform` 包
3. **Maven Profile**: 开发时建议使用 boot profile，生产环境使用 cloud profile
4. **配置加密**: 使用 jasypt 对敏感配置进行加密
5. **日志配置**: 使用 logback-spring.xml 配置日志输出
6. **容器选择**: 默认使用 Undertow 容器

## 代码审查清单

在提交代码前，请检查：

- [ ] 是否只在业务模块中修改代码
- [ ] 数据库表是否包含所有标准审计字段
- [ ] Mapper 是否继承了正确的基类（PigxBaseMapper）
- [ ] 实体类是否使用了正确的注解（@TableName, @TableId 等）
- [ ] 是否使用了数据权限控制（如需要）
- [ ] 是否需要缓存支持
- [ ] 代码是否符合包结构规范
- [ ] 是否有多余的注释或 TODO

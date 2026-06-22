# PigX 数据权限使用指南

## 概述

PigX 框架提供了强大的数据权限控制功能，通过 MyBatis-Plus 扩展实现基于角色的数据访问权限控制。

## 基本使用

### 1. 使用 MyBatis-Plus 的扩展方法

业务中的 Mapper 需要继承 `PigxBaseMapper`，从而可以直接使用以下扩展方法实现数据权限控制：

#### 可用方法

- `SelectListByScope(DataScope.of())`: 根据数据权限范围，查询符合条件的数据列表
- `SelectPageByScope(DataScope.of())`: 分页查询符合数据权限条件的数据
- `SelectCountByScope(DataScope.of().func(DataScopeFuncEnum.COUNT))`: 使用聚合函数 count，返回符合数据权限条件的数据条目数

#### 代码示例

```java
// 查询符合数据权限的数据列表
List<YourEntity> list = yourMapper.SelectListByScope(DataScope.of());

// 分页查询数据
Page<YourEntity> page = yourMapper.SelectPageByScope(DataScope.of());

// 使用聚合函数 count 查询
int count = yourMapper.SelectCountByScope(DataScope.of().func(DataScopeFuncEnum.COUNT));
```

### 2. 自定义 SQL 方法（基于 XML）

通过 Mapper 自定义 XML 可以实现灵活的数据查询。传递一个空的 `DataScope` 对象作为查询参数，即可根据当前用户的角色自动应用数据权限过滤规则。

#### Mapper 接口

```java
/**
 * 分页查询用户信息（含有角色信息）
 *
 * @param page    分页对象
 * @param userDTO 参数列表
 * @param dataScope 数据权限对象
 * @return
 */
IPage<UserVO> getUserVosPage(Page page, UserDTO userDTO, DataScope dataScope);
```

#### Service 实现

```java
@Override
public IPage getUsersWithRolePage(Page page, UserDTO userDTO) {
    return baseMapper.getUserVosPage(page, userDTO, DataScope.of());
}
```

#### Mapper XML

```xml
<select id="getUserVosPage" resultMap="baseResultMap">
    SELECT
        u.*,
        d.name dept_name
    FROM
        sys_user u
        LEFT JOIN sys_dept d ON d.dept_id = u.dept_id
</select>
```

**注意**：mapper.xml SQL 正常写，不要考虑数据权限，系统会自动处理。

## 高级用法

### 1. 跳过数据权限

在某些情况下，可能需要跳过数据权限控制。例如：用户关联角色设置的虽然是子级权限，但需要该用户能够查询全部的数据。

```java
DataScope dataScope = new DataScope();
// 根据逻辑动态设置跳过
dataScope.setSkip(true);
List<YourEntity> list = yourMapper.SelectListByScope(dataScope);
```

### 2. 连表查询的数据权限

**注意**：MyBatis-Plus-Join 不支持连表查询的数据权限控制。

对于需要进行连表查询的复杂 SQL，建议通过 XML 自定义 SQL 实现。对于较为复杂的查询场景，推荐直接在 XML 中编写 SQL，以便灵活控制数据权限逻辑。

### 3. 自定义数据权限规则

当系统提供的默认数据权限规则（全部、本级、本级及子级等）无法满足特定业务需求时，可以通过自定义 `DataScope` 对象参数来实现更灵活的数据过滤控制。

当手动设置了 `DataScope` 对象的部门列表时，系统将优先使用提供的过滤条件，而不再应用角色默认的数据权限策略。

```java
DataScope dataScope = new DataScope();
// 根据业务规则拼接 deptIdList
dataScope.setDeptList(List.of(1, 2, 3));
return baseMapper.selectPageByScope(page, wrapper, dataScope);
```

## 常见场景

### 场景 1：普通查询（应用数据权限）

```java
// 自动应用当前用户的数据权限规则
List<CompanyInfo> list = companyInfoMapper.SelectListByScope(DataScope.of());
```

### 场景 2：管理员查询全部数据（跳过权限）

```java
// 管理员可以查看所有数据
DataScope dataScope = new DataScope();
if (currentUser.isAdmin()) {
    dataScope.setSkip(true);
}
List<CompanyInfo> list = companyInfoMapper.SelectListByScope(dataScope);
```

### 场景 3：自定义权限范围

```java
// 只查询特定部门的数据
DataScope dataScope = new DataScope();
List<Long> allowedDeptIds = getAllowedDeptIds();
dataScope.setDeptList(allowedDeptIds);
List<CompanyInfo> list = companyInfoMapper.SelectListByScope(dataScope);
```

## 注意事项

1. **Mapper 继承**: 必须继承 `PigxBaseMapper` 才能使用数据权限扩展方法
2. **连表查询**: MyBatis-Plus-Join 不支持数据权限，请使用 XML
3. **性能考虑**: 复杂的自定义权限规则可能影响查询性能
4. **测试覆盖**: 不同的数据权限规则需要充分测试，确保权限控制正确

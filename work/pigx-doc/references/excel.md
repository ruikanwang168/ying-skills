# Excel 导入导出使用指南

## 概述

PigX 的 `common-excel` 模块基于 EasyExcel 实现 Excel 的读写。

EasyExcel 是一个基于 Java 的简单、省内存的读写 Excel 的开源项目。在尽可能节约内存的情况下支持读写百 M 的 Excel。64M 内存 1 分钟内读取 75M(46W 行 25 列)的 Excel。

## 引入依赖

```xml
<!-- excel 导入导出 -->
<dependency>
  <groupId>com.pig4cloud</groupId>
  <artifactId>pigx-common-excel</artifactId>
</dependency>
```

## 定义导入导出实体

使用 `@ExcelProperty` 注解标注 Excel 列名，支持 JSR303 校验注解。

```java
public class UserExcelVO {

    @ExcelProperty("用户编号")
    private Integer userId;

    @NotBlank(message = "用户名不能为空")
    @ExcelProperty("用户名")
    private String username;
}
```

> EasyExcel 支持的注解参考：https://www.yuque.com/easyexcel/doc/write

## Excel 导出

### 后端代码

Controller 接口直接返回 List 集合即可，接口上需要声明 `@ResponseExcel` 注解。

```java
@ResponseExcel
@GetMapping("/export")
public List<UserExcelVO> export(UserDTO userDTO) {
    return userService.listUser(userDTO);
}
```

### 前端代码

#### 1. 定义导出按钮

```html
<template slot="menuLeft">
  <el-button
    class="filter-item"
    plain
    type="primary"
    size="small"
    icon="el-icon-download"
    @click="exportExcel">
    导出
  </el-button>
</template>
```

#### 2. 实现导出方法

`downBlobFile` 已定义为全局方法，可以直接引用。

```javascript
exportExcel() {
  this.downBlobFile("/admin/user/export", this.searchForm, "user.xlsx");
}
```

#### 3. 参数说明

| 参数     | 示例               | 描述               |
| -------- | ------------------ | ------------------ |
| url      | /admin/user/export | 请求后端的接口地址 |
| params   | this.searchForm    | 查询参数           |
| filename | user.xlsx          | 下载后的文件名称   |

## Excel 导入

### 后端代码

#### 1. 接收导入数据

使用 `@RequestExcel` 注解接收 Excel 数据，`BindingResult` 用来获取校验失败结果。

```java
@PostMapping("/import")
public R importUser(@RequestExcel List<UserExcelVO> excelVOList,
                    BindingResult bindingResult) {
    return userService.importUser(excelVOList, bindingResult);
}
```

#### 2. 处理校验结果

获取校验结果，把不合法数据返回前端回显原因。包括两种不合法：
- **JSR303 通用校验**：如 `@NotBlank` 等注解校验失败
- **个性化校验**：业务逻辑自定义的校验

```java
List<ErrorMessage> errorMessageList =
    (List<ErrorMessage>) bindingResult.getTarget();

if (CollUtil.isNotEmpty(errorMessageList)) {
    return R.failed(errorMessageList);
}

// 校验通过，执行业务逻辑
return userService.saveBatch(excelVOList);
```

### 前端代码

#### 1. 定义导入按钮

```html
<template slot="menuLeft">
  <el-button
    class="filter-item"
    plain
    type="primary"
    size="small"
    icon="el-icon-upload"
    @click="$refs.excelUpload.show()">
    导入
  </el-button>
</template>
```

#### 2. 引入 ExcelUpload 组件

```javascript
import ExcelUpload from "/@/components/upload/excel";
```

```html
<!-- excel 模板导入 -->
<excel-upload
  ref="excelUpload"
  title="用户信息导入"
  url="/admin/user/import"
  temp-url="/admin/sys-file/excel-temp/user.xlsx"
  @refreshDataList="refreshChange">
</excel-upload>
```

#### 3. 组件参数说明

| 参数     | 示例                                  | 描述                                                         |
| -------- | ------------------------------------- | ------------------------------------------------------------ |
| ref      | excelUpload                           | 固定值，和导入按钮的 ref 绑定值保持一致                       |
| title    | 用户信息导入                          | 弹出框标题                                                   |
| url      | /admin/user/import                    | 后台接口地址                                                 |
| temp-url | /admin/sys-file/excel-temp/user.xlsx | 导入模板下载地址，模板放在 upms 模块的 resources 目录下 |

## 常见问题

### 1. 枚举、字典如何处理

**场景**：导出 Excel 时需要将数据库中的代码值转换为可读的显示值。

例如：
- 数据库存储 `0`/`1`，Excel 中显示为 `否`/`是`
- 数据库存储状态码 `1`/`2`/`3`，Excel 中显示为 `待审核`/`已通过`/`已拒绝`

**解决方案**：创建专门用于 Excel 导出的 DTO，在转换过程中手动处理枚举映射。

#### 示例代码

**数据库实体类**：

```java
@Data
public class User {
    private Long id;
    private String username;
    private Integer gender;   // 数据库：0-女，1-男
    private Integer status;   // 数据库：1-启用，0-禁用
}
```

**Excel 导出专用 DTO**：

```java
@Data
public class UserExcelDTO {
    @ExcelProperty("用户ID")
    private Long id;

    @ExcelProperty("用户名")
    private String username;

    @ExcelProperty("性别")
    private String genderName;  // Excel 中显示：男/女

    @ExcelProperty("状态")
    private String statusName;  // Excel 中显示：启用/禁用
}
```

**转换逻辑**：

```java
public List<UserExcelDTO> convertToExcelDTO(List<User> users) {
    return users.stream()
        .map(user -> {
            UserExcelDTO dto = new UserExcelDTO();
            dto.setId(user.getId());
            dto.setUsername(user.getUsername());

            // 性别转换
            dto.setGenderName(user.getGender() == 1 ? "男" : "女");

            // 状态转换
            dto.setStatusName(user.getStatus() == 1 ? "启用" : "禁用");

            return dto;
        })
        .collect(Collectors.toList());
}
```

### 2. 导出的 Excel 文件损坏

**问题**：下载的 Excel 模板无法打开，提示文件损坏。

**原因**：Maven 在打包时对 Excel 文件进行了字符过滤，导致文件损坏。

**解决方案**：在 pom.xml 中配置资源过滤，排除 Excel 文件。

```xml
<build>
    <resources>
        <resource>
            <directory>src/main/resources</directory>
            <filtering>true</filtering>
            <excludes>
                <exclude>**/*.xlsx</exclude>
                <exclude>**/*.xls</exclude>
            </excludes>
        </resource>
        <resource>
            <directory>src/main/resources</directory>
            <filtering>false</filtering>
            <includes>
                <include>**/*.xlsx</include>
                <include>**/*.xls</include>
            </includes>
        </resource>
    </resources>
</build>
```

## 代码参考

可以参考用户管理模块的导入导出功能实现：
- Controller: `SysUserController`
- Service: `SysUserService`
- Excel DTO: `UserExcelVO`
- 前端页面: 用户管理页面

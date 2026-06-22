# PigX 缓存使用指南

## 概述

PigX 框架对 Spring Cache 进行了扩展，支持缓存过期、区分租户和全局缓存等操作。

## Spring Cache 使用

### 1. 自动引入

当引入 `pigx-common-data` 模块时，会自动引入扩展版本的 Spring Cache。

### 2. 缓存过期支持

通过在原有的 Spring Cache 的 `value` 属性后增加 `#过期时间` 来设置缓存过期时间。

#### 基本语法

```java
@Cacheable(value = VALUE_NAME#TTL, key = "#PARAMS")
```

#### 示例：设置过期时间为 2 秒

```java
@Cacheable(value = "USER#2", key = "#userId")
public User getUserById(String userId) {
    return userMapper.selectById(userId);
}
```

#### 更多示例

```java
// 缓存 60 秒
@Cacheable(value = "USER#60", key = "#userId")

// 缓存 10 分钟 (600 秒)
@Cacheable(value = "PRODUCT#600", key = "#productId")

// 缓存 1 小时 (3600 秒)
@Cacheable(value = "CONFIG#3600", key = "#configKey")
```

### 3. 缓存清除

使用 `@CacheEvict` 注解可以清除缓存。

#### 删除指定 key 的缓存

```java
@CacheEvict(value = "USER", key = "#userId")
public void updateUser(String userId, UserDTO userDTO) {
    // 更新用户操作
}
```

#### 删除某个缓存名称下的所有缓存

```java
@CacheEvict(value = "USER", allEntries = true)
public void clearUserCache() {
    // 清除所有用户缓存
}
```

### 4. 全局缓存

PigX 对 Spring Cache 进行了租户隔离处理：

#### 默认行为（租户隔离）

A 租户有一个 CacheName 为 XXX。
B 租户有一个 CacheName 为 XXX。

在多租户情况下会自动为每个租户隔离缓存，例如：
- A 租户的 XXX 缓存保存为 `A:XXX`
- B 租户的 XXX 缓存保存为 `B:XXX`

#### 全局缓存（不区分租户）

如果特定缓存不需要区分租户（比如某些功能对于所有租户的查询结果是一致的），只需要在 CacheName 上增加 `gl:` 前缀即可。

```java
@Cacheable(value = "gl:tenant_details")
public List<TenantDetail> getAllTenantDetails() {
    // 所有租户共享此缓存
}
```

#### 示例对比

```java
// 租户隔离缓存（默认）
@Cacheable(value = "USER#60", key = "#userId")
// 实际缓存：tenantId123:USER::userId123

// 全局缓存（gl: 前缀）
@Cacheable(value = "gl:system_config#3600", key = "#configKey")
// 实际缓存：gl:system_config::configKey123
```

## RedisTemplate 使用

除了使用 Spring Cache 注解，PigX 也支持 RedisTemplate，可以直接注入使用。

### 1. 注入 RedisTemplate

```java
@Autowired
private RedisTemplate<String, Object> redisTemplate;
```

### 2. 常用操作

#### 字符串操作

```java
// 设置字符串
redisTemplate.opsForValue().set("key", "value");

// 设置带过期时间的值（60秒）
redisTemplate.opsForValue().set("key", "value", 60, TimeUnit.SECONDS);

// 获取值
String value = (String) redisTemplate.opsForValue().get("key");

// 删除键
redisTemplate.delete("key");

// 判断键是否存在
boolean exists = redisTemplate.hasKey("key");
```

#### Hash 操作

```java
// 设置 Hash 值
redisTemplate.opsForHash().put("hashKey", "field", "value");

// 获取 Hash 值
Object fieldValue = redisTemplate.opsForHash().get("hashKey", "field");

// 获取所有 Hash 值
Map<Object, Object> entries = redisTemplate.opsForHash().entries("hashKey");

// 删除 Hash 字段
redisTemplate.opsForHash().delete("hashKey", "field1", "field2");
```

#### List 操作

```java
// 右侧插入
redisTemplate.opsForList().rightPush("listKey", "value");

// 左侧弹出
String listValue = (String) redisTemplate.opsForList().leftPop("listKey");

// 获取列表范围
List<Object> range = redisTemplate.opsForList().range("listKey", 0, 10);
```

#### Set 操作

```java
// 添加元素
redisTemplate.opsForSet().add("setKey", "value1", "value2");

// 获取所有元素
Set<Object> members = redisTemplate.opsForSet().members("setKey");

// 判断元素是否存在
boolean isMember = redisTemplate.opsForSet().isMember("setKey", "value1");
```

### 3. 注意事项

1. **租户隔离**: RedisTemplate 操作不会自动进行租户隔离，需要手动在 key 前加上租户标识
2. **Key 命名规范**: 建议使用统一的命名规范，例如：`业务:模块:功能:id`
3. **序列化问题**: 操作复杂数据结构时注意序列化问题
4. **不要封装工具类**: RedisTemplate 已经足够简单，不要自己再封装 Util

## 使用建议

### 选择使用方式

| 场景 | 推荐方式 | 原因 |
| --- | --- | --- |
| 方法级缓存 | Spring Cache 注解 | 声明式，代码简洁 |
| 复杂缓存逻辑 | RedisTemplate | 编程式，更灵活 |
| 需要租户隔离 | Spring Cache（默认） | 自动处理 |
| 全局共享数据 | Spring Cache（gl:前缀） | 明确语义 |
| 复杂数据结构 | RedisTemplate | 直接操作 |

### Key 命名建议

```java
// 推荐：使用冒号分隔的层次结构
"USER:PROFILE:123"
"PRODUCT:DETAIL:456"
"CONFIG:SYSTEM:TIMEZONE"

// 不推荐：扁平化或无意义命名
"123"
"user_profile_cache"
"temp"
```

### 过期时间建议

```java
// 短期缓存（秒级）
@Cacheable(value = "CODE#300")  // 5分钟

// 中期缓存（分钟级）
@Cacheable(value = "USER#1800") // 30分钟

// 长期缓存（小时级）
@Cacheable(value = "CONFIG#7200") // 2小时
```

## 常见问题

### Q: 如何清空所有缓存？

```java
@CacheEvict(value = "YOUR_CACHE", allEntries = true)
public void clearAllCache() {
    // 清空 YOUR_CACHE 下的所有缓存
}
```

### Q: 如何调试缓存？

```java
// 在 application.yml 中启用日志
logging:
  level:
    org.springframework.cache: DEBUG
```

### Q: RedisTemplate 和 Spring Cache 可以混用吗？

可以。Spring Cache 用于方法级缓存，RedisTemplate 用于复杂操作，两者互不影响。

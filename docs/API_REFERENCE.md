# 📚 API参考文档

## 概述

飞书日报生成机器人提供RESTful API接口，支持日报生成、支付管理、用户管理等功能。

## 基础信息

### 根路径
```
GET /
```
返回服务基本信息。

**响应示例**:
```json
{
  "service": "飞书日报生成机器人",
  "version": "1.0.0",
  "status": "running",
  "timestamp": "2024-01-01T12:00:00"
}
```

### 健康检查
```
GET /api/health
```
检查服务健康状态。

**响应示例**:
```json
{
  "status": "healthy",
  "database": "connected",
  "timestamp": "2024-01-01T12:00:00"
}
```

## 日报相关API

### 生成日报
```
POST /api/generate-daily-report
```
根据群聊消息生成日报。

**请求头**:
```
Content-Type: application/json
```

**请求体**:
```json
{
  "chat_id": "oc_xxxxxxxxxxxxxx",
  "date": "2024-01-01",
  "user_ids": ["ou_xxxxxxxx", "ou_yyyyyyyy"],
  "template_id": "template_default"
}
```

**字段说明**:
- `chat_id` (必填): 飞书群聊ID
- `date` (可选): 日报日期，默认当天
- `user_ids` (可选): 指定用户ID列表，默认所有用户
- `template_id` (可选): 日报模板ID，默认使用默认模板

**响应示例** (成功):
```json
{
  "success": true,
  "report_id": "REPORT_20240101120000_oc_xxxx",
  "message_count": 156,
  "user_count": 23,
  "doc_url": "https://your-feishu-domain.feishu.cn/docx/doc_xxxxxxxx",
  "preview": "# 📊 团队日报 - 2024年01月01日\n\n## 📈 概览..."
}
```

**响应示例** (失败):
```json
{
  "detail": "生成日报失败: 群聊不存在或无权限"
}
```

**HTTP状态码**:
- `200`: 成功
- `400`: 请求参数错误
- `403`: 无权限
- `500`: 服务器内部错误

### 列出日报
```
GET /api/reports
```
列出已生成的日报记录。

**查询参数**:
- `chat_id` (可选): 按群聊ID筛选
- `limit` (可选): 返回数量限制，默认10

**请求示例**:
```
GET /api/reports?chat_id=oc_xxxxxxxx&limit=5
```

**响应示例**:
```json
{
  "success": true,
  "reports": [
    {
      "report_id": "REPORT_20240101120000_oc_xxxx",
      "chat_id": "oc_xxxxxxxx",
      "date": "2024-01-01",
      "user_count": 23,
      "message_count": 156,
      "created_at": "2024-01-01T12:00:00"
    }
  ],
  "count": 1
}
```

## 支付相关API

### 创建支付订单
```
POST /api/create-payment
```
创建支付订单，返回微信收款码。

**请求体**:
```json
{
  "user_id": "ou_xxxxxxxx",
  "plan_type": "single",
  "amount": 99.0
}
```

**字段说明**:
- `user_id` (必填): 用户ID
- `plan_type` (必填): 套餐类型，`single`(单次)或`monthly`(包月)
- `amount` (必填): 金额，必须与套餐定价一致

**响应示例**:
```json
{
  "success": true,
  "order_id": "ORDER_20240101120000_ou_xxxx",
  "user_id": "ou_xxxxxxxx",
  "amount": 99.0,
  "plan_type": "single",
  "wechat_qr_url": "https://example.com/wechat-qr.png",
  "message": "请扫描二维码支付 99.0元"
}
```

### 支付回调
```
POST /api/payment-callback
```
处理支付平台回调，更新订单状态。

**请求体**:
```json
{
  "order_id": "ORDER_20240101120000_ou_xxxx",
  "status": "success",
  "transaction_id": "TX_123456789",
  "amount": 99.0,
  "timestamp": "2024-01-01T12:05:00"
}
```

**字段说明**:
- `order_id` (必填): 订单ID
- `status` (必填): 支付状态，`success`或`failed`
- `transaction_id` (可选): 支付平台交易ID
- `amount` (可选): 实际支付金额
- `timestamp` (可选): 支付时间

**响应示例** (成功):
```json
{
  "success": true,
  "order_id": "ORDER_20240101120000_ou_xxxx",
  "user_id": "ou_xxxxxxxx",
  "plan_type": "single",
  "expires_at": null,
  "message": "支付成功，服务已开通"
}
```

**响应示例** (失败):
```json
{
  "success": false,
  "error": "订单不存在或已处理"
}
```

## 飞书事件回调

### 事件回调
```
POST /api/feishu/event
```
处理飞书平台推送的事件。

**请求头**:
- `x-lark-request-timestamp`: 时间戳
- `x-lark-request-nonce`: 随机数
- `x-lark-signature`: 签名

**请求体** (URL验证):
```json
{
  "challenge": "test_challenge_123",
  "token": "test_token",
  "type": "url_verification"
}
```

**响应示例** (URL验证):
```json
{
  "challenge": "test_challenge_123"
}
```

**请求体** (消息事件):
```json
{
  "schema": "2.0",
  "header": {
    "event_id": "f79884f1eac**********",
    "event_type": "im.message.receive_v1",
    "create_time": "1603377297000000",
    "token": "test_token",
    "app_id": "cli_xxxxxxxx",
    "tenant_key": "xxxxxxxx"
  },
  "event": {
    "sender": {
      "sender_id": {
        "union_id": "on_xxxxxxxx",
        "user_id": "ou_xxxxxxxx",
        "open_id": "ou_xxxxxxxx"
      },
      "sender_type": "user",
      "tenant_key": "xxxxxxxx"
    },
    "message": {
      "message_id": "om_xxxxxxxx",
      "root_id": "om_xxxxxxxx",
      "parent_id": "om_xxxxxxxx",
      "create_time": "1603377297000000",
      "chat_id": "oc_xxxxxxxx",
      "chat_type": "group",
      "message_type": "text",
      "content": "{\"text\":\"test message\"}"
    }
  }
}
```

**响应示例** (消息事件):
```json
{
  "code": 0,
  "msg": "success",
  "data": {
    "message_id": "om_xxxxxxxx",
    "processed": true
  }
}
```

## 错误处理

### 错误响应格式
```json
{
  "detail": "错误描述信息"
}
```

### 常见错误码
- `400`: 请求参数错误
- `401`: 未授权
- `403`: 禁止访问
- `404`: 资源不存在
- `422`: 请求验证失败
- `429`: 请求过于频繁
- `500`: 服务器内部错误
- `503`: 服务不可用

## 速率限制

### 默认限制
- 每个IP: 100请求/分钟
- 每个用户: 50请求/分钟
- 日报生成: 10次/天/用户

### 响应头
- `X-RateLimit-Limit`: 限制数量
- `X-RateLimit-Remaining`: 剩余数量
- `X-RateLimit-Reset`: 重置时间戳

## 数据格式

### 日期时间格式
- API请求/响应: ISO 8601格式 (`YYYY-MM-DDTHH:MM:SS`)
- 数据库存储: UTC时间戳

### 金额格式
- 单位: 人民币元
- 精度: 小数点后2位
- 示例: `99.00`, `299.00`

### ID格式
- 订单ID: `ORDER_YYYYMMDDHHMMSS_RANDOM`
- 日报ID: `REPORT_YYYYMMDDHHMMSS_CHATID`
- 飞书ID: 飞书平台标准格式

## 版本控制

### API版本
当前版本: `v1`

### 版本升级
- 向后兼容的修改: 不改变版本号
- 不兼容的修改: 升级主版本号
- 废弃的接口: 标记为`deprecated`

## 测试环境

### 测试端点
```
GET /api/test/health
```
测试环境健康检查。

### 模拟数据
测试环境提供模拟的飞书数据和支付回调。

---

**最后更新**: 2024-01-01  
**版本**: 1.0.0  
**冷酷提醒**: API设计以简洁高效为目标，不支持复杂查询和高级功能。
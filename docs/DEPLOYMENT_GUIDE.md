# 🚀 部署指南

## 概述

本文档提供飞书日报生成机器人的完整部署指南，确保在4小时内完成部署并开始收费。

## 部署时间线

### 目标时间线
- **01:30前**: 完成核心功能开发 ✅
- **01:45前**: 完成本地测试
- **02:00前**: 部署到Vercel
- **02:15前**: 开始收费接单

## 环境要求

### 系统要求
- **操作系统**: Windows 10+/macOS 10.15+/Linux
- **Python版本**: 3.8+
- **Node.js版本**: 16+ (仅用于Vercel CLI)
- **磁盘空间**: 至少100MB

### 网络要求
- 稳定的互联网连接
- 能够访问飞书开放平台
- 能够访问Vercel

## 本地开发环境设置

### 1. Python环境
```bash
# 检查Python版本
python --version

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 2. 数据库初始化
```bash
# 创建数据目录
mkdir -p data logs

# 初始化数据库
python -c "from src.main import init_database; init_database()"
```

### 3. 环境变量配置
```bash
# 复制示例文件
cp .env.example .env

# 编辑配置文件
# 使用文本编辑器打开 .env 文件，填入以下配置：
```

## 飞书应用配置

### 1. 创建飞书应用
1. 访问 [飞书开放平台](https://open.feishu.cn/)
2. 使用企业账号登录
3. 点击"创建企业自建应用"
4. 填写应用信息：
   - 应用名称: 日报生成机器人
   - 应用描述: 自动生成团队日报的机器人
   - 应用图标: 可选

### 2. 获取应用凭证
在应用管理页面获取以下信息，填入 `.env` 文件：
```
FEISHU_APP_ID=cli_xxxxxxxxxxxxxxx
FEISHU_APP_SECRET=xxxxxxxxxxxxxxxxxxxxxxxx
FEISHU_VERIFICATION_TOKEN=xxxxxxxxxxxxxxxx
FEISHU_ENCRYPT_KEY=xxxxxxxxxxxxxxxx
```

### 3. 配置应用权限
在"权限管理"页面添加以下权限：
- **消息与群组**
  - `im:message` - 接收和发送消息
  - `im:chat` - 获取群聊信息
- **云文档**
  - `docx:document` - 创建和编辑文档
- **通讯录**
  - `contact:user.base:readonly` - 获取用户基本信息

### 4. 配置事件订阅
1. 进入"事件订阅"页面
2. 填写请求地址URL:
   ```
   https://your-app.vercel.app/api/feishu/event
   ```
3. 填写Verification Token (与 `.env` 文件一致)
4. 添加订阅事件:
   - `im.message.receive_v1` - 接收消息

### 5. 发布应用
1. 创建1.0.0版本
2. 填写版本说明
3. 选择可用范围
4. 申请发布并等待审核

## Vercel部署

### 1. 注册Vercel账号
1. 访问 [Vercel官网](https://vercel.com/)
2. 使用GitHub账号注册
3. 完成邮箱验证

### 2. 安装Vercel CLI
```bash
# 全局安装
npm install -g vercel

# 验证安装
vercel --version
```

### 3. 项目配置
```bash
# 进入项目目录
cd D:\openclaw\public\code\feishu-daily-report-bot

# 初始化Vercel项目
vercel init

# 选择配置
# - 框架: Other
# - 项目名称: feishu-daily-report-bot
# - 目录: . (当前目录)
```

### 4. 环境变量配置
在Vercel控制台配置环境变量：
1. 进入项目设置
2. 选择"Environment Variables"
3. 添加所有 `.env` 文件中的变量
4. 注意：`DATABASE_PATH` 需要改为Vercel兼容的路径

### 5. 部署项目
```bash
# 预览部署
vercel

# 生产部署
vercel --prod
```

### 6. 获取部署URL
部署完成后，Vercel会提供访问URL：
```
https://feishu-daily-report-bot.vercel.app
```

## 支付配置

### 1. 微信收款码
1. 准备个人微信收款码
2. 上传到稳定图床（推荐imgur或sm.ms）
3. 获取永久链接
4. 配置到环境变量:
   ```
   WECHAT_PAY_QR_URL=https://i.imgur.com/your-qrcode.png
   ```

### 2. 支付回调配置
1. 在Vercel部署后获取回调URL:
   ```
   https://feishu-daily-report-bot.vercel.app/api/payment-callback
   ```
2. 如果需要，配置支付平台回调地址

## 测试部署

### 1. 健康检查
```bash
# 使用curl测试
curl https://feishu-daily-report-bot.vercel.app/api/health

# 预期响应
{"status":"healthy","database":"connected","timestamp":"..."}
```

### 2. 功能测试
```bash
# 测试创建订单
curl -X POST https://feishu-daily-report-bot.vercel.app/api/create-payment \
  -H "Content-Type: application/json" \
  -d '{"user_id":"test_user","plan_type":"single","amount":99.0}'

# 测试列出日报
curl https://feishu-daily-report-bot.vercel.app/api/reports
```

### 3. 飞书集成测试
1. 在飞书搜索"日报生成机器人"
2. 添加机器人到群聊
3. 发送测试消息
4. 验证机器人响应

## 生产环境检查清单

### 配置检查
- [ ] 飞书应用凭证已配置
- [ ] 环境变量已设置
- [ ] 数据库路径可写
- [ ] 支付二维码URL有效

### 权限检查
- [ ] 飞书应用权限已开通
- [ ] 事件订阅已配置
- [ ] 应用已发布

### 服务检查
- [ ] Vercel部署成功
- [ ] 健康检查通过
- [ ] 数据库可访问
- [ ] 飞书API可调用

### 安全检查
- [ ] 敏感信息已加密
- [ ] 访问日志开启
- [ ] 错误处理完善
- [ ] 备份策略就绪

## 监控与维护

### 1. 日志查看
```bash
# Vercel日志
vercel logs

# 本地日志
tail -f logs/app.log
```

### 2. 性能监控
- Vercel Analytics
- 自定义健康检查
- 用户行为日志

### 3. 定期维护
- 每日数据库备份
- 每周日志清理
- 每月依赖更新

## 故障排除

### 常见问题

#### 1. 飞书消息无法接收
```bash
# 检查事件订阅配置
# 验证回调URL可访问
# 检查应用权限状态
```

#### 2. 日报生成失败
```bash
# 检查数据库连接
# 验证群聊权限
# 查看错误日志
```

#### 3. 支付回调失败
```bash
# 检查回调URL配置
# 验证订单状态
# 检查支付金额
```

#### 4. Vercel部署失败
```bash
# 检查环境变量
# 验证Python版本
# 查看构建日志
```

### 紧急恢复步骤
1. 检查Vercel部署状态
2. 查看应用日志
3. 重启服务
4. 联系技术支持

## 扩展部署

### 多环境部署
```bash
# 开发环境
vercel --env development

# 测试环境  
vercel --env staging

# 生产环境
vercel --prod
```

### 自定义域名
1. 在Vercel控制台添加域名
2. 配置DNS解析
3. 等待SSL证书签发

### CDN配置
1. 启用Vercel Edge Network
2. 配置缓存策略
3. 监控CDN性能

## 成本估算

### 免费资源
- Vercel: 免费套餐
- 飞书API: 免费额度
- GitHub: 代码托管
- SQLite: 本地数据库

### 潜在成本
- 自定义域名: $15/年
- Vercel Pro: $20/月 (可选)
- 专业支持: 按需

### 收益预测
- 保守: 1,093元/月
- 乐观: 2,485元/月
- 利润率: 100%

## 成功指标

### 技术指标
- 部署成功率: 100%
- 服务可用性: >99.5%
- 响应时间: <500ms
- 错误率: <1%

### 商业指标
- 首日收入: >0元
- 7日留存率: >30%
- 付费转化率: >5%
- 用户满意度: >4/5

---

**部署完成时间**: 目标02:00前  
**开始收费时间**: 目标02:15前  
**预期首日收入**: 497-2,485元  
**冷酷提醒**: 7天内无收入自动下架，不浪费任何资源。
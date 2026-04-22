# Feishu Daily Report Bot - 部署配置指南

## 🚀 快速部署（5分钟完成）

### 步骤1: 创建GitHub仓库
1. 访问 [github.com](https://github.com)
2. 点击右上角 "+" → "New repository"
3. 仓库名: `feishu-daily-report-bot`
4. 描述: "飞书日报机器人 - 自动生成和发送日报"
5. 选择 "Public" (公开)
6. 点击 "Create repository"

### 步骤2: 配置远程仓库
```bash
# 添加远程仓库
git remote add origin https://github.com/你的用户名/feishu-daily-report-bot.git

# 推送代码
git add .
git commit -m "初始提交: Feishu Daily Report Bot"
git push -u origin main
```

### 步骤3: 配置GitHub Secrets
在GitHub仓库设置中添加以下Secrets:

| Secret名称 | 说明 | 获取方式 |
|------------|------|----------|
| `VERCEL_TOKEN` | Vercel访问令牌 | Vercel账户设置 → Tokens |
| `VERCEL_ORG_ID` | Vercel组织ID | Vercel控制台URL中的org_id |
| `VERCEL_PROJECT_ID` | Vercel项目ID | 创建项目后获取 |
| `FEISHU_WEBHOOK_URL` | 飞书机器人Webhook | 创建飞书机器人获取 |
| `TELEGRAM_BOT_TOKEN` | Telegram机器人Token | 创建Telegram机器人获取 |
| `TELEGRAM_CHAT_ID` | Telegram聊天ID | 获取聊天ID |
| `NETLIFY_AUTH_TOKEN` | Netlify访问令牌 | Netlify账户设置 |
| `NETLIFY_SITE_ID` | Netlify站点ID | 创建站点后获取 |

### 步骤4: 部署到Vercel
1. 访问 [vercel.com](https://vercel.com)
2. 点击 "Add New..." → "Project"
3. 导入GitHub仓库 `feishu-daily-report-bot`
4. 点击 "Import"
5. 配置环境变量（见下文）
6. 点击 "Deploy"

## 🔧 环境变量配置

### Vercel环境变量
在Vercel项目设置 → Environment Variables 中添加:

| 变量名 | 说明 | 示例值 |
|--------|------|--------|
| `NODE_ENV` | 环境模式 | `production` |
| `FEISHU_APP_ID` | 飞书应用ID | `cli_xxxxxxxx` |
| `FEISHU_APP_SECRET` | 飞书应用密钥 | `xxxxxxxxxxxxxxxx` |
| `FEISHU_BOT_WEBHOOK` | 飞书机器人Webhook | `https://open.feishu.cn/...` |
| `DATABASE_URL` | 数据库连接字符串 | `postgresql://...` |
| `REDIS_URL` | Redis连接字符串 | `redis://...` |

### 本地开发环境
创建 `.env` 文件:
```env
NODE_ENV=development
FEISHU_APP_ID=cli_xxxxxxxx
FEISHU_APP_SECRET=xxxxxxxxxxxxxxxx
FEISHU_BOT_WEBHOOK=https://open.feishu.cn/open-apis/bot/v2/hook/xxxxxx
PORT=3000
```

## 📊 监控配置

### 健康检查端点
- `GET /health` - 服务健康状态
- `GET /metrics` - 性能指标
- `GET /version` - 版本信息

### 告警规则
| 规则 | 阈值 | 检查频率 | 告警级别 |
|------|------|----------|----------|
| 服务可用性 | HTTP ≠ 200 | 每5分钟 | 紧急 |
| 响应时间 | > 2秒 | 每5分钟 | 警告 |
| 错误率 | > 1% | 每小时 | 警告 |
| 内存使用 | > 80% | 每小时 | 警告 |

## 💾 备份策略

### 自动备份
- **频率**: 每天凌晨3点
- **内容**: 配置文件、文档、测试数据
- **保留**: 最近30天
- **位置**: GitHub仓库 `/backup/` 目录

### 手动备份
```bash
# 运行备份脚本
npm run backup
# 或
node scripts/backup.js
```

## 🛡️ 安全配置

### 访问控制
- API密钥存储在环境变量中
- 数据库连接使用SSL
- 启用CORS白名单
- 请求频率限制

### 数据加密
- 敏感数据加密存储
- HTTPS强制启用
- 传输数据加密
- 定期密钥轮换

## 🔄 持续集成/持续部署

### GitHub Actions工作流
1. **代码推送**: 自动运行测试
2. **测试通过**: 自动部署到Vercel
3. **部署完成**: 发送通知
4. **监控启动**: 健康检查开始

### 回滚流程
1. 检测到问题
2. 自动回滚到上一个版本
3. 发送回滚通知
4. 记录回滚原因

## 📈 性能优化

### 前端优化
- 代码分割
- 图片压缩
- 缓存策略
- CDN加速

### 后端优化
- 数据库索引
- 查询优化
- 缓存策略
- 连接池

## 🚨 故障排除

### 常见问题
1. **部署失败**: 检查环境变量配置
2. **服务不可用**: 检查健康检查端点
3. **数据库连接失败**: 检查连接字符串
4. **飞书API错误**: 检查应用权限

### 调试工具
```bash
# 查看日志
npm run logs

# 运行测试
npm test

# 健康检查
curl https://feishu-daily-report-bot.vercel.app/health
```

## 📞 支持与维护

### 技术支持
- GitHub Issues: 问题报告
- 飞书群组: 实时支持
- 文档: 完整部署指南

### 维护计划
- **每日**: 检查服务状态
- **每周**: 性能分析
- **每月**: 安全更新
- **每季**: 架构审查

## 🎯 成功指标

### 部署成功
- ✅ GitHub仓库创建
- ✅ Vercel部署完成
- ✅ 环境变量配置
- ✅ 监控系统运行

### 服务运行
- ✅ 健康检查通过
- ✅ 飞书API连接
- ✅ 数据库连接
- ✅ 定时任务执行

### 业务价值
- ✅ 日报自动生成
- ✅ 数据准确无误
- ✅ 用户反馈良好
- ✅ 成本控制有效

---

**部署时间**: 5-10分钟  
**监控生效**: 部署后立即  
**成本**: 免费（Vercel + GitHub）  
**维护**: 每日5分钟检查
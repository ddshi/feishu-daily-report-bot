#!/usr/bin/env python3
"""
飞书日报生成机器人 - 核心服务
冷酷无情，快速变现
"""

import os
import sqlite3
import json
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, Request, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import pandas as pd
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 数据模型
class DailyReportRequest(BaseModel):
    """日报生成请求"""
    chat_id: str = Field(..., description="飞书群聊ID")
    date: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d"), description="日报日期")
    user_ids: Optional[List[str]] = Field(None, description="指定用户ID列表")
    template_id: Optional[str] = Field(None, description="日报模板ID")

class PaymentRequest(BaseModel):
    """支付请求"""
    user_id: str = Field(..., description="用户ID")
    plan_type: str = Field(..., description="套餐类型: single/monthly")
    amount: float = Field(..., description="金额")

class ReportTemplate(BaseModel):
    """日报模板"""
    name: str = Field(..., description="模板名称")
    sections: List[str] = Field(..., description="日报章节")
    format: str = Field(default="markdown", description="格式: markdown/docx")

# 数据库初始化
def init_database():
    """初始化SQLite数据库"""
    db_path = os.getenv("DATABASE_PATH", "./data/daily_report.db")
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 用户表
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        open_id TEXT UNIQUE,
        user_id TEXT,
        name TEXT,
        department TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # 订单表
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id TEXT UNIQUE,
        user_id TEXT,
        amount REAL,
        plan_type TEXT,
        status TEXT DEFAULT 'pending',
        wechat_qr_url TEXT,
        paid_at TIMESTAMP,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # 日报记录表
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS daily_reports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        report_id TEXT UNIQUE,
        chat_id TEXT,
        date TEXT,
        user_count INTEGER,
        message_count INTEGER,
        report_content TEXT,
        doc_token TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # 消息记录表
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS chat_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        message_id TEXT UNIQUE,
        chat_id TEXT,
        user_id TEXT,
        content TEXT,
        msg_type TEXT,
        created_time TIMESTAMP,
        collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    conn.commit()
    conn.close()
    
    return db_path

# 初始化数据库
DB_PATH = init_database()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    print("🚀 飞书日报机器人启动中...")
    yield
    # 关闭时执行
    print("🛑 飞书日报机器人关闭中...")

# 创建FastAPI应用
app = FastAPI(
    title="飞书日报生成机器人",
    description="冷酷无情，快速变现的日报生成服务",
    version="1.0.0",
    lifespan=lifespan
)

# 飞书API客户端
class FeishuClient:
    """飞书API客户端"""
    
    def __init__(self):
        self.app_id = os.getenv("FEISHU_APP_ID")
        self.app_secret = os.getenv("FEISHU_APP_SECRET")
        self.base_url = "https://open.feishu.cn/open-apis"
        self.access_token = None
        self.token_expires_at = None
        
    async def get_access_token(self) -> str:
        """获取访问令牌"""
        if self.access_token and self.token_expires_at and datetime.now() < self.token_expires_at:
            return self.access_token
            
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/auth/v3/tenant_access_token/internal",
                json={"app_id": self.app_id, "app_secret": self.app_secret}
            )
            
            if response.status_code == 200:
                data = response.json()
                self.access_token = data.get("tenant_access_token")
                expire = data.get("expire", 7200)
                self.token_expires_at = datetime.now() + timedelta(seconds=expire - 300)  # 提前5分钟刷新
                return self.access_token
            else:
                raise HTTPException(status_code=500, detail="获取飞书访问令牌失败")
    
    async def get_chat_messages(self, chat_id: str, start_time: str, end_time: str) -> List[Dict]:
        """获取群聊消息"""
        token = await self.get_access_token()
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/im/v1/messages",
                params={
                    "container_id_type": "chat",
                    "container_id": chat_id,
                    "start_time": start_time,
                    "end_time": end_time,
                    "page_size": 100
                },
                headers={"Authorization": f"Bearer {token}"}
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get("data", {}).get("items", [])
            else:
                print(f"获取消息失败: {response.status_code}, {response.text}")
                return []
    
    async def get_chat_members(self, chat_id: str) -> List[Dict]:
        """获取群聊成员"""
        token = await self.get_access_token()
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/im/v1/chats/{chat_id}/members",
                headers={"Authorization": f"Bearer {token}"}
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get("data", {}).get("items", [])
            else:
                print(f"获取成员失败: {response.status_code}, {response.text}")
                return []
    
    async def create_document(self, title: str, content: str) -> Optional[str]:
        """创建飞书文档"""
        token = await self.get_access_token()
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/docx/v1/documents",
                json={
                    "title": title,
                    "folder_token": os.getenv("FEISHU_FOLDER_TOKEN", "")
                },
                headers={"Authorization": f"Bearer {token}"}
            )
            
            if response.status_code == 200:
                data = response.json()
                doc_token = data.get("data", {}).get("document", {}).get("document_id")
                
                # 写入内容
                if doc_token:
                    await self.write_document_content(doc_token, content)
                    return doc_token
            return None
    
    async def write_document_content(self, doc_token: str, content: str):
        """写入文档内容"""
        token = await self.get_access_token()
        
        # 这里简化处理，实际需要按飞书文档API格式
        # 实际开发中需要调用文档块API
        pass

# 初始化飞书客户端
feishu_client = FeishuClient()

# 日报生成器
class DailyReportGenerator:
    """日报生成器"""
    
    @staticmethod
    def analyze_messages(messages: List[Dict]) -> Dict:
        """分析消息数据"""
        if not messages:
            return {"total": 0, "by_user": {}, "by_type": {}, "keywords": []}
        
        df = pd.DataFrame(messages)
        
        # 按用户统计
        user_stats = df['sender']['id'].value_counts().to_dict()
        
        # 按消息类型统计
        type_stats = df['msg_type'].value_counts().to_dict()
        
        # 提取关键词（简化版）
        keywords = []
        for msg in messages:
            if msg.get('content'):
                text = json.loads(msg['content']).get('text', '')
                if len(text) > 10:
                    keywords.extend(text.split()[:5])
        
        return {
            "total": len(messages),
            "by_user": user_stats,
            "by_type": type_stats,
            "keywords": list(set(keywords))[:10]
        }
    
    @staticmethod
    def generate_report(chat_info: Dict, message_stats: Dict, date: str) -> str:
        """生成日报内容"""
        report_date = datetime.strptime(date, "%Y-%m-%d").strftime("%Y年%m月%d日")
        
        report = f"""# 📊 团队日报 - {report_date}

## 📈 概览
- **统计日期**: {report_date}
- **群聊名称**: {chat_info.get('name', '未知群聊')}
- **活跃成员数**: {len(message_stats.get('by_user', {}))}人
- **总消息数**: {message_stats.get('total', 0)}条

## 👥 成员活跃度
"""
        
        # 添加成员活跃度
        for user_id, count in list(message_stats.get('by_user', {}).items())[:10]:
            report += f"- 用户 {user_id[:8]}...: {count}条消息\n"
        
        report += f"""
## 💬 消息类型分布
"""
        
        # 添加消息类型分布
        for msg_type, count in message_stats.get('by_type', {}).items():
            type_name = {
                "text": "文本消息",
                "image": "图片",
                "file": "文件",
                "audio": "语音"
            }.get(msg_type, msg_type)
            report += f"- {type_name}: {count}条\n"
        
        report += f"""
## 🔑 今日关键词
{', '.join(message_stats.get('keywords', []))}

## 📝 总结
今日团队沟通活跃，共产生{message_stats.get('total', 0)}条消息。
建议：继续保持高效沟通，重点关注核心议题。

---
*生成时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}*
*Powered by 飞书日报机器人*"""
        
        return report

# API路由
@app.get("/")
async def root():
    """根路径"""
    return {
        "service": "飞书日报生成机器人",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/api/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "database": "connected" if os.path.exists(DB_PATH) else "disconnected",
        "timestamp": datetime.now().isoformat()
    }

@app.post("/api/generate-daily-report")
async def generate_daily_report(request: DailyReportRequest, background_tasks: BackgroundTasks):
    """生成日报"""
    try:
        # 获取今日消息
        today = datetime.now().strftime("%Y-%m-%d")
        start_time = f"{today}T00:00:00+08:00"
        end_time = f"{today}T23:59:59+08:00"
        
        # 异步获取消息
        messages = await feishu_client.get_chat_messages(
            request.chat_id, start_time, end_time
        )
        
        # 获取群聊信息
        members = await feishu_client.get_chat_members(request.chat_id)
        
        # 分析消息
        stats = DailyReportGenerator.analyze_messages(messages)
        
        # 生成日报
        chat_info = {"name": f"群聊 {request.chat_id[:8]}...", "member_count": len(members)}
        report_content = DailyReportGenerator.generate_report(chat_info, stats, request.date)
        
        # 创建飞书文档
        doc_title = f"团队日报 - {request.date}"
        doc_token = await feishu_client.create_document(doc_title, report_content)
        
        # 保存到数据库
        report_id = f"REPORT_{datetime.now().strftime('%Y%m%d%H%M%S')}_{request.chat_id[:8]}"
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO daily_reports (report_id, chat_id, date, user_count, message_count, report_content, doc_token)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            report_id, request.chat_id, request.date,
            len(stats.get('by_user', {})), stats.get('total', 0),
            report_content, doc_token
        ))
        conn.commit()
        conn.close()
        
        return {
            "success": True,
            "report_id": report_id,
            "message_count": stats.get('total', 0),
            "user_count": len(stats.get('by_user', {})),
            "doc_url": f"https://your-feishu-domain.feishu.cn/docx/{doc_token}" if doc_token else None,
            "preview": report_content[:500] + "..." if len(report_content) > 500 else report_content
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成日报失败: {str(e)}")

@app.post("/api/create-payment")
async def create_payment(request: PaymentRequest):
    """创建支付订单"""
    try:
        order_id = f"ORDER_{datetime.now().strftime('%Y%m%d%H%M%S')}_{request.user_id[:8]}"
        wechat_qr_url = os.getenv("WECHAT_PAY_QR_URL", "https://example.com/wechat-qr.png")
        
        # 保存订单
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO orders (order_id, user_id, amount, plan_type, wechat_qr_url)
            VALUES (?, ?, ?, ?, ?)
        """, (order_id, request.user_id, request.amount, request.plan_type, wechat_qr_url))
        conn.commit()
        conn.close()
        
        return {
            "success": True,
            "order_id": order_id,
            "amount": request.amount,
            "plan_type": request.plan_type,
            "wechat_qr_url": wechat_qr_url,
            "message": f"请扫描二维码支付 {request.amount}元"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建订单失败: {str(e)}")

@app.post("/api/payment-callback")
async def payment_callback(request: Request):
    """支付回调"""
    try:
        data = await request.json()
        order_id = data.get("order_id")
        status = data.get("status")
        
        if status == "success":
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE orders SET status = 'paid', paid_at = CURRENT_TIMESTAMP
                WHERE order_id = ?
            """, (order_id,))
            conn.commit()
            conn.close()
            
            # TODO: 发送飞书通知
            
            return {"success": True, "message": "支付成功，服务已开通"}
        else:
            return {"success": False, "message": "支付失败"}
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"处理支付回调失败: {str(e)}")

@app.get("/api/reports")
async def list_reports(chat_id: Optional[str] = None, limit: int = 10):
    """列出日报"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        if chat_id:
            cursor.execute("""
                SELECT report_id, chat_id, date, user_count, message_count, created_at
                FROM daily_reports WHERE chat_id = ? ORDER BY created_at DESC LIMIT ?
            """, (chat_id, limit))
        else:
            cursor.execute("""
                SELECT report_id, chat_id, date, user_count, message_count, created_at
                FROM daily_reports ORDER BY created_at DESC LIMIT ?
            """, (limit,))
        
        rows = cursor.fetchall()
        conn.close()
        
        reports = []
        for row in rows:
            reports.append({
                "report_id": row[0],
                "chat_id": row[1],
                "date": row[2],
                "user_count": row[3],
                "message_count": row[4],
                "created_at": row[5]
            })
        
        return {"success": True, "reports": reports, "count": len(reports)}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取日报列表失败: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
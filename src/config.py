#!/usr/bin/env python3
"""
配置文件
"""

import os
from dotenv import load_dotenv

load_dotenv()

# 飞书配置
FEISHU_APP_ID = os.getenv("FEISHU_APP_ID", "")
FEISHU_APP_SECRET = os.getenv("FEISHU_APP_SECRET", "")
FEISHU_VERIFICATION_TOKEN = os.getenv("FEISHU_VERIFICATION_TOKEN", "")
FEISHU_ENCRYPT_KEY = os.getenv("FEISHU_ENCRYPT_KEY", "")
FEISHU_FOLDER_TOKEN = os.getenv("FEISHU_FOLDER_TOKEN", "")

# 数据库配置
DATABASE_PATH = os.getenv("DATABASE_PATH", "./data/daily_report.db")

# 支付配置
WECHAT_PAY_QR_URL = os.getenv("WECHAT_PAY_QR_URL", "/public/wechat_qr.png")
PAYMENT_CALLBACK_URL = os.getenv("PAYMENT_CALLBACK_URL", "")

# 服务配置
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))
DEBUG = os.getenv("DEBUG", "False").lower() == "true"

# 定价配置
PRICING = {
    "single": 99.0,      # 单次服务
    "monthly": 299.0,    # 包月服务
}

# 日报模板配置
REPORT_TEMPLATES = {
    "default": {
        "name": "默认日报模板",
        "sections": [
            "概览",
            "成员活跃度", 
            "消息类型分布",
            "今日关键词",
            "总结"
        ],
        "format": "markdown"
    },
    "simple": {
        "name": "简洁日报模板",
        "sections": [
            "数据概览",
            "重点消息",
            "明日计划"
        ],
        "format": "markdown"
    }
}

# 消息收集配置
MESSAGE_COLLECTION = {
    "max_messages_per_request": 100,
    "default_days_back": 1,
    "timezone": "Asia/Shanghai"
}

# 验证配置
def validate_config():
    """验证配置是否完整"""
    errors = []
    
    if not FEISHU_APP_ID:
        errors.append("FEISHU_APP_ID 未配置")
    if not FEISHU_APP_SECRET:
        errors.append("FEISHU_APP_SECRET 未配置")
    # WECHAT_PAY_QR_URL 可以使用本地路径，所以不强制验证
    
    return errors

if __name__ == "__main__":
    errors = validate_config()
    if errors:
        print("❌ 配置错误:")
        for error in errors:
            print(f"  - {error}")
    else:
        print("✅ 配置验证通过")
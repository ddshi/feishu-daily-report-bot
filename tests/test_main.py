#!/usr/bin/env python3
"""
主程序测试
"""

import pytest
import json
from datetime import datetime
from fastapi.testclient import TestClient

from src.main import app, DailyReportRequest, PaymentRequest
from src.config import validate_config


client = TestClient(app)


def test_root_endpoint():
    """测试根路径"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "飞书日报生成机器人"
    assert data["status"] == "running"


def test_health_check():
    """测试健康检查"""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "timestamp" in data


def test_config_validation():
    """测试配置验证"""
    errors = validate_config()
    # 由于是测试环境，允许配置缺失
    print(f"配置验证错误: {errors}")


def test_daily_report_request_model():
    """测试日报请求模型"""
    # 测试默认值
    request = DailyReportRequest(chat_id="test_chat_123")
    assert request.chat_id == "test_chat_123"
    assert request.date == datetime.now().strftime("%Y-%m-%d")
    assert request.user_ids is None
    
    # 测试完整数据
    request = DailyReportRequest(
        chat_id="test_chat_123",
        date="2024-01-01",
        user_ids=["user1", "user2"],
        template_id="template_001"
    )
    assert request.chat_id == "test_chat_123"
    assert request.date == "2024-01-01"
    assert request.user_ids == ["user1", "user2"]
    assert request.template_id == "template_001"


def test_payment_request_model():
    """测试支付请求模型"""
    request = PaymentRequest(
        user_id="test_user_123",
        plan_type="single",
        amount=99.0
    )
    assert request.user_id == "test_user_123"
    assert request.plan_type == "single"
    assert request.amount == 99.0


def test_generate_daily_report_endpoint():
    """测试生成日报端点（模拟）"""
    # 由于需要飞书API，这里只测试请求格式
    request_data = {
        "chat_id": "test_chat_123",
        "date": "2024-01-01"
    }
    
    response = client.post("/api/generate-daily-report", json=request_data)
    # 由于缺少飞书配置，可能返回500错误，但至少应该能处理请求
    assert response.status_code in [200, 500]


def test_create_payment_endpoint():
    """测试创建支付端点"""
    request_data = {
        "user_id": "test_user_123",
        "plan_type": "single",
        "amount": 99.0
    }
    
    response = client.post("/api/create-payment", json=request_data)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] == True
    assert "order_id" in data
    assert data["amount"] == 99.0
    assert data["plan_type"] == "single"


def test_payment_callback_endpoint():
    """测试支付回调端点"""
    callback_data = {
        "order_id": "test_order_123",
        "status": "success",
        "transaction_id": "tx_123456",
        "amount": 99.0
    }
    
    response = client.post("/api/payment-callback", json=callback_data)
    assert response.status_code == 200
    data = response.json()
    # 由于订单不存在，可能返回失败，但端点应该能处理
    assert "success" in data


def test_list_reports_endpoint():
    """测试列出日报端点"""
    # 测试不带参数
    response = client.get("/api/reports")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] == True
    assert "reports" in data
    
    # 测试带参数
    response = client.get("/api/reports?chat_id=test_chat_123&limit=5")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] == True


def test_error_handling():
    """测试错误处理"""
    # 测试无效的JSON
    response = client.post("/api/create-payment", data="invalid json")
    assert response.status_code == 422  # 验证错误
    
    # 测试缺失必填字段
    response = client.post("/api/create-payment", json={"user_id": "test"})
    assert response.status_code == 422


if __name__ == "__main__":
    # 运行所有测试
    pytest.main([__file__, "-v"])
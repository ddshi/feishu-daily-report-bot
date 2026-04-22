#!/usr/bin/env python3
"""
支付服务测试
"""

import pytest
import sqlite3
import os
from datetime import datetime, timedelta

from src.payment_service import PaymentService
from src.config import DATABASE_PATH


class TestPaymentService:
    """支付服务测试类"""
    
    def setup_method(self):
        """测试前设置"""
        # 使用测试数据库
        test_db_path = "./data/test_payment.db"
        os.makedirs(os.path.dirname(test_db_path), exist_ok=True)
        
        # 创建测试数据库
        conn = sqlite3.connect(test_db_path)
        cursor = conn.cursor()
        
        # 创建订单表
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
                expires_at TIMESTAMP,
                transaction_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # 创建用户服务表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_services (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT UNIQUE,
                plan_type TEXT,
                expires_at TIMESTAMP,
                active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        conn.close()
        
        # 创建服务实例
        self.service = PaymentService()
        # 临时修改数据库路径
        self.original_db_path = self.service.db_path
        self.service.db_path = test_db_path
        
    def teardown_method(self):
        """测试后清理"""
        # 恢复原始数据库路径
        self.service.db_path = self.original_db_path
        # 删除测试数据库
        test_db_path = "./data/test_payment.db"
        if os.path.exists(test_db_path):
            os.remove(test_db_path)
    
    def test_create_order_success(self):
        """测试成功创建订单"""
        user_id = "test_user_001"
        plan_type = "single"
        
        success, result = self.service.create_order(user_id, plan_type)
        
        assert success == True
        assert "order_id" in result
        assert result["user_id"] == user_id
        assert result["plan_type"] == plan_type
        assert result["amount"] == 99.0
        assert result["wechat_qr_url"] is not None
    
    def test_create_order_invalid_plan(self):
        """测试创建无效套餐类型的订单"""
        user_id = "test_user_002"
        plan_type = "invalid_plan"
        
        success, result = self.service.create_order(user_id, plan_type)
        
        assert success == False
        assert "error" in result
        assert "无效的套餐类型" in result["error"]
    
    def test_process_payment_callback_success(self):
        """测试成功处理支付回调"""
        # 先创建订单
        user_id = "test_user_003"
        plan_type = "monthly"
        success, order_result = self.service.create_order(user_id, plan_type)
        assert success == True
        
        order_id = order_result["order_id"]
        
        # 处理支付回调
        payment_data = {
            "status": "success",
            "transaction_id": "TX_123456789",
            "amount": 299.0
        }
        
        success, result = self.service.process_payment_callback(order_id, payment_data)
        
        assert success == True
        assert result["success"] == True
        assert result["order_id"] == order_id
        assert result["user_id"] == user_id
        assert result["plan_type"] == plan_type
        assert result["expires_at"] is not None
    
    def test_process_payment_callback_failed_status(self):
        """测试处理失败的支付状态"""
        user_id = "test_user_004"
        success, order_result = self.service.create_order(user_id, "single")
        assert success == True
        
        order_id = order_result["order_id"]
        
        payment_data = {
            "status": "failed",
            "transaction_id": "TX_987654321",
            "amount": 99.0
        }
        
        success, result = self.service.process_payment_callback(order_id, payment_data)
        
        assert success == False
        assert "error" in result
        assert "支付状态不是success" in result["error"]
    
    def test_process_payment_callback_order_not_found(self):
        """测试处理不存在的订单"""
        payment_data = {
            "status": "success",
            "transaction_id": "TX_111111",
            "amount": 99.0
        }
        
        success, result = self.service.process_payment_callback("NON_EXISTENT_ORDER", payment_data)
        
        assert success == False
        assert "error" in result
        assert "订单不存在" in result["error"]
    
    def test_check_user_access_no_service(self):
        """测试检查没有服务的用户"""
        user_id = "test_user_no_service"
        
        success, result = self.service.check_user_access(user_id)
        
        assert success == False
        assert "error" in result
        assert "没有有效套餐" in result["error"]
    
    def test_check_user_access_with_valid_service(self):
        """测试检查有有效服务的用户"""
        # 先创建并支付订单
        user_id = "test_user_valid"
        plan_type = "single"
        
        success, order_result = self.service.create_order(user_id, plan_type)
        assert success == True
        
        order_id = order_result["order_id"]
        
        payment_data = {
            "status": "success",
            "transaction_id": "TX_VALID_001",
            "amount": 99.0
        }
        
        success, _ = self.service.process_payment_callback(order_id, payment_data)
        assert success == True
        
        # 检查权限
        success, result = self.service.check_user_access(user_id)
        
        assert success == True
        assert result["has_access"] == True
        assert result["plan_type"] == plan_type
    
    def test_check_user_access_expired_service(self):
        """测试检查已过期服务的用户"""
        user_id = "test_user_expired"
        
        # 直接插入过期服务记录
        conn = sqlite3.connect(self.service.db_path)
        cursor = conn.cursor()
        
        expired_date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("""
            INSERT INTO user_services (user_id, plan_type, expires_at, active)
            VALUES (?, ?, ?, 1)
        """, (user_id, "single", expired_date))
        
        conn.commit()
        conn.close()
        
        # 检查权限
        success, result = self.service.check_user_access(user_id)
        
        assert success == False
        assert "error" in result
        assert "套餐已过期" in result["error"]
    
    def test_get_order_status(self):
        """测试获取订单状态"""
        user_id = "test_user_status"
        success, order_result = self.service.create_order(user_id, "single")
        assert success == True
        
        order_id = order_result["order_id"]
        
        # 获取订单状态
        status = self.service.get_order_status(order_id)
        
        assert status is not None
        assert status["order_id"] == order_id
        assert status["user_id"] == user_id
        assert status["status"] == "pending"
        assert status["amount"] == 99.0
    
    def test_get_order_status_not_found(self):
        """测试获取不存在的订单状态"""
        status = self.service.get_order_status("NON_EXISTENT_ORDER")
        
        assert status is None
    
    def test_get_user_orders(self):
        """测试获取用户订单列表"""
        user_id = "test_user_orders"
        
        # 创建多个订单
        for i in range(3):
            success, _ = self.service.create_order(user_id, "single")
            assert success == True
        
        # 获取订单列表
        orders = self.service.get_user_orders(user_id, limit=5)
        
        assert len(orders) == 3
        for order in orders:
            assert order["user_id"] == user_id
            assert order["amount"] == 99.0
            assert order["plan_type"] == "single"
    
    def test_get_user_orders_empty(self):
        """测试获取空订单列表"""
        user_id = "test_user_no_orders"
        
        orders = self.service.get_user_orders(user_id)
        
        assert len(orders) == 0


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v"])
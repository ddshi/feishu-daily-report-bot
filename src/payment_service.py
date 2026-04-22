#!/usr/bin/env python3
"""
支付服务模块
"""

import sqlite3
import uuid
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple

from .config import DATABASE_PATH, PRICING, WECHAT_PAY_QR_URL


class PaymentService:
    """支付服务"""
    
    def __init__(self):
        self.db_path = DATABASE_PATH
        
    def create_order(self, user_id: str, plan_type: str) -> Tuple[bool, Dict]:
        """创建订单"""
        try:
            if plan_type not in PRICING:
                return False, {"error": f"无效的套餐类型: {plan_type}"}
            
            amount = PRICING[plan_type]
            order_id = f"ORDER_{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:8]}"
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 检查用户是否已有有效套餐
            cursor.execute("""
                SELECT plan_type, expires_at FROM orders 
                WHERE user_id = ? AND status = 'paid' 
                ORDER BY created_at DESC LIMIT 1
            """, (user_id,))
            
            existing = cursor.fetchone()
            if existing:
                plan, expires_at = existing
                if expires_at and datetime.strptime(expires_at, "%Y-%m-%d %H:%M:%S") > datetime.now():
                    return False, {"error": "用户已有有效套餐，请等待过期后再购买"}
            
            # 创建新订单
            cursor.execute("""
                INSERT INTO orders (order_id, user_id, amount, plan_type, wechat_qr_url, status)
                VALUES (?, ?, ?, ?, ?, 'pending')
            """, (order_id, user_id, amount, plan_type, WECHAT_PAY_QR_URL))
            
            conn.commit()
            conn.close()
            
            return True, {
                "order_id": order_id,
                "user_id": user_id,
                "amount": amount,
                "plan_type": plan_type,
                "wechat_qr_url": WECHAT_PAY_QR_URL,
                "message": f"请扫描二维码支付 {amount}元"
            }
            
        except Exception as e:
            return False, {"error": f"创建订单失败: {str(e)}"}
    
    def process_payment_callback(self, order_id: str, payment_data: Dict) -> Tuple[bool, Dict]:
        """处理支付回调"""
        try:
            status = payment_data.get("status")
            transaction_id = payment_data.get("transaction_id")
            paid_amount = payment_data.get("amount")
            
            if status != "success":
                return False, {"error": "支付状态不是success"}
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 获取订单信息
            cursor.execute("""
                SELECT user_id, amount, plan_type FROM orders 
                WHERE order_id = ? AND status = 'pending'
            """, (order_id,))
            
            order = cursor.fetchone()
            if not order:
                return False, {"error": "订单不存在或已处理"}
            
            user_id, expected_amount, plan_type = order
            
            # 验证金额
            if paid_amount and float(paid_amount) != float(expected_amount):
                return False, {"error": f"支付金额不匹配: 期望{expected_amount}, 实际{paid_amount}"}
            
            # 计算过期时间
            expires_at = None
            if plan_type == "monthly":
                expires_at = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S")
            
            # 更新订单状态
            cursor.execute("""
                UPDATE orders SET 
                    status = 'paid', 
                    paid_at = CURRENT_TIMESTAMP,
                    expires_at = ?,
                    transaction_id = ?
                WHERE order_id = ?
            """, (expires_at, transaction_id, order_id))
            
            conn.commit()
            conn.close()
            
            # 激活用户服务
            self._activate_user_service(user_id, plan_type, expires_at)
            
            return True, {
                "success": True,
                "order_id": order_id,
                "user_id": user_id,
                "plan_type": plan_type,
                "expires_at": expires_at,
                "message": "支付成功，服务已开通"
            }
            
        except Exception as e:
            return False, {"error": f"处理支付回调失败: {str(e)}"}
    
    def _activate_user_service(self, user_id: str, plan_type: str, expires_at: Optional[str]):
        """激活用户服务"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 更新或插入用户服务记录
            cursor.execute("""
                INSERT OR REPLACE INTO user_services (user_id, plan_type, expires_at, active)
                VALUES (?, ?, ?, 1)
            """, (user_id, plan_type, expires_at))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"激活用户服务失败: {e}")
    
    def check_user_access(self, user_id: str) -> Tuple[bool, Optional[Dict]]:
        """检查用户访问权限"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 检查有效套餐
            cursor.execute("""
                SELECT plan_type, expires_at FROM user_services 
                WHERE user_id = ? AND active = 1
                ORDER BY created_at DESC LIMIT 1
            """, (user_id,))
            
            service = cursor.fetchone()
            conn.close()
            
            if not service:
                return False, {"error": "用户没有有效套餐"}
            
            plan_type, expires_at = service
            
            # 检查是否过期
            if expires_at:
                expire_date = datetime.strptime(expires_at, "%Y-%m-%d %H:%M:%S")
                if expire_date < datetime.now():
                    return False, {"error": "套餐已过期"}
            
            return True, {
                "plan_type": plan_type,
                "expires_at": expires_at,
                "has_access": True
            }
            
        except Exception as e:
            return False, {"error": f"检查用户权限失败: {str(e)}"}
    
    def get_order_status(self, order_id: str) -> Optional[Dict]:
        """获取订单状态"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT order_id, user_id, amount, plan_type, status, 
                       paid_at, created_at, expires_at
                FROM orders WHERE order_id = ?
            """, (order_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if not row:
                return None
            
            return {
                "order_id": row[0],
                "user_id": row[1],
                "amount": row[2],
                "plan_type": row[3],
                "status": row[4],
                "paid_at": row[5],
                "created_at": row[6],
                "expires_at": row[7]
            }
            
        except Exception as e:
            print(f"获取订单状态失败: {e}")
            return None
    
    def get_user_orders(self, user_id: str, limit: int = 10) -> list:
        """获取用户订单列表"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT order_id, amount, plan_type, status, paid_at, created_at
                FROM orders WHERE user_id = ? 
                ORDER BY created_at DESC LIMIT ?
            """, (user_id, limit))
            
            rows = cursor.fetchall()
            conn.close()
            
            orders = []
            for row in rows:
                orders.append({
                    "order_id": row[0],
                    "amount": row[1],
                    "plan_type": row[2],
                    "status": row[3],
                    "paid_at": row[4],
                    "created_at": row[5]
                })
            
            return orders
            
        except Exception as e:
            print(f"获取用户订单失败: {e}")
            return []


# 使用示例
if __name__ == "__main__":
    service = PaymentService()
    
    # 测试创建订单
    success, result = service.create_order("test_user_123", "single")
    print(f"创建订单: {success}, {result}")
    
    if success:
        # 测试支付回调
        payment_data = {
            "status": "success",
            "transaction_id": "TEST_TX_123456",
            "amount": 99.0
        }
        success, result = service.process_payment_callback(result["order_id"], payment_data)
        print(f"支付回调: {success}, {result}")
        
        # 测试检查权限
        success, result = service.check_user_access("test_user_123")
        print(f"检查权限: {success}, {result}")
#!/usr/bin/env python3
"""
飞书事件处理器
"""

import json
import hashlib
import base64
import time
from typing import Dict, Any, Optional
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend

from .config import FEISHU_VERIFICATION_TOKEN, FEISHU_ENCRYPT_KEY


class FeishuEventHandler:
    """飞书事件处理器"""
    
    def __init__(self):
        self.verification_token = FEISHU_VERIFICATION_TOKEN
        self.encrypt_key = FEISHU_ENCRYPT_KEY
        
    def verify_signature(self, timestamp: str, nonce: str, signature: str) -> bool:
        """验证签名"""
        if not self.verification_token:
            return True  # 如果没有配置token，跳过验证
            
        content = f"{timestamp}{nonce}{self.verification_token}".encode('utf-8')
        expected = hashlib.sha1(content).hexdigest()
        return expected == signature
    
    def decrypt_event(self, encrypted_data: str) -> Optional[Dict]:
        """解密事件数据"""
        if not self.encrypt_key:
            return json.loads(encrypted_data)  # 如果没有加密，直接解析
            
        try:
            # Base64解码
            encrypted_bytes = base64.b64decode(encrypted_data)
            
            # 提取前16字节作为IV
            iv = encrypted_bytes[:16]
            ciphertext = encrypted_bytes[16:]
            
            # 解密
            key = base64.b64decode(self.encrypt_key)
            cipher = Cipher(
                algorithms.AES(key),
                modes.CBC(iv),
                backend=default_backend()
            )
            decryptor = cipher.decryptor()
            padded_plaintext = decryptor.update(ciphertext) + decryptor.finalize()
            
            # 去除PKCS7填充
            unpadder = padding.PKCS7(128).unpadder()
            plaintext = unpadder.update(padded_plaintext) + unpadder.finalize()
            
            return json.loads(plaintext.decode('utf-8'))
            
        except Exception as e:
            print(f"解密失败: {e}")
            return None
    
    def handle_url_verification(self, challenge: str) -> Dict:
        """处理URL验证"""
        return {"challenge": challenge}
    
    def handle_message_event(self, event: Dict) -> Dict:
        """处理消息事件"""
        event_type = event.get("type")
        
        if event_type == "im.message.receive_v1":
            return self._handle_message_receive(event)
        elif event_type == "im.message.message_read_v1":
            return self._handle_message_read(event)
        else:
            return {"code": 0, "msg": "事件类型不支持"}
    
    def _handle_message_receive(self, event: Dict) -> Dict:
        """处理消息接收事件"""
        try:
            message = event.get("message", {})
            sender = event.get("sender", {})
            
            message_id = message.get("message_id")
            chat_id = message.get("chat_id")
            message_type = message.get("message_type")
            content = json.loads(message.get("content", "{}"))
            
            sender_id = sender.get("sender_id", {})
            sender_type = sender_id.get("sender_type")
            user_id = sender_id.get("user_id")
            open_id = sender_id.get("open_id")
            
            print(f"收到消息: message_id={message_id}, chat_id={chat_id}, user_id={user_id}")
            
            # 这里可以添加消息处理逻辑
            # 例如：保存到数据库、触发日报生成等
            
            return {
                "code": 0,
                "msg": "success",
                "data": {
                    "message_id": message_id,
                    "processed": True
                }
            }
            
        except Exception as e:
            print(f"处理消息失败: {e}")
            return {"code": 1, "msg": f"处理失败: {str(e)}"}
    
    def _handle_message_read(self, event: Dict) -> Dict:
        """处理消息已读事件"""
        # 暂时不需要处理
        return {"code": 0, "msg": "success"}
    
    def process_event(self, headers: Dict, body: Dict) -> Dict:
        """处理飞书事件"""
        try:
            # 验证签名
            timestamp = headers.get("x-lark-request-timestamp", "")
            nonce = headers.get("x-lark-request-nonce", "")
            signature = headers.get("x-lark-signature", "")
            
            if not self.verify_signature(timestamp, nonce, signature):
                return {"code": 1, "msg": "签名验证失败"}
            
            # 处理事件
            event = body.get("event", {})
            
            # URL验证
            if "challenge" in body:
                return self.handle_url_verification(body["challenge"])
            
            # 解密事件数据
            if "encrypt" in body:
                decrypted = self.decrypt_event(body["encrypt"])
                if decrypted is None:
                    return {"code": 1, "msg": "解密失败"}
                event = decrypted.get("event", {})
            
            # 处理消息事件
            if event.get("type", "").startswith("im.message"):
                return self.handle_message_event(event)
            
            # 默认返回成功
            return {"code": 0, "msg": "success"}
            
        except Exception as e:
            print(f"处理事件异常: {e}")
            return {"code": 1, "msg": f"处理异常: {str(e)}"}


# 使用示例
if __name__ == "__main__":
    handler = FeishuEventHandler()
    
    # 测试数据
    test_headers = {
        "x-lark-request-timestamp": str(int(time.time())),
        "x-lark-request-nonce": "test_nonce",
        "x-lark-signature": "test_signature"
    }
    
    test_body = {
        "challenge": "test_challenge_123",
        "token": "test_token",
        "type": "url_verification"
    }
    
    result = handler.process_event(test_headers, test_body)
    print(f"测试结果: {result}")
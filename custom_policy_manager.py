import requests
import json
from urllib3.exceptions import InsecureRequestWarning
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from config import WAF_CONFIGS, API_CONFIG

requests.packages.urllib3.disable_warnings(InsecureRequestWarning)

# 配置重试策略
retry_strategy = Retry(
    total=3,
    backoff_factor=1,
    status_forcelist=[429, 500, 502, 503, 504],
)

class CustomPolicyManager:
    def __init__(self):
        self.base_url = None
        self.headers = {
            "Content-Type": "application/json"
        }
        
        # 创建Session并配置重试机制
        self.session = requests.Session()
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        self.session.verify = False


    def switch_challenge(self, site_id, enable=True, level=1, expire=3600, replay=False, negate=False, pattern=None):
        """启用或禁用站点的challenge验证
        Args:
            pattern: 列表类型，每个元素为一个规则字典，包含k、op、v和sub_k属性
                     例如：[[{"k":"uri","op":"has","v":["/api/test"],"sub_k":""}]]
        """
        url = f"{self.base_url}/open/site/challenge"
        data = {
            "enable": enable,
            "id": site_id,
            "level": level,
            "expire": expire,
            "replay": replay,
            "negate": negate,
            "pattern": pattern if pattern is not None else []
        }
        import logging
        logging.info(f"Calling switch_challenge API - site_id: {site_id}, enable: {enable}, pattern: {pattern}")
        response = self.session.put(url, headers=self.headers, json=data, timeout=30)
        response_json = response.json()
        logging.info(f"switch_challenge API response: {response_json}")
        return response_json

    def create_policy(self, name, description, rules):
        """创建新的自定义规则"""
        url = f"{self.base_url}/open/policy"
        data = {
            "name": name,
            "description": description,
            "rules": rules
        }
        response = self.session.post(url, headers=self.headers, json=data, timeout=30)
        return response.json()

    # 在 CustomPolicyManager 类中添加以下方法
    def delete_policy(self, policy_id):
        """删除自定义规则"""
        url = f"{self.base_url}/open/policy"
        params = {"id": policy_id}
        response = self.session.delete(url, headers=self.headers, params=params, timeout=30)
        return response.json()

    def update_policy(self, policy_id, update_data):
        """更新自定义规则"""
        url = f"{self.base_url}/open/policy"
        data = {
            "id": policy_id,
            **update_data
        }
        response = self.session.put(url, headers=self.headers, json=data, timeout=30)
        return response.json()

    def switch_policy(self, site_id, enable=True):
        """启用或禁用站点的策略
        Args:
            site_id: 站点ID
            enable: True表示启用，False表示禁用
        Returns:
            API响应结果
        """
        url = f"{self.base_url}/open/site/policy"
        data = {
            "enable": enable,
            "id": site_id
        }
        response = self.session.put(url, headers=self.headers, json=data, timeout=30)
        return response.json()

    def switch_policy_by_id(self, policy_id, enable=True):
        """启用或禁用指定策略ID的策略
        Args:
            policy_id: 策略ID
            enable: True表示启用，False表示禁用
        Returns:
            API响应结果
        """
        url = f"{self.base_url}/open/policy/switch"
        data = {
            "id": policy_id,
            "is_enabled": enable
        }
        import logging
        logging.info(f"Calling switch_policy_by_id API - policy_id: {policy_id}, enable: {enable}")
        
        try:
            response = self.session.put(url, headers=self.headers, json=data, timeout=30)
            response.raise_for_status()
            
            # 检查响应内容类型
            content_type = response.headers.get('content-type', '')
            if 'application/json' in content_type:
                try:
                    response_json = response.json()
                    logging.info(f"switch_policy_by_id API response: {response_json}")
                    return response_json
                except json.JSONDecodeError as e:
                    logging.error(f"JSON解析失败 - policy_id: {policy_id}, response_text: {response.text[:200]}, error: {str(e)}")
                    return {
                        "status": "error",
                        "message": f"JSON解析失败: {str(e)}",
                        "response_text": response.text[:200]
                    }
            else:
                # 非JSON响应，返回文本内容
                logging.info(f"switch_policy_by_id API response (text): {response.text[:200]}")
                return {
                    "status": "success",
                    "message": "策略开关操作成功",
                    "response_text": response.text[:200]
                }
                
        except requests.exceptions.RequestException as e:
            logging.error(f"策略开关操作失败 - policy_id: {policy_id}, error: {str(e)}")
            return {
                "status": "error",
                "message": f"请求失败: {str(e)}"
            }

    def get_policy_detail(self, policy_id):
        """获取策略详情
        Args:
            policy_id: 策略ID
        Returns:
            API响应结果
        """
        url = f"{self.base_url}/open/policy/detail"
        data = {"id": policy_id}
        
        try:
            response = self.session.get(url, headers=self.headers, json=data, timeout=30)
            response.raise_for_status()
            
            # 检查响应内容类型
            content_type = response.headers.get('content-type', '')
            if 'application/json' in content_type:
                try:
                    response_json = response.json()
                    return response_json
                except json.JSONDecodeError as e:
                    logging.error(f"JSON解析失败 - policy_id: {policy_id}, response_text: {response.text[:200]}, error: {str(e)}")
                    return {
                        "status": "error",
                        "message": f"JSON解析失败: {str(e)}",
                        "response_text": response.text[:200]
                    }
            else:
                return {
                    "status": "success",
                    "message": "获取策略详情成功",
                    "response_text": response.text[:200]
                }
                
        except requests.exceptions.RequestException as e:
            logging.error(f"获取策略详情失败 - policy_id: {policy_id}, error: {str(e)}")
            return {
                "status": "error",
                "message": f"请求失败: {str(e)}"
            }

    def configure_chaos(self, site_id, html_encryption=True, html_fast_decryption=False, 
                       img_encryption=False, is_enabled=True, js_encryption=False, 
                       img_text="", js_path=None):
        """配置站点的混沌工程功能
        Args:
            site_id: 站点ID
            html_encryption: HTML加密
            html_fast_decryption: HTML快速解密
            img_encryption: 图片加密
            is_enabled: 是否启用
            js_encryption: JS加密
            img_text: 图片文本
            js_path: JS路径列表
        Returns:
            API响应结果
        """
        url = f"{self.base_url}/open/site/{site_id}/chaos"
        data = {
            "html_encryption": html_encryption,
            "html_fast_decryption": html_fast_decryption,
            "img_encryption": img_encryption,
            "is_enabled": is_enabled,
            "js_encryption": js_encryption,
            "img_text": img_text,
            "js_path": js_path if js_path is not None else []
        }
        import logging
        logging.info(f"Calling configure_chaos API - site_id: {site_id}, is_enabled: {is_enabled}")
        
        try:
            response = self.session.post(url, headers=self.headers, json=data, timeout=30)
            response.raise_for_status()
            
            # 检查响应内容类型
            content_type = response.headers.get('content-type', '')
            if 'application/json' in content_type:
                try:
                    response_json = response.json()
                    logging.info(f"configure_chaos API response: {response_json}")
                    return response_json
                except json.JSONDecodeError as e:
                    logging.error(f"JSON解析失败 - site_id: {site_id}, response_text: {response.text[:200]}, error: {str(e)}")
                    return {
                        "status": "error",
                        "message": f"JSON解析失败: {str(e)}",
                        "response_text": response.text[:200]
                    }
            else:
                # 非JSON响应，返回文本内容
                logging.info(f"configure_chaos API response (text): {response.text[:200]}")
                return {
                    "status": "success",
                    "message": "配置成功",
                    "response_text": response.text[:200]
                }
                
        except requests.exceptions.RequestException as e:
            logging.error(f"配置混沌工程失败 - site_id: {site_id}, error: {str(e)}")
            return {
                "status": "error",
                "message": f"请求失败: {str(e)}"
            }


if __name__ == "__main__":
    # 创建管理器实例
    manager = CustomPolicyManager()

    # 4. Challenge验证功能测试
    site_id = 11  # 替换为实际的站点ID
    print("\n4. Challenge验证功能测试：")
    
    # 4.1 开启Challenge验证
    print("\n4.1 开启Challenge验证：")
    # 支持多个独立的URL规则
    pattern = [[{"k":"uri","op":"has","v":["/api/test"],"sub_k":""},{"k":"uri","op":"has","v":["/accounts/login"],"sub_k":""}]]
    enable_challenge = manager.switch_challenge(
        site_id=site_id,
        enable=True,
        level=1,  # 验证强度：1=标准，2=严格
        expire=3600,  # 验证有效期（秒）
        pattern=pattern  # 支持多个独立的URL规则的验证
    )
    print(json.dumps(enable_challenge, indent=2, ensure_ascii=False))

    # # 4.2 关闭Challenge验证
    # print("\n4.2 关闭Challenge验证：")
    # disable_challenge = manager.switch_challenge(
    #     site_id=site_id,
    #     enable=False,
    #     level=1,
    #     expire=3600,
    #     replay=False,
    #     negate=False,
    #     pattern=[]
    # )
    # print(json.dumps(disable_challenge, indent=2, ensure_ascii=False))




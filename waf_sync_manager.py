#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SafeLinewaf_sync_ip
支持多个WAF实例的定时同步任务
"""

import json
import time
import logging
import requests
import urllib3
import threading
from datetime import datetime
from typing import List, Dict, Optional
import schedule

# 禁用SSL警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class WAFSyncManager:
    def __init__(self, config_file: str = "config.json"):
        self.config_file = config_file
        self.config = self.load_config()
        self.setup_logging()
        self.running = False
        
    def load_config(self) -> Dict:
        """加载配置文件"""
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            logging.error(f"配置文件 {self.config_file} 不存在")
            raise
        except json.JSONDecodeError as e:
            logging.error(f"配置文件格式错误: {e}")
            raise
    
    def setup_logging(self):
        """设置日志"""
        log_level = getattr(logging, self.config['settings']['log_level'], logging.INFO)
        logging.basicConfig(
            level=log_level,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('SafeLinewaf_sync_ip.log', encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
    
    def fetch_ip_list(self, url: str) -> List[str]:
        """从URL获取IP列表"""
        try:
            response = requests.get(
                url, 
                timeout=self.config['settings']['timeout_seconds'],
                verify=False
            )
            response.raise_for_status()
            
            # 解析IP列表（假设每行一个IP）
            ips = []
            for line in response.text.strip().split('\n'):
                line = line.strip()
                if line and not line.startswith('#'):
                    ips.append(line)
            
            logging.info(f"从 {url} 获取到 {len(ips)} 个IP地址")
            return ips
            
        except requests.exceptions.RequestException as e:
            logging.error(f"获取IP列表失败 {url}: {e}")
            return []
    
    def update_waf_ipgroup(self, waf_instance: Dict, ip_group: Dict, ips: List[str]) -> bool:
        """更新WAF实例的IP组"""
        url = f"{waf_instance['base_url']}/api/open/ipgroup"
        
        headers = {
            "accept": "*/*",
            "accept-language": "zh-CN,zh;q=0.9",
            "X-SLCE-API-TOKEN": waf_instance['api_token'],
            "content-type": "application/json",
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.5845.97 Safari/537.36"
        }
        
        data = {
            "id": ip_group['id'],
            "reference": ip_group['reference'],
            "comment": ip_group['comment'],
            "ips": ips
        }
        
        max_retries = self.config['settings']['max_retries']
        
        for attempt in range(max_retries):
            try:
                response = requests.put(
                    url,
                    headers=headers,
                    json=data,
                    timeout=self.config['settings']['timeout_seconds'],
                    verify=False
                )
                
                if response.status_code == 200:
                    logging.info(f"成功更新 {waf_instance['name']} IP组 {ip_group['id']}, 共 {len(ips)} 个IP")
                    return True
                else:
                    logging.warning(f"更新 {waf_instance['name']} IP组 {ip_group['id']} 失败, 状态码: {response.status_code}, 响应: {response.text}")
                    
            except requests.exceptions.RequestException as e:
                logging.error(f"更新 {waf_instance['name']} IP组 {ip_group['id']} 异常 (尝试 {attempt + 1}/{max_retries}): {e}")
                
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)  # 指数退避
        
        return False
    
    def sync_waf_instance(self, waf_instance: Dict):
        """同步单个WAF实例的所有IP组"""
        if not waf_instance['enabled']:
            return
            
        logging.info(f"开始同步WAF实例: {waf_instance['name']}")
        
        success_count = 0
        total_count = 0
        
        for ip_group in waf_instance.get('ip_groups', []):
            if not ip_group['enabled']:
                continue
                
            total_count += 1
            logging.info(f"同步IP组 {ip_group['id']}: {ip_group['comment']}")
            
            # 获取IP列表
            ips = self.fetch_ip_list(ip_group['reference'])
            if not ips:
                logging.warning(f"IP组 {ip_group['id']} 没有获取到有效IP，跳过同步")
                continue
            
            # 更新WAF实例的IP组
            if self.update_waf_ipgroup(waf_instance, ip_group, ips):
                success_count += 1
        
        logging.info(f"WAF实例 {waf_instance['name']} 同步完成: {success_count}/{total_count} 个IP组成功")
    
    def sync_all_groups(self):
        """同步所有启用的WAF实例和IP组"""
        logging.info("=" * 50)
        logging.info("开始执行SafeLinewaf_sync_ip同步任务")
        start_time = datetime.now()
        
        for waf_instance in self.config['waf_instances']:
            self.sync_waf_instance(waf_instance)
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        logging.info(f"同步任务完成，耗时: {duration:.2f} 秒")
        logging.info("=" * 50)
    
    def start_scheduler(self):
        """启动定时任务"""
        interval = self.config['settings']['update_interval_minutes']
        logging.info(f"启动定时同步任务，间隔: {interval} 分钟")
        
        # 立即执行一次
        self.sync_all_groups()
        
        # 设置定时任务
        schedule.every(interval).minutes.do(self.sync_all_groups)
        
        self.running = True
        while self.running:
            schedule.run_pending()
            time.sleep(1)
    
    def stop_scheduler(self):
        """停止定时任务"""
        self.running = False
        logging.info("定时同步任务已停止")
    
    def run_once(self):
        """执行一次同步任务"""
        self.sync_all_groups()

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='SafeLinewaf_sync_ip')
    parser.add_argument('--config', '-c', default='config.json', help='配置文件路径')
    parser.add_argument('--once', action='store_true', help='只执行一次同步，不启动定时任务')
    
    args = parser.parse_args()
    
    try:
        manager = WAFSyncManager(args.config)
        
        if args.once:
            manager.run_once()
        else:
            # 启动定时任务
            def signal_handler(signum, frame):
                logging.info("收到停止信号，正在关闭...")
                manager.stop_scheduler()
            
            import signal
            signal.signal(signal.SIGINT, signal_handler)
            signal.signal(signal.SIGTERM, signal_handler)
            
            manager.start_scheduler()
            
    except KeyboardInterrupt:
        logging.info("用户中断，程序退出")
    except Exception as e:
        logging.error(f"程序异常: {e}")
        raise

if __name__ == "__main__":
    main()
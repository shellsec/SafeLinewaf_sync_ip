#!/bin/bash

# 使用crontab设置定时任务的脚本
# /opt/SafeLinewaf_sync_ip

CURRENT_DIR=$(pwd)

echo "设置crontab定时任务..."

# 备份当前crontab
crontab -l > crontab_backup.txt 2>/dev/null || echo "# 新的crontab配置" > crontab_backup.txt

# 添加SafeLinewaf_sync_ip同步任务（每10分钟执行一次）
echo "*/10 * * * * cd $CURRENT_DIR && /usr/bin/python3 waf_sync_manager.py --once >> /var/log/SafeLinewaf_sync_ip_cron.log 2>&1" >> crontab_backup.txt

# 安装新的crontab
crontab crontab_backup.txt

echo "crontab定时任务设置完成！"
echo ""
echo "当前crontab配置："
crontab -l
echo ""
echo "日志文件位置: /var/log/SafeLinewaf_sync_ip_cron.log"
echo "查看日志: tail -f /var/log/SafeLinewaf_sync_ip_cron.log"
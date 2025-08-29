#!/bin/bash

# SafeLinewaf_sync_ip安装脚本

# 获取当前目录
CURRENT_DIR=$(pwd)

# 检查Python3是否安装
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到python3，请先安装Python3"
    exit 1
fi

# 安装Python依赖
echo "安装Python依赖..."
pip3 install -r requirements.txt

# 更新systemd服务文件中的路径
echo "配置systemd服务..."
sed -i "s|/opt/SafeLinewaf_sync_ip|$CURRENT_DIR|g" waf_sync.service

# 复制服务文件到systemd目录
sudo cp waf_sync.service /etc/systemd/system/

# 重新加载systemd配置
sudo systemctl daemon-reload

# 启用服务（开机自启）
sudo systemctl enable waf_sync.service

# 启动服务
sudo systemctl start waf_sync.service

echo "SafeLinewaf_sync_ip安装完成！"
echo ""
echo "常用命令："
echo "  查看服务状态: sudo systemctl status waf_sync"
echo "  启动服务:     sudo systemctl start waf_sync"
echo "  停止服务:     sudo systemctl stop waf_sync"
echo "  重启服务:     sudo systemctl restart waf_sync"
echo "  查看日志:     sudo journalctl -u waf_sync -f"
echo "  禁用开机自启: sudo systemctl disable waf_sync"
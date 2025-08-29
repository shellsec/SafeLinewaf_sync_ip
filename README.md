# SafeLinewaf_sync_ip

这是一个用于同步多个WAF实例IP黑名单的Python工具，支持定时自动更新。

## 项目地址

GitHub: https://github.com/shellsec/SafeLinewaf_sync_ip

## 功能特性

- 支持多个WAF实例同时管理
- 支持多个IP黑名单源
- 定时自动同步（可配置间隔时间）
- 失败重试机制
- 详细的日志记录
- 灵活的配置管理

## 安装依赖

```bash
pip install -r requirements.txt
```

## 配置文件

编辑 `config.json` 文件：

### WAF实例配置
每个WAF实例可以配置多个IP组：
```json
{
  "waf_instances": [
    {
      "name": "WAF-1",
      "base_url": "https://192.168.0.1:9443",
      "api_token": "your_api_token_here",
      "enabled": true,
      "ip_groups": [
        {
          "id": 7,
          "reference": "https://example.com/blacklist1.txt",
          "comment": "黑名单1描述",
          "enabled": true
        },
        {
          "id": 8,
          "reference": "https://example.com/blacklist2.txt",
          "comment": "黑名单2描述",
          "enabled": false
        }
      ]
    }
  ]
}
```

### 系统设置
```json
{
  "settings": {
    "update_interval_minutes": 10,
    "timeout_seconds": 30,
    "max_retries": 3,
    "log_level": "INFO"
  }
}
```

## 使用方法

### 启动定时同步服务
```bash
python waf_sync_manager.py
```

### 执行一次性同步
```bash
python waf_sync_manager.py --once
```

### 指定配置文件
```bash
python waf_sync_manager.py --config /path/to/config.json
```

## 日志文件

程序运行日志会保存到 `waf_sync.log` 文件中，同时也会输出到控制台。

## Linux系统自动运行部署

### 方案1：systemd服务（推荐）

**部署步骤：**
```bash
# 1. 创建目录并复制文件
sudo mkdir -p /opt/SafeLinewaf_sync_ip
sudo cp * /opt/SafeLinewaf_sync_ip/
cd /opt/SafeLinewaf_sync_ip

# 2. 安装服务
sudo chmod +x install_service.sh
sudo ./install_service.sh
```

**服务管理命令：**
```bash
sudo systemctl status waf_sync    # 查看服务状态
sudo systemctl start waf_sync     # 启动服务
sudo systemctl stop waf_sync      # 停止服务
sudo systemctl restart waf_sync   # 重启服务
sudo journalctl -u waf_sync -f    # 查看实时日志
sudo systemctl disable waf_sync   # 禁用开机自启
```

### 方案2：crontab定时任务


```bash
SafeLinewaf_sync_ip
cd /opt/SafeLinewaf_sync_ip && python3 waf_sync_manager.py --once
```

```bash
# 设置定时任务
chmod +x crontab_setup.sh
./crontab_setup.sh

# 查看日志
tail -f /var/log/waf_sync_cron.log
```

### Windows系统运行

```bash
# 启动定时服务
start.bat

# 执行一次性同步
run_once.bat
```

## 停止服务

- **手动运行模式：** 使用 `Ctrl+C` 优雅停止
- **systemd服务：** `sudo systemctl stop waf_sync`
- **crontab任务：** `crontab -e` 删除对应行

## 注意事项

1. 确保WAF实例的api_token有效（使用X-SLCE-API-TOKEN认证方式）
2. 确保网络连接正常，WAF实例可访问
3. **生产环境推荐使用systemd服务**，提供自动重启和日志管理
4. 定期检查日志文件，确保同步正常
5. API token需要有足够的权限来更新IP组
6. 默认同步间隔为10分钟，可在config.json中修改







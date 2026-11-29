@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 启动后请打开 http://127.0.0.1:8084/
echo 使用系统环境变量或本目录.env，不需要安装第三方包。
python server.py
pause

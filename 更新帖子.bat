@echo off
chcp 65001 >nul
echo ========================================
echo 东方财富用户帖子更新工具
echo ========================================
echo.
echo 正在检查更新...
echo.

C:/Users/zhanglei/AppData/Local/Programs/Python/Python38/python.exe scraper_update.py

echo.
echo ========================================
echo 更新完成！
echo ========================================
echo.
pause

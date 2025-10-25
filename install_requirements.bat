@echo off
echo 正在安装航班查询系统所需的依赖包...
echo.

pip install pandas>=1.3.0
pip install openpyxl>=3.0.7
pip install selenium>=4.0.0
pip install requests>=2.25.0
pip install matplotlib>=3.3.0
pip install tkcalendar>=1.6.0
pip install numpy>=1.20.0

echo.
echo 依赖包安装完成！
echo 现在您可以运行 python flight_gui.py 来启动航班查询系统
pause

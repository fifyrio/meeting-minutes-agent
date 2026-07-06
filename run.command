#!/bin/bash
# 会议纪要智能体 — 双击运行
cd "$(dirname "$0")"

# 首次运行自动创建虚拟环境
if [ ! -d .venv ]; then
    echo ">>> 首次运行，创建虚拟环境..."
    python3 -m venv .venv
fi
source .venv/bin/activate

echo ">>> 安装/更新依赖..."
pip install -q -r scripts/requirements.txt

echo ">>> 开始运行全流程..."
python scripts/main.py

echo ""
read -p ">>> 运行结束，按回车键关闭窗口"

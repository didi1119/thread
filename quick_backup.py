#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
快速備份腳本 - 簡化版本
用法: python quick_backup.py [描述]
"""

import sys
from backup_project import ProjectBackup

def main():
    # 獲取描述參數
    description = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else ""
    
    print("🧵 Thread 內容創作系統 - 快速備份")
    print("=" * 50)
    print("📝 注意：備份將自動排除以下檔案：")
    print("   • SQLite 資料庫檔案 (*.sqlite, *.sqlite3, *.db)")
    print("   • 媒體檔案目錄 (media/)")
    print("   • 暫存檔案 (logs/, temp/, image_cache/)")
    print("   • Python 編譯檔案 (*.pyc, *.pyo)")
    print("   • 開發環境檔案 (.git/, .vscode/, __pycache__/)")
    print("=" * 50)
    
    # 創建備份
    backup_tool = ProjectBackup()
    backup_path = backup_tool.create_backup(description)
    
    if backup_path:
        print(f"\n🎉 備份成功！可以安心修改代碼了~")
        print(f"💡 如需恢復，請執行:")
        print(f"   python backup_project.py restore -f {backup_path.name}")
    else:
        print("\n❌ 備份失敗，請檢查錯誤信息")

if __name__ == "__main__":
    main() 
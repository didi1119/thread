#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Thread 內容創作系統 - 模組化版本啟動腳本
專門用於啟動重構後的模組化GUI應用程式
"""

import os
import sys
import argparse
import traceback
from typing import Optional

# Initialize PathManager at the very beginning
try:
    from core.path_manager import path_manager
    print(f"✓ PathManager initialized. Data directory: {path_manager.app_support_dir}")
except ImportError as e:
    print(f"❌ Critical Error: Cannot import PathManager. {e}")
    sys.exit(1)

def check_python_version():
    """檢查Python版本"""
    if sys.version_info < (3, 7):
        print("錯誤: 需要 Python 3.7 或更高版本")
        print(f"當前版本: {sys.version}")
        return False
    print(f"✓ Python 版本: {sys.version.split()[0]}")
    return True

def check_dependencies():
    """檢查並顯示依賴庫狀態"""
    print("🔍 檢查依賴庫...")
    dependencies = {
        'PyQt5': 'GUI框架',
        'yaml': '配置文件解析',
        'sqlite3': '資料庫操作（Python內建）'
    }
    
    missing_deps = []
    
    for dep, description in dependencies.items():
        try:
            if dep == 'sqlite3':
                import sqlite3
            elif dep == 'PyQt5':
                import PyQt5.QtWidgets
            elif dep == 'yaml':
                import yaml
            print(f"✓ {dep} - {description}")
        except ImportError:
            print(f"✗ {dep} - {description} (缺失)")
            missing_deps.append(dep)
    
    if missing_deps:
        print("\n❌ 缺少依賴庫，請執行以下命令安裝:")
        for dep in missing_deps:
            if dep == 'PyQt5':
                print(f"   pip install {dep}")
            elif dep == 'yaml':
                print(f"   pip install pyyaml")
        return False
    
    print("✓ 所有依賴庫都已安裝")
    return True

def check_database():
    """檢查資料庫文件"""
    print("\n📊 檢查資料庫...")
    db_path = path_manager.get_db_path()
    
    if not os.path.exists(db_path):
        print(f"⚠️  資料庫文件不存在: {db_path}")
        print("   將在首次運行時自動創建")
        return True
    else:
        file_size = os.path.getsize(db_path)
        print(f"✓ 資料庫文件存在: {db_path} ({file_size/1024:.1f} KB)")
        return True

def check_project_structure():
    """檢查項目結構"""
    print("\n📁 檢查項目結構...")
    # In a frozen app, we don't check project structure the same way
    if getattr(sys, 'frozen', False):
        print("✓ Running in a packaged app, skipping file structure check.")
        return True

    required_paths = [
        "ui/modules/",
        "ui/gui_app_modular.py",
        "database/",
        "crawlers/",
        "brands/"
    ]
    
    missing_paths = []
    for path in required_paths:
        if os.path.exists(path):
            print(f"✓ {path}")
        else:
            print(f"✗ {path} (缺失)")
            missing_paths.append(path)
    
    if missing_paths:
        print("\n❌ 項目結構不完整，缺少以下路徑:")
        for path in missing_paths:
            print(f"   {path}")
        return False
    
    print("✓ 項目結構完整")
    return True

def init_core_components():
    """初始化核心組件"""
    print("\n🔧 初始化核心組件...")
    
    try:
        # 導入資料庫管理器
        from database.models import ThreadsDatabase
        db_manager = ThreadsDatabase(db_path=path_manager.get_db_path())
        print("✓ 資料庫管理器初始化成功")
        
        # 導入帳號管理器
        from crawlers.account_manager import CrawlerAccountManager
        account_manager = CrawlerAccountManager()
        print("✓ 帳號管理器初始化成功")
        
        # 導入爬蟲 - 使用函數式設計
        from crawlers.threads_crawler import run_crawler_pipeline
        
        class CrawlerWrapper:
            """爬蟲包裝器，提供統一的接口"""
            def __init__(self):
                self.run_crawler_pipeline = run_crawler_pipeline
            
            def run(self, *args, **kwargs):
                return self.run_crawler_pipeline(*args, **kwargs)
        
        crawler = CrawlerWrapper()
        print("✓ 爬蟲初始化成功")
        
        # 嘗試導入品牌管理器（可能不存在）
        brand_manager = None
        try:
            from core.brands.brand_manager import BrandManager
            brand_manager = BrandManager(brands_dir=path_manager.get_brands_dir())
            print("✓ 品牌管理器初始化成功")
        except ImportError:
            print("⚠️  品牌管理器未找到，將使用基礎實現")
            # 使用基礎實現
            try:
                import os
                class BasicBrandManager:
                    def get_all_brands(self):
                        brands = []
                        brands_dir = path_manager.get_brands_dir()
                        if os.path.exists(brands_dir):
                            for item in os.listdir(brands_dir):
                                if os.path.isdir(os.path.join(brands_dir, item)) and item not in ["templates", "__pycache__"]:
                                    brands.append({'name': item, 'folder': item})
                        return brands
                brand_manager = BasicBrandManager()
                print("✓ 使用基礎品牌管理器")
            except Exception as backup_e:
                print(f"❌ 品牌管理器備用方案也失敗: {backup_e}")
        
        return {
            'db_manager': db_manager,
            'account_manager': account_manager,
            'crawler': crawler,
            'brand_manager': brand_manager
        }
        
    except Exception as e:
        print(f"❌ 核心組件初始化失敗: {e}")
        traceback.print_exc()
        return None

def launch_modular_gui(components):
    """啟動模組化GUI應用程式"""
    print("\n🚀 啟動模組化GUI應用程式...")
    
    try:
        # 確保PyQt5可用
        try:
            from PyQt5.QtWidgets import QApplication
        except ImportError:
            print("❌ 錯誤: 缺少 PyQt5 庫，無法啟動GUI")
            return False
        
        # We need to tell the UI where to find things, so we need to modify gui_app_modular
        # For now, let's assume we can pass path_manager to it.
        # This will require changes in gui_app_modular.py
        
        # 設置核心組件
        print("   設置核心組件...")
        from ui.gui_app_modular import set_core_components
        set_core_components(
            db_manager=components['db_manager'],
            account_manager=components['account_manager'],
            crawler=components['crawler'],
            brand_manager=components['brand_manager']
        )
        
        # 啟動GUI應用程式
        print("   啟動GUI界面...")
        from ui.gui_app_modular import run_modular_app
        exit_code = run_modular_app()
        
        print(f"✅ 模組化GUI應用程式已結束 (退出代碼: {exit_code})")
        return exit_code == 0
        
    except ImportError as e:
        print(f"❌ 導入模組時出錯: {e}")
        print("   請確保所有模組文件都存在且正確")
        return False
    except Exception as e:
        print(f"❌ 啟動模組化GUI時出錯: {e}")
        import traceback
        traceback.print_exc()
        return False

def launch_legacy_gui(components):
    """啟動傳統GUI（備用方案）"""
    print("\n🔄 啟動傳統GUI應用程式...")
    
    try:
        # 導入傳統GUI
        from ui.gui_app import ThreadsAutoUI, set_core_components
        from PyQt5.QtWidgets import QApplication
        
        # 設置核心組件
        set_core_components(
            db_manager=components['db_manager'],
            account_manager=components['account_manager'],
            crawler=components['crawler'],
            brand_manager=components['brand_manager']
        )
        
        # 創建應用程式
        app = QApplication(sys.argv)
        app.setApplicationName("Thread 內容創作系統")
        app.setApplicationVersion("1.0")
        
        # 創建主視窗
        window = ThreadsAutoUI()
        window.show()
        
        print("✓ 傳統GUI已啟動")
        return app.exec_()
        
    except Exception as e:
        print(f"❌ 傳統GUI啟動失敗: {e}")
        traceback.print_exc()
        return 1

def show_startup_info():
    """顯示啟動信息"""
    print("=" * 60)
    print("🧵 Thread 內容創作系統 - 模組化版本")
    print("=" * 60)
    print("版本: 2.0 (模組化架構)")
    print(f"Data Path: {path_manager.app_support_dir}")
    print("模式: 圖形用戶界面 (GUI)")
    print("架構: 模組化設計")
    print("=" * 60)

def show_help():
    """顯示幫助信息"""
    print("""
使用方式:
    python run_modular.py [選項]

選項:
    --mode MODE         運行模式 [modular|legacy|check] (預設: modular)
    --version          顯示版本信息
    --help            顯示此幫助信息

運行模式:
    modular           啟動模組化GUI（推薦）
    legacy            啟動傳統GUI（備用）
    check             僅檢查系統狀態

範例:
    python run_modular.py                    # 啟動模組化GUI
    python run_modular.py --mode check       # 檢查系統狀態
    python run_modular.py --mode legacy      # 啟動傳統GUI
""")

def main():
    """主程序入口"""
    # For py2app, need to make sure current directory is correct
    if getattr(sys, 'frozen', False):
        os.chdir(os.path.dirname(sys.executable))
        
    # 解析命令行參數
    parser = argparse.ArgumentParser(
        description="Thread 內容創作系統 - 模組化版本啟動腳本",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--mode", 
        choices=["modular", "legacy", "check"], 
        default="modular",
        help="運行模式 (預設: modular)"
    )
    parser.add_argument(
        "--version", 
        action="store_true",
        help="顯示版本信息"
    )
    
    args = parser.parse_args()
    
    # 顯示版本信息
    if args.version:
        print("Thread 內容創作系統 v2.0 (模組化版本)")
        return 0
    
    # 顯示啟動信息
    show_startup_info()
    
    # 執行系統檢查
    print("\n🔍 執行系統檢查...")
    
    if not check_python_version():
        return 1
    
    if not check_dependencies():
        return 1
    
    if not check_database():
        return 1
    
    if not check_project_structure():
        return 1
    
    # 如果只是檢查模式，到此結束
    if args.mode == "check":
        print("\n✅ 系統檢查完成，所有組件狀態正常")
        return 0
    
    # 初始化核心組件
    components = init_core_components()
    if not components:
        return 1
    
    print("\n✅ 系統初始化完成")
    
    # 根據模式啟動GUI
    if args.mode == "modular":
        return launch_modular_gui(components)
    elif args.mode == "legacy":
        return launch_legacy_gui(components)
    else:
        print(f"❌ 未知的運行模式: {args.mode}")
        return 1

if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n👋 用戶中斷，程序退出")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 未預期的錯誤: {e}")
        traceback.print_exc()
        sys.exit(1) 
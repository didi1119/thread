#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Thread 內容創作系統 - 項目備份腳本
快速備份和恢復項目代碼
"""

import os
import shutil
import zipfile
import argparse
from datetime import datetime
from pathlib import Path

class ProjectBackup:
    def __init__(self):
        self.project_root = Path.cwd()
        self.backup_dir = self.project_root / "backups"
        self.backup_dir.mkdir(exist_ok=True)
        
        # 需要排除的文件和資料夾
        self.exclude_patterns = {
            '__pycache__',
            '.git',
            '.vscode',
            '.idea',
            'node_modules',
            '.DS_Store',
            'backups',  # 避免遞迴備份
            'logs',
            'temp',
            'image_cache',
            '*.pyc',
            '*.pyo',
            '.env',
            '.env_example',
            '*.log',
            'media'  # 避免備份敏感信息
        }
    
    def should_exclude(self, path):
        """檢查路徑是否應該被排除"""
        path_obj = Path(path)
        
        # 檢查檔案名稱模式
        for pattern in self.exclude_patterns:
            if '*' in pattern:
                # 處理萬用字元模式
                if pattern.startswith('*'):
                    if path_obj.name.endswith(pattern[1:]):
                        return True
                elif pattern.endswith('*'):
                    if path_obj.name.startswith(pattern[:-1]):
                        return True
            else:
                # 精確匹配
                if path_obj.name == pattern:
                    return True
                # 檢查路徑中是否包含排除的資料夾
                if pattern in path_obj.parts:
                    return True
        
        return False
    
    def get_project_size(self):
        """計算項目大小（排除備份檔案）"""
        total_size = 0
        file_count = 0
        
        for root, dirs, files in os.walk(self.project_root):
            # 排除不需要的資料夾
            dirs[:] = [d for d in dirs if not self.should_exclude(os.path.join(root, d))]
            
            for file in files:
                file_path = os.path.join(root, file)
                if not self.should_exclude(file_path):
                    try:
                        total_size += os.path.getsize(file_path)
                        file_count += 1
                    except OSError:
                        pass
        
        return total_size, file_count
    
    def format_size(self, size_bytes):
        """格式化檔案大小顯示"""
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024**2:
            return f"{size_bytes/1024:.1f} KB"
        elif size_bytes < 1024**3:
            return f"{size_bytes/(1024**2):.1f} MB"
        else:
            return f"{size_bytes/(1024**3):.1f} GB"
    
    def create_backup(self, description=""):
        """創建項目備份"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if description:
            backup_name = f"thread_auto_{timestamp}_{description}"
        else:
            backup_name = f"thread_auto_{timestamp}"
        
        backup_path = self.backup_dir / f"{backup_name}.zip"
        
        print(f"🗂️  開始創建備份...")
        print(f"📁 備份位置: {backup_path}")
        
        # 計算項目大小
        total_size, file_count = self.get_project_size()
        print(f"📊 項目統計: {file_count} 個檔案, 總大小: {self.format_size(total_size)}")
        
        try:
            with zipfile.ZipFile(backup_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                file_count = 0
                
                for root, dirs, files in os.walk(self.project_root):
                    # 排除不需要的資料夾
                    dirs[:] = [d for d in dirs if not self.should_exclude(os.path.join(root, d))]
                    
                    for file in files:
                        file_path = os.path.join(root, file)
                        
                        if not self.should_exclude(file_path):
                            # 計算相對路徑
                            rel_path = os.path.relpath(file_path, self.project_root)
                            zipf.write(file_path, rel_path)
                            file_count += 1
                            
                            if file_count % 10 == 0:
                                print(f"📦 已備份 {file_count} 個檔案...", end='\r')
            
            backup_size = backup_path.stat().st_size
            compression_ratio = (1 - backup_size / total_size) * 100 if total_size > 0 else 0
            
            print(f"\n✅ 備份完成!")
            print(f"📁 備份檔案: {backup_path.name}")
            print(f"📊 備份大小: {self.format_size(backup_size)}")
            print(f"🗜️  壓縮率: {compression_ratio:.1f}%")
            print(f"⏰ 建立時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
            # 創建備份資訊檔案
            info_file = self.backup_dir / f"{backup_name}.info"
            with open(info_file, 'w', encoding='utf-8') as f:
                f.write(f"備份名稱: {backup_name}\n")
                f.write(f"建立時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"描述: {description or '無描述'}\n")
                f.write(f"檔案數量: {file_count}\n")
                f.write(f"原始大小: {self.format_size(total_size)}\n")
                f.write(f"備份大小: {self.format_size(backup_size)}\n")
                f.write(f"壓縮率: {compression_ratio:.1f}%\n")
            
            return backup_path
            
        except Exception as e:
            print(f"❌ 備份失敗: {str(e)}")
            if backup_path.exists():
                backup_path.unlink()
            return None
    
    def list_backups(self):
        """列出所有備份"""
        backup_files = list(self.backup_dir.glob("*.zip"))
        
        if not backup_files:
            print("📭 沒有找到備份檔案")
            return []
        
        print(f"📚 找到 {len(backup_files)} 個備份:")
        print("-" * 80)
        
        backups_info = []
        for backup_file in sorted(backup_files, key=lambda x: x.stat().st_mtime, reverse=True):
            backup_size = backup_file.stat().st_size
            backup_time = datetime.fromtimestamp(backup_file.stat().st_mtime)
            
            # 嘗試讀取資訊檔案
            info_file = backup_file.with_suffix('.info')
            description = "無描述"
            if info_file.exists():
                try:
                    with open(info_file, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                        for line in lines:
                            if line.startswith('描述:'):
                                description = line.split(':', 1)[1].strip()
                                break
                except:
                    pass
            
            backups_info.append({
                'file': backup_file,
                'size': backup_size,
                'time': backup_time,
                'description': description
            })
            
            print(f"📦 {backup_file.name}")
            print(f"   📅 {backup_time.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"   📊 {self.format_size(backup_size)}")
            print(f"   📝 {description}")
            print()
        
        return backups_info
    
    def restore_backup(self, backup_name):
        """恢復備份"""
        if not backup_name.endswith('.zip'):
            backup_name += '.zip'
        
        backup_path = self.backup_dir / backup_name
        
        if not backup_path.exists():
            print(f"❌ 找不到備份檔案: {backup_name}")
            return False
        
        print(f"⚠️  警告: 這將覆蓋當前所有檔案!")
        response = input("確定要恢復備份嗎? (yes/no): ")
        
        if response.lower() not in ['yes', 'y', '是']:
            print("❌ 取消恢復操作")
            return False
        
        print(f"🔄 開始恢復備份: {backup_name}")
        
        try:
            # 先創建當前狀態的緊急備份
            emergency_backup = self.create_emergency_backup()
            if emergency_backup:
                print(f"💾 已創建緊急備份: {emergency_backup.name}")
            
            # 恢復備份
            with zipfile.ZipFile(backup_path, 'r') as zipf:
                zipf.extractall(self.project_root)
            
            print("✅ 備份恢復完成!")
            return True
            
        except Exception as e:
            print(f"❌ 恢復失敗: {str(e)}")
            return False
    
    def create_emergency_backup(self):
        """創建緊急備份（恢復前的安全備份）"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"thread_auto_{timestamp}_emergency"
        backup_path = self.backup_dir / f"{backup_name}.zip"
        
        try:
            with zipfile.ZipFile(backup_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for root, dirs, files in os.walk(self.project_root):
                    dirs[:] = [d for d in dirs if not self.should_exclude(os.path.join(root, d))]
                    
                    for file in files:
                        file_path = os.path.join(root, file)
                        if not self.should_exclude(file_path):
                            rel_path = os.path.relpath(file_path, self.project_root)
                            zipf.write(file_path, rel_path)
            
            return backup_path
        except:
            return None
    
    def clean_old_backups(self, keep_count=10):
        """清理舊備份，保留最新的指定數量"""
        backup_files = list(self.backup_dir.glob("*.zip"))
        
        if len(backup_files) <= keep_count:
            print(f"📦 目前有 {len(backup_files)} 個備份，無需清理")
            return
        
        # 按修改時間排序，保留最新的
        backup_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        files_to_delete = backup_files[keep_count:]
        
        print(f"🧹 將清理 {len(files_to_delete)} 個舊備份:")
        for file in files_to_delete:
            print(f"   🗑️  {file.name}")
        
        response = input(f"確定要刪除這些備份嗎? (yes/no): ")
        
        if response.lower() in ['yes', 'y', '是']:
            deleted_size = 0
            for file in files_to_delete:
                deleted_size += file.stat().st_size
                file.unlink()
                # 同時刪除資訊檔案
                info_file = file.with_suffix('.info')
                if info_file.exists():
                    info_file.unlink()
            
            print(f"✅ 已清理 {len(files_to_delete)} 個備份，釋放空間: {self.format_size(deleted_size)}")
        else:
            print("❌ 取消清理操作")

def main():
    parser = argparse.ArgumentParser(description="Thread 內容創作系統 - 項目備份工具")
    parser.add_argument('action', choices=['backup', 'list', 'restore', 'clean'], 
                       help='操作類型')
    parser.add_argument('-d', '--description', help='備份描述')
    parser.add_argument('-f', '--file', help='要恢復的備份檔案名稱')
    parser.add_argument('-k', '--keep', type=int, default=10, help='清理時保留的備份數量')
    
    args = parser.parse_args()
    
    backup_tool = ProjectBackup()
    
    print("=" * 60)
    print("🧵 Thread 內容創作系統 - 項目備份工具")
    print("=" * 60)
    
    if args.action == 'backup':
        backup_tool.create_backup(args.description or "")
        
    elif args.action == 'list':
        backup_tool.list_backups()
        
    elif args.action == 'restore':
        if not args.file:
            backups = backup_tool.list_backups()
            if backups:
                print("請使用 -f 參數指定要恢復的備份檔案名稱")
        else:
            backup_tool.restore_backup(args.file)
            
    elif args.action == 'clean':
        backup_tool.clean_old_backups(args.keep)

if __name__ == "__main__":
    main() 
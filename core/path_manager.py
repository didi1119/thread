import os
import sys
import shutil
from pathlib import Path

class PathManager:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(PathManager, cls).__new__(cls, *args, **kwargs)
        return cls._instance

    def __init__(self, app_name="ThreadAuto"):
        if hasattr(self, '_initialized') and self._initialized:
            return
        
        self.app_name = app_name
        self._initialized = True
        
        self.is_frozen = getattr(sys, 'frozen', False)
        
        if self.is_frozen:
            # Running in a PyInstaller bundle
            self.bundle_dir = Path(sys._MEIPASS)
            self.app_support_dir = Path.home() / "Library" / "Application Support" / self.app_name
        else:
            # Running in a normal Python environment
            self.bundle_dir = Path(__file__).parent.parent.resolve()
            self.app_support_dir = self.bundle_dir

        self.app_support_dir.mkdir(parents=True, exist_ok=True)
        
        self.init_paths()
        self.ensure_data_files_exist()

    def init_paths(self):
        """Initialize all necessary paths."""
        # --- Data paths in Application Support ---
        self.db_path = self.app_support_dir / "threads_viral_db.sqlite"
        self.config_path = self.app_support_dir / "config.yaml"
        self.env_path = self.app_support_dir / ".env"
        self.brands_dir = self.app_support_dir / "brands"
        self.media_dir = self.app_support_dir / "media"
        self.images_dir = self.media_dir / "images"
        self.videos_dir = self.media_dir / "videos"
        self.logs_dir = self.app_support_dir / "logs"
        self.log_file_path = self.logs_dir / "system.log"
        self.temp_images_dir = self.app_support_dir / "temp_images"

        # --- Resource paths inside the bundle ---
        self.resource_brands_dir = self.bundle_dir / "brands"
        self.resource_media_dir = self.bundle_dir / "media"
        self.resource_config_path = self.bundle_dir / "config.yaml"
        self.resource_env_example_path = self.bundle_dir / ".env_example"

        # Create directories if they don't exist
        for dir_path in [self.brands_dir, self.images_dir, self.videos_dir, self.logs_dir, self.temp_images_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)

    def ensure_data_files_exist(self):
        """Ensure necessary data files and directories exist in the app support directory."""
        self._copy_if_not_exists(self.resource_config_path, self.config_path)
        
        # Handle .env file
        if not self.env_path.exists() and self.resource_env_example_path.exists():
            shutil.copy(self.resource_env_example_path, self.env_path)

        self._copy_directory_contents(self.resource_brands_dir, self.brands_dir)
        self._copy_directory_contents(self.resource_media_dir, self.media_dir)

    def _copy_if_not_exists(self, src: Path, dest: Path):
        """Copy file from src to dest if dest does not exist."""
        if src.exists() and not dest.exists():
            print(f"Copying '{src}' to '{dest}'")
            shutil.copy(src, dest)

    def _copy_directory_contents(self, src_dir: Path, dest_dir: Path):
        """Copy contents of src_dir to dest_dir if src_dir exists."""
        if src_dir.exists() and src_dir.is_dir():
            for item in src_dir.iterdir():
                dest_item = dest_dir / item.name
                if not dest_item.exists():
                    if item.is_dir():
                        print(f"Copying directory '{item}' to '{dest_item}'")
                        shutil.copytree(item, dest_item)
                    else:
                        print(f"Copying file '{item}' to '{dest_item}'")
                        shutil.copy(item, dest_item)

    def get_db_path(self) -> str:
        return str(self.db_path)

    def get_config_path(self) -> str:
        return str(self.config_path)

    def get_env_path(self) -> str:
        return str(self.env_path)

    def get_brands_dir(self) -> str:
        return str(self.brands_dir)

    def get_media_dir(self) -> str:
        return str(self.media_dir)
    
    def get_log_file_path(self) -> str:
        return str(self.log_file_path)

# Singleton instance
path_manager = PathManager() 
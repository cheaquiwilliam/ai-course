"""Setup script for Dice Job Bot"""

import subprocess
import sys
from pathlib import Path


def install_dependencies():
    """Install Python dependencies"""
    print("Installing Python dependencies...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
    print("[OK] Dependencies installed")


def setup_chromedriver():
    """Setup ChromeDriver"""
    print("\nSetting up ChromeDriver...")
    print("Installing webdriver-manager to auto-manage ChromeDriver...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "webdriver-manager"])
    print("[OK] ChromeDriver manager installed")
    print("  (ChromeDriver will be downloaded automatically on first run)")


def create_directories():
    """Create necessary directories"""
    print("\nCreating directories...")
    directories = ["config", "data", "logs", "utils"]
    for dir_name in directories:
        Path(dir_name).mkdir(exist_ok=True)
    print("[OK] Directories created")


def setup_config():
    """Check configuration"""
    print("\nConfiguration setup:")
    config_path = Path("config/config.yaml")
    if config_path.exists():
        print("[OK] config.yaml found")
        print("\nIMPORTANT: Please update config/config.yaml with:")
        print("  - Your Dice.com username and password")
        print("  - Your Gmail app password (not regular password)")
        print("  - Review and adjust other settings as needed")
    else:
        print("[ERROR] config.yaml not found - please create it from template")


def main():
    """Main setup process"""
    print("=" * 60)
    print("Dice Job Bot Setup")
    print("=" * 60)
    
    try:
        create_directories()
        install_dependencies()
        setup_chromedriver()
        setup_config()
        
        print("\n" + "=" * 60)
        print("Setup Complete!")
        print("=" * 60)
        print("\nNext steps:")
        print("1. Update config/config.yaml with your credentials")
        print("2. Get Gmail App Password:")
        print("   - Go to: https://myaccount.google.com/apppasswords")
        print("   - Generate password for 'Mail'")
        print("   - Use this in config.yaml (not your regular Gmail password)")
        print("3. Run: python dice_job_bot.py")
        
    except Exception as e:
        print(f"\n[ERROR] Setup failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

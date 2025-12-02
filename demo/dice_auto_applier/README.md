# Dice Auto-Applier

Automated job application tool for Dice.com. Searches for jobs matching your criteria and applies using Dice's Easy Apply feature.

## Features

- ✅ Automated login to Dice.com
- ✅ Configurable job search (title, location, salary, posted date)
- ✅ Easy Apply automation
- ✅ Duplicate detection (won't apply to same job twice)
- ✅ Application tracking with CSV export
- ✅ Rate limiting to avoid detection
- ✅ Colored console output and detailed logging
- ✅ Dry-run mode to preview jobs without applying

## Prerequisites

- Python 3.10+ (tested with 3.13)
- Google Chrome browser
- Dice.com account with resume uploaded

## Installation

### 1. Install Google Chrome

If Chrome is not installed, download and install from:
https://www.google.com/chrome/

### 2. Clone/Copy the Project

```bash
# Navigate to your project directory
cd ~/ai_course/demo

# The project should be in dice_auto_applier/
```

### 3. Create Virtual Environment (Recommended)

```bash
# Create virtual environment
python -m venv venv

# Activate it
# On Windows (Git Bash):
source venv/Scripts/activate

# On Windows (CMD):
venv\Scripts\activate.bat

# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1

# On Mac/Linux:
source venv/bin/activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

> **Note:** `webdriver-manager` will automatically download the correct ChromeDriver version for your Chrome installation. No manual ChromeDriver setup needed!

### 5. Configure Credentials

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your Dice credentials
# On Windows, use notepad or your preferred editor:
notepad .env
```

Edit `.env` with your actual values:
```
DICE_EMAIL=your_actual_email@example.com
DICE_PASSWORD=your_actual_password
```

## Usage

### Basic Usage

```bash
# Run with default settings from .env
python main.py
```

### Command Line Options

```bash
# Run in headless mode (no browser window)
python main.py --headless

# Limit to 10 applications
python main.py --max 10

# Dry run - search and list jobs without applying
python main.py --dry-run

# Verbose logging
python main.py --verbose

# Combine options
python main.py --headless --max 15 --verbose
```

### Configuration

Edit `.env` to customize:

```env
# Job Search Settings
JOB_TITLE=Data Engineer          # Job title to search
LOCATION=Remote                   # Location preference
MIN_SALARY=55                     # Minimum hourly rate
POSTED_WITHIN=1                   # Days (1 = last 24 hours)

# Safety Settings
MAX_APPLICATIONS_PER_SESSION=25   # Max apps per run
MIN_DELAY_SECONDS=5               # Min delay between apps
MAX_DELAY_SECONDS=15              # Max delay between apps
BREAK_AFTER_APPLICATIONS=10       # Take break after N apps
BREAK_DURATION_MINUTES=5          # Break duration

# Browser Settings
HEADLESS_MODE=false               # Run without visible browser
```

## Output Files

After running, check these locations:

- `output/applications.csv` - Full application history
- `output/applied_ids.json` - Quick lookup of applied job IDs
- `logs/dice_applier_*.log` - Detailed session logs

### CSV Columns

| Column | Description |
|--------|-------------|
| job_id | Unique job identifier |
| title | Job title |
| company | Company name |
| location | Job location |
| salary | Listed salary/rate |
| url | Job listing URL |
| status | applied/skipped/failed |
| applied_at | Timestamp |
| error_message | Error details if failed |

## Troubleshooting

### Chrome/ChromeDriver Issues

The `webdriver-manager` package handles ChromeDriver automatically. If you encounter issues:

```bash
# Clear the webdriver cache
rm -rf ~/.wdm

# Then run again - it will re-download
python main.py
```

### Login Failures

1. Verify credentials in `.env` are correct
2. Try logging in manually to ensure account is active
3. Check if Dice requires CAPTCHA (may need manual intervention)

### Selectors Not Working

Dice occasionally updates their website. If jobs aren't being found:

1. Open browser with `python main.py` (not headless)
2. Check the console for errors
3. The selectors in `dice_client.py` may need updating

### Rate Limiting

If your account gets flagged:

1. Increase delay times in `.env`
2. Reduce `MAX_APPLICATIONS_PER_SESSION`
3. Wait 24 hours before running again

## Project Structure

```
dice_auto_applier/
├── dice_auto_applier/        # Main package
│   ├── __init__.py
│   ├── config.py             # Configuration management
│   ├── dice_client.py        # Dice.com automation
│   ├── tracker.py            # Application tracking
│   └── utils.py              # Helper utilities
├── output/                   # CSV and tracking files
├── logs/                     # Session logs
├── .env                      # Your credentials (gitignored)
├── .env.example              # Template for .env
├── .gitignore
├── requirements.txt
├── main.py                   # Entry point
└── README.md
```

## Important Notes

### Terms of Service

This tool automates browser interactions with Dice.com. Please:

- Use responsibly and at your own risk
- Review Dice's Terms of Service
- Don't run excessively (built-in rate limits help)
- Monitor your account for any issues

### Privacy

- Credentials are stored locally in `.env` (never committed to git)
- Application history stays on your machine
- No data is sent to third parties

## Contributing

Feel free to improve the selectors, add features, or fix bugs!

## License

MIT - Use at your own risk.

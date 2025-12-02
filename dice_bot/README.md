# Dice Job Application Bot

Automated job search and application system for Dice.com

## Features

- Automated login to Dice.com
- Search jobs matching your criteria (titles, location, salary)
- Filter jobs posted in last 24 hours
- Rank jobs by resume keyword matching
- Automatically apply to top 10 matching jobs
- Track applied jobs to avoid duplicates
- Email notifications for errors and session summaries
- Configurable application limits and delays

## Prerequisites

- Python 3.8+
- Google Chrome browser
- Gmail account (for notifications)
- Dice.com account

## Installation

### Option 1: Automated Setup
```bashcd /c/Users/willc/ai_course/dice_bot
python setup.py

### Option 2: Manual Setup
```bashInstall dependencies
pip install -r requirements.txtCreate directories
mkdir -p config data logs utils

## Configuration

1. Edit `config/config.yaml`:
   - Update Dice.com credentials
   - Update Gmail credentials (use App Password)
   - Review job search criteria
   - Adjust application limits

2. Get Gmail App Password:
   - Visit: https://myaccount.google.com/apppasswords
   - Create password for "Mail"
   - Use this in config.yaml (NOT your regular Gmail password)

## Usage
```bashRun the bot
python dice_job_bot.py

The bot will:
1. Login to Dice.com
2. Search for jobs matching your criteria
3. Filter and rank jobs by resume match
4. Apply to top matching jobs (up to configured limit)
5. Send email summary when complete

## Project Structuredice_bot/
├── dice_job_bot.py          # Main bot application
├── config/
│   └── config.yaml           # Configuration file
├── data/
│   └── jobs_database.json    # Tracks applied jobs
├── logs/
│   └── dice_bot_YYYYMMDD.log # Daily log files
├── utils/
│   ├── init.py
│   ├── email_notifier.py     # Email notifications
│   ├── resume_matcher.py     # Resume keyword matching
│   └── job_tracker.py        # Job tracking database
├── requirements.txt
├── setup.py
└── README.md

## Troubleshooting

### ChromeDriver Issues

If you get ChromeDriver errors:
```bashpip install webdriver-manager

The bot uses webdriver-manager to automatically download and manage ChromeDriver.

### Email Issues

- Ensure you're using Gmail App Password, not regular password
- Check Gmail security settings allow less secure apps
- Verify SMTP settings in config.yaml

### Login Issues

- Verify Dice.com credentials in config.yaml
- Check if Dice requires CAPTCHA (may need manual first login)
- Review logs in logs/ directory

## Future Enhancements

- [ ] PDF resume support
- [ ] AI-powered job description analysis (using AI Specialist Squad)
- [ ] Custom cover letter generation
- [ ] Scheduling/cron job support
- [ ] More job boards (LinkedIn, Indeed, etc.)
- [ ] Application status tracking

## Safety Features

- Respectful delays between applications (configurable)
- Daily application limits
- Error notifications via email
- Job tracking to avoid duplicate applications
- Comprehensive logging

## License

Personal use only.

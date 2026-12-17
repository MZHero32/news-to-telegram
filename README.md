# Google News to Telegram

![Pipeline: Google News, Gemini, post builder, Telegram](docs/pipeline.png)

A small pipeline that pulls headlines from Google News, enriches each one with Gemini, and posts it to a Telegram channel.

## What it does

1. **Ingest:** reads the Google News RSS feed with `feedparser`.
2. **Transform:** for each new headline, Gemini returns the country, the category, the urgency (Breaking / Normal) and a one-sentence summary.
3. **Load:** the script builds a formatted post (badge, flag, summary, hashtag, link) and sends it to a Telegram channel through the Bot API.
4. **No duplicates:** posted links are saved in `sent_links.json`, so every run only posts news that was not sent before.

Each run posts **one new item**. A scheduler runs the script every few minutes.

## Setup

```bash
pip install -r requirements.txt
```

Create a Telegram bot with @BotFather, add it as an administrator of your channel (permission: post messages), and set these environment variables. Never write them in the code or commit them.

| Variable | Meaning |
|---|---|
| `GEMINI_API_KEY` | Gemini API key |
| `TELEGRAM_BOT_TOKEN` | Bot token from @BotFather |
| `TELEGRAM_CHAT_ID` | Channel username (`@my_channel`) or numeric id (`-100...`) |

Set `CHANNEL_NAME` inside `news_bot.py` to your channel username.

## Run

```bash
python news_bot.py
```

## Schedule (Windows)

Create a `run_news.bat` next to the script:

```bat
@echo off
cd /d "C:\path\to\this\folder"
"C:\path\to\.venv\Scripts\python.exe" news_bot.py >> log.txt 2>&1
```

Then register it to run every 5 minutes:

```
schtasks /create /sc minute /mo 5 /tn "NewsBot" /tr "C:\path\to\this\folder\run_news.bat"
```

## Notes

- Do not name the script `google.py`: it would shadow the `google` package.
- Headlines are summarized by an AI model, so summaries can be imperfect.

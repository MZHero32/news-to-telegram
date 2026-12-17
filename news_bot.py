## Data ingestion
import os, json, html, re, time
from datetime import datetime

import feedparser
import pandas as pd
import requests

url = 'https://news.google.com/rss/search?q=world'
Google_news = feedparser.parse(url)

Google_new = []
for x in Google_news["entries"]:
    title = x['title']
    link = x['link']
    new = {
        "title": title,
        "link": link
    }
    Google_new.append(new)

df = pd.DataFrame(Google_new)

## Data Transformation
# pip install -U google-genai requests feedparser pandas
from google import genai

# Keys are read from environment variables (never written in the code)
gem_api = os.environ["GEMINI_API_KEY"]
client = genai.Client(api_key=gem_api)


def countryClassifier(data):
    prompt = f'consider yourself as an expert in classiying countries from titles of{data} and genertae only one word with the country'
    interaction = client.interactions.create(
        model="gemini-3.5-flash-lite",
        input=prompt
    )
    return interaction.output_text


def categoryClassifier(data):
    prompt = f'consider yourself as an expert in classiying category from titles of{data} and genertae only one word with the category'
    interaction = client.interactions.create(
        model="gemini-3.5-flash-lite",
        input=prompt
    )
    return interaction.output_text


def urgencyClassifier(data):
    prompt = f'consider yourself as an expert in classiying urgency from titles of{data} and genertae only one word with the urgency (Breaking / Normal)'
    interaction = client.interactions.create(
        model="gemini-3.5-flash-lite",
        input=prompt
    )
    return interaction.output_text


def ai_summarygenerator(data):
    prompt = f"""You are a news editor writing a Telegram post.

Headline: {data}

Write ONE clear sentence (maximum 25 words) that explains what happened.
Rules:
- Use only the information in the headline. Do not add facts, numbers, names or causes that are not in it.
- Neutral tone, no opinions, no emojis, no hashtags.
- Do not repeat the headline word for word, and do not start with "This headline".
- Remove the source name at the end of the headline (e.g. "- BBC News").
- Return only the sentence, nothing else."""
    interaction = client.interactions.create(
        model="gemini-3.5-flash-lite",
        input=prompt
    )
    return interaction.output_text


df = df.head(30)

# Skip news that was already posted, and take one new item per run
SENT_FILE = "sent_links.json"
sent = set(json.load(open(SENT_FILE))) if os.path.exists(SENT_FILE) else set()
df = df[~df["link"].isin(sent)].head(1).copy()

df['country'] = df['title'].apply(countryClassifier)
df['category'] = df['title'].apply(categoryClassifier)
df['urgency'] = df['title'].apply(urgencyClassifier)
df['summary'] = df['title'].apply(ai_summarygenerator)

## Data Loading
# ---------- Settings ----------
TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT = os.environ["TELEGRAM_CHAT_ID"]
CHANNEL_NAME = "@GoogleNew32"   # change to your channel username

CATEGORY_ICONS = {
    "politics": "🏛", "sports": "⚽", "sport": "⚽", "business": "💼",
    "economy": "💰", "finance": "💰", "technology": "💻", "tech": "💻",
    "science": "🔬", "health": "🩺", "entertainment": "🎬",
    "world": "🌍", "war": "🛡", "weather": "⛅", "crime": "🚨",
    "education": "🎓", "environment": "🌱",
}

FLAGS = {
    "egypt": "🇪🇬", "saudi arabia": "🇸🇦", "uae": "🇦🇪", "qatar": "🇶🇦",
    "kuwait": "🇰🇼", "jordan": "🇯🇴", "lebanon": "🇱🇧", "syria": "🇸🇾",
    "iraq": "🇮🇶", "iran": "🇮🇷", "israel": "🇮🇱", "palestine": "🇵🇸",
    "turkey": "🇹🇷", "sudan": "🇸🇩", "libya": "🇱🇾", "yemen": "🇾🇪",
    "usa": "🇺🇸", "us": "🇺🇸", "united states": "🇺🇸", "uk": "🇬🇧",
    "britain": "🇬🇧", "united kingdom": "🇬🇧", "france": "🇫🇷",
    "germany": "🇩🇪", "italy": "🇮🇹", "spain": "🇪🇸", "russia": "🇷🇺",
    "ukraine": "🇺🇦", "china": "🇨🇳", "japan": "🇯🇵", "india": "🇮🇳",
    "pakistan": "🇵🇰", "brazil": "🇧🇷", "argentina": "🇦🇷", "canada": "🇨🇦",
    "australia": "🇦🇺", "south africa": "🇿🇦", "nigeria": "🇳🇬",
}


# ---------- Post format ----------
def clean(x):
    return str(x).strip().strip(".")


def make_post(row):
    breaking = "break" in clean(row["urgency"]).lower()
    badge = "🔴 <b>BREAKING NEWS</b>" if breaking else "📰 <b>LATEST NEWS</b>"

    country_raw = clean(row["country"])
    flag = FLAGS.get(country_raw.lower(), "🌍")
    country = html.escape(country_raw)

    title = html.escape(clean(row["title"]).rsplit(" - ", 1)[0])
    summary = html.escape(clean(row["summary"]))

    category = clean(row["category"])
    icon = CATEGORY_ICONS.get(category.lower(), "🏷")
    tag = html.escape(re.sub(r"\W+", "_", category).strip("_"))

    link = html.escape(str(row["link"]).strip(), quote=True)
    when = datetime.now().strftime("%d %b · %H:%M")

    return (
        f"{badge}  •  {flag} {country}\n"
        f"━━━━━━━━━━━━━━━━\n\n"
        f"<b>{title}</b>\n\n"
        f"<blockquote>{summary}</blockquote>\n\n"
        f"{icon} #{tag}   🕒 {when}\n\n"
        f'👉 <a href="{link}">Click here</a> to read the full story\n\n'
        f"━━━━━━━━━━━━━━━━\n"
        f"📡 {CHANNEL_NAME}"
    )


# ---------- Sending ----------
def send(text):
    for _ in range(3):
        r = requests.post(
            f"https://api.telegram.org/bot{TOKEN}/sendMessage",
            json={
                "chat_id": CHAT,
                "text": text[:4096],
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            },
            timeout=20,
        )
        if r.status_code == 429:  # Telegram asks us to slow down
            time.sleep(r.json().get("parameters", {}).get("retry_after", 5) + 1)
            continue
        print(r.status_code, r.text[:120])
        r.raise_for_status()
        return


# ---------- Run ----------
if df.empty:
    print("No new news.")
else:
    for _, row in df.iterrows():
        send(make_post(row))
        sent.add(row["link"])
        json.dump(sorted(sent), open(SENT_FILE, "w"))  # save after each post
        time.sleep(3)

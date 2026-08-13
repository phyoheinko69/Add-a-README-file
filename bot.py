import json
import os
import random
import time
import urllib.parse
import urllib.request

BOT_TOKEN = os.environ["8893849187:AAEMne5p9Fl7h0sB5QvF-gQ5zzHFlfrJMLA"]
CHANNEL = "@AM_Radar"
STATE_FILE = "posted_ids.json"

JIKAN = "https://api.jikan.moe/v4"


def get_json(url):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "AnimeRadarBot/1.0"}
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def telegram(method, data):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    encoded = urllib.parse.urlencode(data).encode()

    req = urllib.request.Request(url, data=encoded)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def load_posted():
    if not os.path.exists(STATE_FILE):
        return set()

    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    except Exception:
        return set()


def save_posted(posted):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(posted), f, ensure_ascii=False, indent=2)


def get_random_anime(posted):
    for _ in range(20):
        try:
            data = get_json(f"{JIKAN}/random/anime")
            anime = data.get("data", {})

            mal_id = anime.get("mal_id")
            title = anime.get("title") or anime.get("title_english")

            if not mal_id or not title:
                continue

            if str(mal_id) in posted:
                continue

            rating = (anime.get("rating") or "").lower()

            # Avoid explicit/adult anime
            blocked = ["rx", "hentai", "r+"]

            if any(x in rating for x in blocked):
                continue

            score = anime.get("score") or 0

            # Avoid very low-rated/unknown entries
            if score and score < 6:
                continue

            return anime

        except Exception:
            time.sleep(2)

    return None


def make_review(anime):
    score = anime.get("score") or 0
    genres = [g["name"] for g in anime.get("genres", [])]
    synopsis = anime.get("synopsis") or "ဒီ Anime အကြောင်း အချက်အလက် မပြည့်စုံသေးပါ။"

    synopsis = synopsis.replace("\n", " ").strip()

    if len(synopsis) > 500:
        synopsis = synopsis[:500] + "..."

    if score >= 8.5:
        opinion = "🔥 အရမ်းကောင်းတဲ့ Anime တစ်ပုဒ်ဖြစ်ပြီး စမ်းကြည့်သင့်ပါတယ်။"
    elif score >= 7.5:
        opinion = "✨ Rating ကောင်းပြီး Anime ကြည့်သူတွေအတွက် စမ်းကြည့်ဖို့ တန်ပါတယ်။"
    elif score >= 6.5:
        opinion = "👍 ပေါ့ပေါ့ပါးပါး ကြည့်ချင်ရင် ရွေးချယ်လို့ကောင်းပါတယ်။"
    else:
        opinion = "🎬 ကိုယ်တိုင်ကြည့်ပြီး ဆုံးဖြတ်ကြည့်သင့်တဲ့ Anime တစ်ပုဒ်ပါ။"

    genre_text = " • ".join(genres[:5]) if genres else "Unknown"

    return (
        f"📝 <b>Review</b>\n"
        f"{opinion}\n\n"
        f"📖 <b>Synopsis</b>\n"
        f"{synopsis}\n\n"
        f"🎭 <b>Genre:</b> {genre_text}"
    )


def post_anime(anime):
    title = anime.get("title") or "Unknown Anime"
    title_en = anime.get("title_english")
    score = anime.get("score") or "N/A"
    episodes = anime.get("episodes") or "N/A"
    year = anime.get("year") or "N/A"

    image = (
        anime.get("images", {})
        .get("jpg", {})
        .get("large_image_url")
    )

    if not image:
        image = (
            anime.get("images", {})
            .get("jpg", {})
            .get("image_url")
        )

    review = make_review(anime)

    text = (
        f"🎬 <b>ANIME RADAR — DAILY RANDOM</b>\n\n"
        f"🍿 <b>{title}</b>\n"
    )

    if title_en and title_en != title:
        text += f"🌐 {title_en}\n"

    text += (
        f"⭐ <b>Rating:</b> {score}/10\n"
        f"📺 <b>Episodes:</b> {episodes}\n"
        f"📅 <b>Year:</b> {year}\n\n"
        f"{review}\n\n"
        f"━━━━━━━━━━━━━━\n"
        f"🤖 @AM_Radar"
    )

    if image:
        telegram(
            "sendPhoto",
            {
                "chat_id": CHANNEL,
                "photo": image,
                "caption": text,
                "parse_mode": "HTML",
            },
        )
    else:
        telegram(
            "sendMessage",
            {
                "chat_id": CHANNEL,
                "text": text,
                "parse_mode": "HTML",
            },
        )


def main():
    posted = load_posted()

    anime = get_random_anime(posted)

    if not anime:
        print("Could not find a suitable anime.")
        return

    post_anime(anime)

    posted.add(str(anime["mal_id"]))
    save_posted(posted)

    print("Posted:", anime.get("title"))


if __name__ == "__main__":
    main()

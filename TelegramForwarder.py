import re
import requests
import asyncio
import logging
import os
from random import randint

from telethon import TelegramClient, errors
from dotenv import load_dotenv

from amazon_api_client_FIXED import AmazonApiClient
from ai_utils import generate_hashtags

# === Load ENV ===
load_dotenv()

# === Logging ===
logging.basicConfig(
    filename="bot.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

class TelegramForwarder:
    def __init__(self, api_id, api_hash, phone_number, partner_tag, access_key, secret_key):
        self.api_id = api_id
        self.api_hash = api_hash
        self.phone_number = phone_number
        self.partner_tag = partner_tag

        self.amazon_client = AmazonApiClient(access_key, secret_key, partner_tag)
        self.client = TelegramClient(f"session_{phone_number}", api_id, api_hash)

    def unshorten_url(self, url):
        try:
            response = requests.get(url, allow_redirects=True, timeout=10)
            return response.url
        except Exception:
            return url

    def modify_amazon_link(self, text):
        if not text:
            return None

        urls = re.findall(r'https?://\S+', text)
        for url in urls:
            expanded = self.unshorten_url(url)

            asin_match = re.search(r'/dp/([A-Z0-9]{10})', expanded) \
                or re.search(r'(B0[A-Z0-9]{8})', expanded)

            if not asin_match:
                continue

            asin = asin_match.group(1)
            try:
                api_link = self.amazon_client.lookup_asin(asin)
                if f"tag={self.partner_tag}" not in api_link:
                    raise ValueError("Invalid tag")
                return re.sub(r'https?://\S+', api_link, text)

            except Exception:
                fallback = f"https://www.amazon.com/dp/{asin}/?tag={self.partner_tag}"
                return re.sub(r'https?://\S+', fallback, text)

        return None

    async def connect(self):
        await self.client.connect()

        if not await self.client.is_user_authorized():
            await self.client.send_code_request(self.phone_number)
            try:
                code = input("📩 Enter Telegram code: ")
                await self.client.sign_in(self.phone_number, code)
            except errors.SessionPasswordNeededError:
                password = input("🔐 Two-step password: ")
                await self.client.sign_in(password=password)

    async def forward_loop(self, source_ids, dest_ids):
        await self.connect()

        forwarded_cache = {sid: set() for sid in source_ids}

        while True:
            for sid in source_ids:
                try:
                    messages = await self.client.get_messages(sid, limit=1)
                    if not messages:
                        continue

                    msg = messages[0]
                    if msg.id in forwarded_cache[sid]:
                        continue

                    new_text = self.modify_amazon_link(msg.text or "")
                    if not new_text:
                        logging.info("Skip: no valid Amazon link")
                        continue

                    default_hashtags = [
                        "#AmazonFinds", "#TrendingNow", "#DealsOfTheDay",
                        "#WalmartDeals", "#BestBuyDeals", "#TodaysDeals",
                        "#TiktokHotTrend", "#HotTrendDeals", "#KrazyCouponLady"
                    ]

                    hashtags = default_hashtags + generate_hashtags(new_text)
                    caption = new_text + "\n\n" + " ".join(hashtags)

                    for did in dest_ids:
                        if msg.media:
                            await self.client.send_file(did, msg.media, caption=caption)
                        else:
                            await self.client.send_message(did, caption)

                        logging.info(f"Forwarded {msg.id} from {sid} → {did}")

                    forwarded_cache[sid].add(msg.id)

                except Exception as e:
                    logging.error(f"Error on chat {sid}: {e}")

            await asyncio.sleep(randint(6, 10))


async def main():
    try:
        api_id = int(os.getenv("API_ID"))
        api_hash = os.getenv("API_HASH")
        phone = os.getenv("PHONE")

        tag = os.getenv("AMAZON_PARTNER_TAG")
        access = os.getenv("AMAZON_ACCESS_KEY")
        secret = os.getenv("AMAZON_SECRET_KEY")

        source_ids = [int(x) for x in os.getenv("SOURCE_CHAT_IDS", "").split(",") if x]
        dest_ids = [int(x) for x in os.getenv("TARGET_CHAT_IDS", "").split(",") if x]

        if not all([api_id, api_hash, phone, tag, access, secret]):
            raise ValueError("Missing ENV variables")

    except Exception as e:
        print(f"❌ ENV ERROR: {e}")
        return

    bot = TelegramForwarder(api_id, api_hash, phone, tag, access, secret)
    print("🚀 Telegram Forwarder started")
    await bot.forward_loop(source_ids, dest_ids)


if __name__ == "__main__":
    asyncio.run(main())

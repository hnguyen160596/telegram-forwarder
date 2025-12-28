# telegram_forwarder.py
import re
import requests
import asyncio
import logging
from random import randint
from telethon.sync import TelegramClient
from telethon import errors
from telethon.tl.types import MessageMediaPhoto, MessageMediaDocument
from amazon_api_client_FIXED import AmazonApiClient
from ai_utils import generate_hashtags
from dotenv import load_dotenv
import os
load_dotenv()

# === Logging ===
logging.basicConfig(filename="bot.log", level=logging.INFO, format="%(asctime)s - %(message)s")

class TelegramForwarder:
    def __init__(self, api_id, api_hash, phone_number, partner_tag, access_key, secret_key):
        self.api_id = api_id
        self.api_hash = api_hash
        self.phone_number = phone_number
        self.partner_tag = partner_tag
        self.amazon_client = AmazonApiClient(access_key, secret_key, partner_tag)
        self.client = TelegramClient('session_' + phone_number, api_id, api_hash)

    def unshorten_url(self, url):
        try:
            session = requests.Session()
            response = session.get(url, allow_redirects=True, timeout=10)
            return response.url
        except:
            return url

    def shorten_link(self, url):
        return url

    def modify_amazon_link(self, text):
        if not text:
            return None

        urls = re.findall(r'https?://\S+', text)
        for url in urls:
            expanded_url = self.unshorten_url(url)

            asin_match = re.search(r'/dp/([A-Z0-9]{10})', expanded_url)
            if not asin_match:
                asin_match = re.search(r'(B0[A-Z0-9]{8})', expanded_url)

            if asin_match:
                asin = asin_match.group(1)
                try:
                    api_link = self.amazon_client.lookup_asin(asin)
                    if f"tag={self.partner_tag}" not in api_link:
                        raise ValueError("Wrong tag")
                    return re.sub(r'https?://[^\s]+', api_link, text)
                except Exception as e:
                    fallback_link = f"https://www.amazon.com/dp/{asin}/?tag={self.partner_tag}"
                    if f"tag={self.partner_tag}" not in fallback_link:
                        return None  # Bỏ qua nếu không thể build link đúng tag
                    return re.sub(r'https?://[^\s]+', fallback_link, text)

        return None  # Không tìm được link hợp lệ

    async def connect_client(self):
        await self.client.connect()
        if not await self.client.is_user_authorized():
            await self.client.send_code_request(self.phone_number)
            try:
                await self.client.sign_in(self.phone_number, input('Enter the code: '))
            except errors.rpcerrorlist.SessionPasswordNeededError:
                password = input('Two-step verification is enabled. Enter your password: ')
                await self.client.sign_in(password=password)

    async def forward_messages(self, source_chat_ids, destination_channel_ids):
        await self.connect_client()
        forwarded_ids = {chat_id: set() for chat_id in source_chat_ids}

        while True:
            for chat_id in source_chat_ids:
                try:
                    messages = await self.client.get_messages(chat_id, limit=1)
                    if not messages:
                        continue

                    message = messages[0]
                    if message.id in forwarded_ids[chat_id]:
                        continue

                    original_text = message.text or ""
                    modified_text = self.modify_amazon_link(original_text)
                    if not modified_text:
                        print("⛔️ Bỏ qua vì không có link Amazon hợp lệ")
                        continue

                    # 🔧 Thêm hashtag mặc định
                    default_hashtags = ["#AmazonFinds", "#TrendingNow", "#DealsOfTheDay", "#WalmartDeals", "#BestBuyDeals", "#TodaysDeals", "#TiktokHotTrend", "#HotTrendDeals", "#KrazyCouponLady"]
                    hashtags = default_hashtags + generate_hashtags(modified_text)
                    full_text = modified_text + "\n\n" + " ".join(hashtags)

                    for dest_id in destination_channel_ids:
                        if message.media:
                            await self.client.send_file(dest_id, message.media, caption=full_text)
                        else:
                            await self.client.send_message(dest_id, full_text)
                        print(f"✅ Đã forward từ {chat_id} đến {dest_id}")

                    forwarded_ids[chat_id].add(message.id)
                    logging.info(f"Forwarded message {message.id} from {chat_id}")

                except Exception as e:
                    logging.error(f"Error while forwarding from {chat_id}: {e}")
            await asyncio.sleep(randint(6, 10))


# === Load credentials ===
def read_credentials():
    try:
        with open("credentials.txt", "r") as f:
            lines = f.read().strip().splitlines()
            return tuple(lines)
    except:
        return (None,) * 6


async def main():
    creds = read_credentials()
    if None in creds:
        print("⚠️ Lỗi credentials.txt")
        return

    api_id, api_hash, phone, tag, access, secret = creds
    forwarder = TelegramForwarder(api_id, api_hash, phone, tag, access, secret)

    print("🔁 Forward bot ready")
    sources = os.getenv("SOURCE_CHAT_IDS", "").split(",")
    dests = os.getenv("TARGET_CHAT_IDS", "").split(",")

    source_ids = [int(i.strip()) for i in sources if i.strip()]
    dest_ids = [int(i.strip()) for i in dests if i.strip()]

    await forwarder.forward_messages(source_ids, dest_ids)

if __name__ == "__main__":
    asyncio.run(main())

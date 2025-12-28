import asyncio
from telethon.sync import TelegramClient
from telethon import errors

async def list_chats(api_id, api_hash, phone_number):
    client = TelegramClient('session_' + phone_number, api_id, api_hash)
    await client.connect()

    if not await client.is_user_authorized():
        await client.send_code_request(phone_number)
        try:
            await client.sign_in(phone_number, input('Enter the code: '))
        except errors.rpcerrorlist.SessionPasswordNeededError:
            password = input('Two-step verification is enabled. Enter your password: ')
            await client.sign_in(password=password)

    dialogs = await client.get_dialogs()
    with open(f"chats_of_{phone_number}.txt", "w", encoding="utf-8") as f:
        for dialog in dialogs:
            print(f"Chat ID: {dialog.id}, Title: {dialog.title}")
            f.write(f"Chat ID: {dialog.id}, Title: {dialog.title}\n")

    print(f"\n✅ Đã lưu toàn bộ Chat ID vào file: chats_of_{phone_number}.txt")
    await client.disconnect()

def read_credentials():
    try:
        with open("credentials.txt", "r") as f:
            lines = f.readlines()
            api_id = lines[0].strip()
            api_hash = lines[1].strip()
            phone_number = lines[2].strip()
            return api_id, api_hash, phone_number
    except FileNotFoundError:
        print("⚠️ Không tìm thấy credentials.txt")
        return None, None, None

if __name__ == "__main__":
    api_id, api_hash, phone_number = read_credentials()

    if api_id and api_hash and phone_number:
        asyncio.run(list_chats(api_id, api_hash, phone_number))
    else:
        print("❌ Lỗi: Thiếu thông tin API ID, API Hash hoặc Phone Number trong credentials.txt")

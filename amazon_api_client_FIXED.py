import requests
import hashlib
import hmac
import datetime
import json

class AmazonApiClient:
    def __init__(self, access_key, secret_key, partner_tag):
        self.access_key = access_key
        self.secret_key = secret_key
        self.partner_tag = partner_tag
        self.region = "us-east-1"
        self.service = "ProductAdvertisingAPI"
        self.endpoint = "https://webservices.amazon.com/paapi5/getitems"

    def sign(self, key, msg):
        return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()

    def get_signature_key(self, date_stamp):
        k_date = self.sign(("AWS4" + self.secret_key).encode("utf-8"), date_stamp)
        k_region = self.sign(k_date, self.region)
        k_service = self.sign(k_region, self.service)
        k_signing = self.sign(k_service, "aws4_request")
        return k_signing

    def lookup_asin(self, asin):
        print(f"🔍 Gửi request Amazon API với ASIN: {asin}")
        host = "webservices.amazon.com"
        uri = "/paapi5/getitems"
        method = "POST"
        content_type = "application/json; charset=utf-8"
        amz_target = "com.amazon.paapi5.v1.ProductAdvertisingAPIv1.GetItems"

        now = datetime.datetime.utcnow()
        amz_date = now.strftime("%Y%m%dT%H%M%SZ")
        date_stamp = now.strftime("%Y%m%d")

        payload = {
            "ItemIds": [asin],
            "Resources": ["ItemInfo.Title", "DetailPageURL"],
            "PartnerTag": self.partner_tag,
            "PartnerType": "Associates",
            "Marketplace": "www.amazon.com"
        }

        json_payload = json.dumps(payload)
        content_hash = hashlib.sha256(json_payload.encode("utf-8")).hexdigest()

        canonical_headers = (
            f"content-type:{content_type}\n"
            f"host:{host}\n"
            f"x-amz-date:{amz_date}\n"
            f"x-amz-target:{amz_target}\n"
        )
        signed_headers = "content-type;host;x-amz-date;x-amz-target"
        canonical_request = f"{method}\n{uri}\n\n{canonical_headers}\n{signed_headers}\n{content_hash}"

        algorithm = "AWS4-HMAC-SHA256"
        credential_scope = f"{date_stamp}/{self.region}/{self.service}/aws4_request"
        string_to_sign = f"{algorithm}\n{amz_date}\n{credential_scope}\n{hashlib.sha256(canonical_request.encode('utf-8')).hexdigest()}"

        signing_key = self.get_signature_key(date_stamp)
        signature = hmac.new(signing_key, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

        headers = {
            "Content-Type": content_type,
            "X-Amz-Date": amz_date,
            "X-Amz-Target": amz_target,
            "Authorization": (
                f"{algorithm} Credential={self.access_key}/{credential_scope}, "
                f"SignedHeaders={signed_headers}, Signature={signature}"
            ),
        }

        try:
            response = requests.post(self.endpoint, data=json_payload, headers=headers, timeout=10)
            if response.status_code == 200:
                data = response.json()
                return data["ItemsResult"]["Items"][0]["DetailPageURL"]
            else:
                print(f"⚠️ Amazon API Error {response.status_code}: {response.text}")
                raise Exception("API Error")
        except Exception as e:
            print(f"⚠️ Lỗi API, fallback tự build link sạch: {e}")
            return f"https://www.amazon.com/dp/{asin}/?tag={self.partner_tag}"

if __name__ == "__main__":
    client = AmazonApiClient(
        "AKPA6R5GYQ1746210519",
        "2hv12au36ZQj3tNyrL4jpSQbe9cWy3cobMo8P7mp",
        "salesaholics99-20"
    )
    asin = "B0CXT2TPBY"  # Bạn có thể đổi ASIN khác
    print("🔍 Test Amazon API với ASIN:", asin)
    link = client.lookup_asin(asin)
    print("✅ Link trả về:", link)

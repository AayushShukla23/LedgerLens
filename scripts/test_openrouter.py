import os, json, requests
from dotenv import load_dotenv

load_dotenv()

key = os.getenv("OPENROUTER_API_KEY")
model = os.getenv("OPENROUTER_MODEL")

assert key and model, "Fill OPENROUTER_API_KEY and OPENROUTER_MODEL in .env"

text = "SYNTHETIC INVOICE No: INV-7781 Date: 12/03/2026 Vendor: Shree Paints PO: PO-1042 Total: Rs 10,030.00"

prompt = ("Extract invoice_number, invoice_date, vendor_name, po_number, total as JSON. "
          "Return ONLY JSON, no prose.\n\n" + text)

r = requests.post(
    "https://openrouter.ai/api/v1/chat/completions",
    headers={"Authorization": f"Bearer {key}"},
    json={"model": model, "temperature": 0,
          "response_format": {"type": "json_object"},
          "messages": [{"role": "user", "content": prompt}]},
    timeout=90,
)

print("HTTP status:", r.status_code)

if r.status_code != 200:
    print(r.text)
    raise SystemExit

data = r.json()
content = data["choices"][0]["message"]["content"]

print("Raw output:", content)
print("Usage:", data.get("usage"))

try:
    print("Parsed OK:", json.loads(content))
except json.JSONDecodeError as e:
    print("NOT valid JSON:", e)
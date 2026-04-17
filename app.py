import os, json, re, base64
import urllib.request, urllib.error
from flask import Flask, request, jsonify, send_from_directory
import fitz

app = Flask(__name__)
BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
FONT_REG  = os.path.join(BASE_DIR, "NanumGothic.ttf")
FONT_BOLD = os.path.join(BASE_DIR, "NanumGothicBold.ttf")

def extract_blocks(pdf_bytes):
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    pages = []
    for page_idx, page in enumerate(doc):
        blocks = []
        data = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)
        for block in data["blocks"]:
            if block["type"] != 0: continue
            for line in block["lines"]:
                for span in line["spans"]:
                    text = span["text"].strip()
                    if text:
                        blocks.append({"text":text,"bbox":span["bbox"],"size":span["size"],"color":span["color"],"flags":span["flags"]})
        pages.append({"width":page.rect.width,"height":page.rect.height,"blocks":blocks})
    doc.close()
    return pages

def needs_translation(t):
    if re.match(r'^[\d\s\.\-\+\/\(\)\\:,;]+$', t): return False
    if re.match(r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z.]+$', t): return False
    if re.match(r'^https?://', t): return False
    if len(t.strip()) <= 1: return False
    return True

def translate_blocks(pages, api_key):
    all_texts, idx = [], 0
    for page in pages:
        for blk in page["blocks"]:
            all_texts.append({"idx": idx, "text": blk["text"]}); idx += 1
    to_tr = [t for t in all_texts if needs_translation(t["text"])]
    if not to_tr:
        for page in pages:
            for blk in page["blocks"]: blk["translated"] = blk["text"]
        return pages
    input_json = json.dumps([{"i":t["idx"],"t":t["text"]} for t in to_tr], ensure_ascii=False)
    prompt = f'전문 이력서 번역가로서 아래 JSON의 "t" 값을 한국어로 번역하세요.\n규칙: 이름/이메일/URL/기술스택은 원문 유지, 직책/설명은 자연스러운 한국어 비즈니스체\n"i" 절대 변경 금지 / JSON 배열로만 응답\n형식: [{{"i":0,"t":"번역"}}]\n입력: {input_json}'
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
    body = json.dumps({"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"temperature":0.1,"maxOutputTokens":8192}}).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type":"application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=90) as resp:
        result = json.loads(resp.read())
    raw = result["candidates"][0]["content"]["parts"][0]["text"].strip()
    raw = re.sub(r'^\x60\x60\x60[a-z]*\n?|\n?\x60\x60\x60$', '', raw, flags=re.MULTILINE).strip()
    tm = {item["i"]: item["t"] for item in json.loads(raw)}
    idx = 0
    for page in pages:
        for blk in page["blocks"]:
            blk["translated"] = tm.get(idx, blk["text"]); idx += 1
    return pages

def get_bg(page, bbox):
    try:
        pix = page.get_pixmap(matrix=fitz.Matrix(1,1), clip=fitz.Rect(bbox)+fitz.Rect(-1,-1,1,1), alpha=False)
        s = pix.samples
        return (s[0]/255, s[1]/255, s[2]/255) if len(s) >= 3 else (1,1,1)
    except: return (1,1,1)

def render_pdf(orig_bytes, pages):
    doc = fitz.open(stream=orig_bytes, filetype="pdf")
    try:
        kr = fitz.Font(fontfile=FONT_REG)
        kb = fitz.Font(fontfile=FONT_BOLD)
    except:
        kr = kb = fitz.Font("helv")
    for pi, pd in enumerate(pages):
        if pi >= len(doc): break
        page = doc[pi]
        for blk in pd["blocks"]:
            orig, ko = blk["text"], blk.get("translated", blk["text"])
            if orig == ko: continue
            bbox = fitz.Rect(blk["bbox"])
            c = blk["color"]
            r, g, b = ((c>>16)&0xFF)/255, ((c>>8)&0xFF)/255, (c&0xFF)/255
            page.draw_rect(bbox, color=None, fill=get_bg(page, blk["bbox"]), overlay=True)
            font = kb if blk["flags"] & 16 else kr
            sz = blk["size"]
            for _ in range(15):
                if font.text_length(ko, fontsize=sz) <= bbox.width * 1.05: break
                sz *= 0.91
                if sz < 5: sz = 5; break
            page.insert_text((bbox.x0+1, bbox.y1-(bbox.height-sz)*0.15), ko, fontsize=sz, font=font, color=(r,g,b), overlay=True)
    buf = doc.tobytes(deflate=True); doc.close(); return buf

@app.route("/")
def index():
    return send_from_directory(BASE_DIR, "index.html")

@app.route("/translate", methods=["POST","OPTIONS"])
def translate():
    if request.method == "OPTIONS":
        resp = jsonify({})
        resp.headers["Access-Control-Allow-Origin"] = "*"
        resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
        return resp
    try:
        data = request.get_json(force=True)
        pdf_b64 = data.get("pdf",""); api_key = data.get("apiKey","").strip()
        if not pdf_b64: return jsonify(success=False, error="PDF 데이터가 없습니다.")
        if not api_key: return jsonify(success=False, error="API 키가 없습니다.")
        pdf_bytes = base64.b64decode(pdf_b64)
        pages = extract_blocks(pdf_bytes)
        if sum(len(p["blocks"]) for p in pages) == 0:
            return jsonify(success=False, error="텍스트를 추출할 수 없습니다.")
        pages = translate_blocks(pages, api_key)
        return jsonify(success=True, pdf=base64.b64encode(render_pdf(pdf_bytes, pages)).decode())
    except urllib.error.HTTPError as e:
        try: msg = json.loads(e.read().decode())["error"]["message"]
        except: msg = str(e)
        return jsonify(success=False, error=f"Gemini API 오류: {msg}")
    except Exception as e:
        return jsonify(success=False, error=f"서버 오류: {str(e)}")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8788))
    app.run(host="0.0.0.0", port=port)

# -*- coding: utf-8 -*-
"""本地 AI 助手网页版
用法: python local_ai_chat.py [端口]  (默认 8100)
浏览器打开 http://127.0.0.1:8100 或 http://192.168.2.95:8100 (手机)
"""
import json
import sys
import base64
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OLLAMA = "http://127.0.0.1:11434"

def ollama_chat(model, messages, images=None):
    payload = {"model": model, "messages": messages, "stream": False}
    if images:
        payload["images"] = images
    req = urllib.request.Request(
        OLLAMA + "/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=600) as r:
        data = json.loads(r.read())
    return data["message"]["content"]

PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0">
<title>本地 AI 助手</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Microsoft YaHei',sans-serif;background:#f0f2f5;height:100dvh;display:flex;flex-direction:column}
header{background:#1f2937;color:#fff;padding:12px 16px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px}
header h1{font-size:16px;font-weight:600}
header .badge{font-size:11px;color:#9ca3af}
#toolbar{display:flex;gap:8px;align-items:center}
select{background:#374151;color:#fff;border:1px solid #4b5563;border-radius:6px;padding:6px 10px;font-size:13px}
#chat{flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:12px}
.msg{max-width:85%;padding:10px 14px;border-radius:12px;font-size:14px;line-height:1.6;white-space:pre-wrap;word-break:break-word}
.user{align-self:flex-end;background:#2563eb;color:#fff;border-bottom-right-radius:4px}
.ai{align-self:flex-start;background:#fff;border:1px solid #e5e7eb;border-bottom-left-radius:4px}
.ai img{max-width:100%;border-radius:8px;margin-top:8px}
.loading{align-self:flex-start;background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:10px 14px;color:#6b7280;font-size:14px}
footer{background:#fff;border-top:1px solid #e5e7eb;padding:10px 12px;display:flex;gap:8px;align-items:flex-end}
#input{flex:1;border:1px solid #d1d5db;border-radius:8px;padding:10px 12px;font-size:14px;resize:none;height:44px;max-height:120px;font-family:inherit}
#send{background:#2563eb;color:#fff;border:none;border-radius:8px;padding:0 20px;height:44px;font-size:14px;cursor:pointer;flex-shrink:0}
#send:disabled{background:#9ca3af;cursor:not-allowed}
#imgBtn{background:#f3f4f6;border:1px solid #d1d5db;border-radius:8px;padding:0 14px;height:44px;font-size:13px;cursor:pointer;flex-shrink:0;color:#374151}
#imgPreview{display:none;align-self:center;max-height:60px;border-radius:6px}
@media(max-width:600px){.msg{max-width:92%}}
</style>
</head>
<body>
<header>
  <h1>本地 AI 助手</h1>
  <span class="badge">数据不出电脑 · Qwen 本机模型</span>
  <div id="toolbar">
    <select id="model">
      <option value="qwen3:14b">Qwen3-14B 对话</option>
      <option value="qwen2.5vl:7b">Qwen2.5-VL 看图</option>
    </select>
  </div>
</header>
<div id="chat"></div>
<footer>
  <img id="imgPreview">
  <button id="imgBtn" title="上传图片给视觉模型">📷</button>
  <textarea id="input" placeholder="输入问题，Enter 发送，Shift+Enter 换行"></textarea>
  <button id="send">发送</button>
</footer>
<script>
const chat=document.getElementById('chat'),input=document.getElementById('input'),
      send=document.getElementById('send'),modelSel=document.getElementById('model'),
      imgBtn=document.getElementById('imgBtn'),imgPreview=document.getElementById('imgPreview');
let history=[]; let imgData=null;

function addMsg(role,text,img){
  const d=document.createElement('div');
  d.className='msg '+role;
  d.textContent=text;
  if(img){const im=document.createElement('img');im.src=img;d.appendChild(im);}
  chat.appendChild(d); chat.scrollTop=chat.scrollHeight; return d;
}
function setLoading(on){
  const old=document.querySelector('.loading');
  if(on&&!old){const d=document.createElement('div');d.className='loading';d.textContent='思考中…';chat.appendChild(d);chat.scrollTop=chat.scrollHeight;}
  if(!on&&old)old.remove();
}
async function ask(){
  const text=input.value.trim(); if(!text)return;
  input.value=''; addMsg('user',text,imgData);
  history.push({role:'user',content:text});
  setLoading(true); send.disabled=true;
  try{
    const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({model:modelSel.value,messages:history,images:imgData?[imgData]:null})});
    const data=await r.json();
    if(data.error)throw new Error(data.error);
    setLoading(false);
    const d=addMsg('ai',data.reply);
    history.push({role:'assistant',content:data.reply});
  }catch(e){
    setLoading(false);
    addMsg('ai','出错：'+e.message);
  }finally{
    send.disabled=false; imgData=null; imgPreview.style.display='none'; imgPreview.src='';
    input.focus();
  }
}
send.onclick=ask;
input.addEventListener('keydown',e=>{
  if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();ask();}
});
imgBtn.onclick=()=>{
  const f=document.createElement('input');f.type='file';f.accept='image/*';
  f.onchange=()=>{if(!f.files[0])return;
    const rd=new FileReader();
    rd.onload=()=>{imgData=rd.result.split(',')[1];imgPreview.src=rd.result;imgPreview.style.display='block';modelSel.value='qwen2.5vl:7b';};
    rd.readAsDataURL(f.files[0]);};
  f.click();
};
</script>
</body>
</html>"""

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body = PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404); self.end_headers()

    def do_POST(self):
        if self.path == "/api/chat":
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length) or b"{}")
            model = data.get("model", "qwen3:14b")
            messages = data.get("messages", [])
            images = data.get("images")
            try:
                reply = ollama_chat(model, messages, images)
                body = json.dumps({"reply": reply}, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
            except Exception as e:
                body = json.dumps({"error": str(e)}, ensure_ascii=False).encode("utf-8")
                self.send_response(500)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404); self.end_headers()

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8100
    srv = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"本地 AI 助手已启动:")
    print(f"  电脑: http://127.0.0.1:{port}")
    print(f"  手机(同一局域网): http://192.168.2.95:{port}")
    srv.serve_forever()

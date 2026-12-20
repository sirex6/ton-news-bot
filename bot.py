"""NFT Scanner demo Telegram bot. Uses fictional test prices only."""
import asyncio, json, logging, os, urllib.request, urllib.parse, urllib.error
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log=logging.getLogger("nft-scanner")
# Backward-compatible fallback for the environment-variable name already set in Render.
TOKEN=os.getenv("BOT_TOKEN") or os.getenv("TOKEN_BOTTOKEN_BOT")
if not TOKEN or TOKEN=="PASTE_YOUR_NEW_BOT_TOKEN_HERE": raise SystemExit("BOT_TOKEN is not configured. Add it in Render Environment.")
API=f"https://api.telegram.org/bot{TOKEN}/"
DEMO_LISTINGS=[{"name":"Demo Gift #104","collection":"Demo Collection","buy":15.0,"offer":17.0},{"name":"Demo Gift #208","collection":"Demo Collection","buy":22.0,"offer":24.5},{"name":"Demo Gift #311","collection":"Demo Collection","buy":8.0,"offer":8.4},{"name":"Demo Gift #427","collection":"Demo Collection","buy":31.0,"offer":36.0}]
thresholds={}; alerts_enabled={}
def api_call(method,payload=None):
 data=urllib.parse.urlencode(payload or {}).encode(); req=urllib.request.Request(API+method,data=data)
 try:
  with urllib.request.urlopen(req,timeout=40) as response: result=json.loads(response.read().decode())
 except urllib.error.URLError as exc: raise RuntimeError(f"Telegram API connection error: {exc}") from exc
 if not result.get("ok"): raise RuntimeError(f"Telegram API error: {result}")
 return result["result"]
async def call(method,payload=None): return await asyncio.to_thread(api_call,method,payload)
def keyboard(uid):
 return json.dumps({"inline_keyboard":[[{"text":"−1%","callback_data":"threshold:-1"},{"text":"+1%","callback_data":"threshold:+1"}],[{"text":"−5%","callback_data":"threshold:-5"},{"text":"+5%","callback_data":"threshold:+5"}],[{"text":"🔎 Проверить демо-рынок","callback_data":"scan"}],[{"text":"🔔 Уведомления: вкл/выкл","callback_data":"toggle"}]]})
def panel_text(uid): return ("🧪 NFT Scanner — демонстрационный режим\n\nИспользуются только вымышленные тестовые цены. Реальные PORTAL/MRKT не подключены.\n\n"+f"Минимальная разница: {thresholds.get(uid,10):.0f}%\nАвтоуведомления: {'включены' if alerts_enabled.get(uid,False) else 'выключены'}")
async def send(chat_id,text,reply_markup=None):
 payload={"chat_id":chat_id,"text":text}
 if reply_markup: payload["reply_markup"]=reply_markup
 await call("sendMessage",payload)
def matches_for(threshold):
 found=[]
 for item in DEMO_LISTINGS:
  percent=(item["offer"]-item["buy"])/item["buy"]*100
  if percent>=threshold: found.append((item,percent,item["offer"]-item["buy"]))
 return found
async def handle_message(message):
 uid=message["from"]["id"]; chat_id=message["chat"]["id"]; text=message.get("text","")
 if text.startswith("/start") or text.startswith("/menu"):
  thresholds.setdefault(uid,10.0); alerts_enabled.setdefault(uid,False); await send(chat_id,panel_text(uid),keyboard(uid))
 elif text.startswith("/help"): await send(chat_id,"Команды: /start — открыть меню, /help — помощь.")
async def handle_callback(query):
 uid=query["from"]["id"]; data=query.get("data",""); msg=query.get("message",{}); chat_id=msg.get("chat",{}).get("id"); message_id=msg.get("message_id")
 thresholds.setdefault(uid,10.0); alerts_enabled.setdefault(uid,False)
 if data.startswith("threshold:"):
  delta=float(data.split(":",1)[1]); thresholds[uid]=min(100.0,max(1.0,thresholds[uid]+delta))
  await call("editMessageText",{"chat_id":chat_id,"message_id":message_id,"text":panel_text(uid),"reply_markup":keyboard(uid)})
  await call("answerCallbackQuery",{"callback_query_id":query["id"],"text":f"Порог: {thresholds[uid]:.0f}%"})
 elif data=="toggle":
  alerts_enabled[uid]=not alerts_enabled[uid]
  await call("editMessageText",{"chat_id":chat_id,"message_id":message_id,"text":panel_text(uid),"reply_markup":keyboard(uid)})
  await call("answerCallbackQuery",{"callback_query_id":query["id"],"text":"Настройка обновлена"})
 elif data=="scan":
  found=matches_for(thresholds[uid])
  if not found: result=f"Совпадений от {thresholds[uid]:.0f}% нет в демо-наборе."
  else:
   lines=[f"🔎 Демо-совпадения от {thresholds[uid]:.0f}%:\n"]
   for item,percent,diff in found: lines.append(f"🎁 {item['name']}\nКоллекция: {item['collection']}\nУсловная цена A: {item['buy']:.2f} TON\nУсловное предложение B: {item['offer']:.2f} TON\nРазница: +{diff:.2f} TON ({percent:.2f}%)\n")
   lines.append("⚠️ Все цены вымышлены — это проверка интерфейса."); result="\n".join(lines)
  await send(chat_id,result); await call("answerCallbackQuery",{"callback_query_id":query["id"]})
def start_health_server():
 from http.server import BaseHTTPRequestHandler,HTTPServer
 from threading import Thread
 class Handler(BaseHTTPRequestHandler):
  def do_GET(self):
   if self.path not in ("/","/healthz"): self.send_error(404); return
   body=b"ok"; self.send_response(200); self.send_header("Content-Type","text/plain"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
  def log_message(self,*args): pass
 server=HTTPServer(("0.0.0.0",int(os.getenv("PORT","10000"))),Handler); Thread(target=server.serve_forever,daemon=True).start()
async def main():
 me=await call("getMe"); log.info("Bot authorized as @%s",me.get("username","unknown")); offset=None; log.info("Polling started.")
 while True:
  payload={"timeout":25,"allowed_updates":json.dumps(["message","callback_query"])}
  if offset is not None: payload["offset"]=offset
  updates=await call("getUpdates",payload)
  for update in updates:
   offset=update["update_id"]+1
   try:
    if "message" in update: await handle_message(update["message"])
    elif "callback_query" in update: await handle_callback(update["callback_query"])
   except Exception: log.exception("Error processing update_id=%s",update.get("update_id"))
if __name__=="__main__":
 start_health_server()
 try: asyncio.run(main())
 except KeyboardInterrupt: log.info("Bot stopped.")
 except Exception as exc: log.error("%s",exc); raise SystemExit(1)

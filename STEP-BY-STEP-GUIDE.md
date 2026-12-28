# Step-by-Step Guide — App Save Karna, Chalana aur Dosto Ko Bhejna

## Part 1: App ko apne computer me save karo
1. `TradeView-App.zip` file download karo.
2. Us zip ko right-click karke **Extract All** karo (unzip karo).
3. Ek folder banega: **TradeView-App** — usi ko apna app samjho. Bas, app save ho gaya.

## Part 2: Laptop/Computer par app chalao (Python process)
Sirf pehli baar Python install karna hai, uske baad roz 10 second lagega.

**Pehli baar (sirf ek baar): Python install karo**
1. Browser me jao: **python.org** → Downloads → Windows wala installer download karo.
2. Installer chalao. Sabse important: install screen par **"Add python.exe to PATH"** tick karo, phir **Install Now** dabao.
3. Install khatam hone par "Setup was successful" aayega.

**Har baar app chalane ke liye:**
1. **TradeView-App** folder kholo.
2. Folder ke upar wale address bar me click karke `cmd` likho aur Enter dabao (black window khulegi).
3. Black window me ye likho aur Enter dabao:
   ```
   python server.py
   ```
   (Agar `python` na chale to `py server.py` try karo.)
4. Browser kholo aur address bar me likho: **http://localhost:8000**
5. App khul jayega — Gold (XAUUSD), BTC, Reliance sab live chalega.
6. Band karne ke liye: black window me `Ctrl+C` dabao ya window band kar do.

> Roz sirf steps 2–5 repeat karna hai. Black window band nahi karna jab tak app chalana hai.

## Part 3: Dost ko bhejna — Tarika A (file wala, sabse easy & private)
1. WhatsApp / email se dost ko **TradeView-App.zip** bhej do.
2. Dost apne laptop me Part 2 wale steps karega: Python install → unzip → `cmd` → `python server.py` → `http://localhost:8000`.
3. Dost ka watchlist/drawings uske browser me save honge, tumhara tumhare me — dono alag-alag, koi clash nahi.
4. Note: Dono ko chalane ke liye internet chahiye hota hai (free live data usi se aata hai).

## Part 4: Dost ko bhejna — Tarika B (online link, phone par bhi chalega)
Agar dost ke paas laptop nahi hai ya install nahi karna chahta, to online link banao (free hai):

1. **github.com** par free account banao.
2. New repository banao, naam do `TradeView-App` → Create.
3. "uploading an existing file" par click karke apni files upload karo — folder structure same rakho:
   - `server.py`
   - `static/index.html`
   - `static/lightweight-charts.js`
4. **render.com** par GitHub se login karo → **New +** → **Web Service** → apna repo select karo.
5. Settings me:
   - Runtime: **Python**
   - Build Command: `true`
   - Start Command: `python server.py`
   - Instance type: **Free**
6. **Create Web Service** dabao. 2–3 minute me ek link milega, jaise:
   `https://tradeview-app-xxxx.onrender.com`
7. Wahi link WhatsApp par dost ko bhej do — phone ya laptop kahin bhi khulega, koi install nahi.
8. Dhyaan do: Free wala app thodi der so jata hai. Pehli baar kholne par 30–60 second lag sakta hai — ghabrana nahi, 1 minute ruko ya refresh karo.
9. Link jiske paas hoga wohi khol payega, isliye link sirf dost ko bhejna, public jagah post mat karna. Password lock chahiye to chat me bol dena, laga dunga.

## Part 5: Dobara changes karna (future me)
1. Isi chat me aakar bolo kya change chahiye (jaise "password lock lagao", "ye symbol add karo").
2. Main app me change karke test kar dunga aur **naya ZIP** dunga.
3. Laptop par: purana TradeView-App folder delete karke naya ZIP unzip karo → `python server.py` chalao.
4. Online link update karna hai to: GitHub repo me nayi files upload karke purani replace kar do → Render 1–2 minute me khud naya version live kar dega.

## Part 6: Common problems aur hal
- **`python` command not recognized:** Python install karte time "Add to PATH" tick nahi hua hoga. Dobara install karke tick karo, ya `py server.py` try karo.
- **Black window band ho gayi / app ruk gaya:** Dobara folder me `cmd` kholo → `python server.py` chalao.
- **Browser me page nahi khulta:** Address bilkul `http://localhost:8000` likho (https nahi), aur server wali black window khuli rakho.
- **Data load nahi ho raha:** Internet on karo, symbol sahi likho (jaise `BTCUSDT`, `XAUUSD`, `RELIANCE.NS`), page refresh karo.
- **"Port already in use" error:** App pehle se chal raha hai kahin. Purani black window band karke dobara chalao.

## Ek line me summary
ZIP download karo → Python install karo (ek baar) → `python server.py` chalao → `http://localhost:8000` kholo = app ready. Dost ko ZIP bhej do (laptop wala tarika) ya Render link bana kar bhej do (phone wala tarika). Changes ke liye bas chat me bolo, naya ZIP mil jayega.

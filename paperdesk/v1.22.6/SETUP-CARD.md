# PaperDesk 1.20.0 — Monday setup card

Ek page. Isi order me karo.

---

## 1. Watchlist me kya daalna hai

**Sirf teen FUTURES:**

```
NFO:NIFTY<exp>FUT          e.g. NIFTY25AUGFUT
NFO:BANKNIFTY<exp>FUT
BFO:SENSEX<exp>FUT
```

**Kyun sirf FUT:** signal FUT ke bands se aata hai. Index (NIFTY 50, SENSEX)
me volume hi nahi hota → VWAP nahi banta → koi band nahi. Auto-pilot bhi
`...FUT` naam dhoondhta hai, index ko ignore karta hai.

**Options add karne ki zaroorat NAHI.** Jab auto entry legi, wo ATM strike ko
khud subscribe karke 3 second bhaav ka intezaar karti hai. Bhaav na aaya to
skip kar deti hai aur log me likh deti hai — tab us strike ko watchlist me
daal dena.

**Chain ke 11 strikes bhi mat daalo.** Chain tab khud unhe chupchaap subscribe
karta hai. Watchlist me daalne se wo "quiet set" se bahar aa jate hain aur har
strike apne zone alerts bhejne lagta hai — shor ho jayega.

**Exception:** multichart pe jo CE/PE aap khud dekhti ho (mirror ke liye) — wo
do watchlist me daalo. Tabhi unpe poora engine chalta hai aur shaam ko unka
replay bhi milta hai.

---

## 2. Watchlist kaafi NAHI hai — chart bhi khulna chahiye

Ye 1.19.0 me badla tha, aur sabse zaroori baat yahi hai.

| kya chahiye | kahan se aata hai |
|---|---|
| price, OI, CVD, volume profile, fills, recording | **watchlist** (stream) |
| **VWAP, sigma, bands, z, zone, pocket, verdict** | **chart** (aapki study) |

PaperDesk ab apna sigma nahi banata — **aapke chart ki band study padhta hai.**
Iska matlab: jis instrument ka **chart khula nahi hai**, uska **verdict nahi
milega** — chahe wo watchlist me ho.

To har us index ke liye jispe auto chalana hai:

- uska **FUT chart khula ho**
- uspe aapki **VWAP + standard deviation study lagi ho** (wahi jo abhi lagi hai)
- timeframe koi bhi chalega

Chart band kar diya → 90 second me us index ka verdict chup ho jayega. Ye jaan
ke aisa banaya hai (galat number dene se chup rehna behtar hai), aur panel me
saaf likha aayega: *"Chart se numbers nahi aa rahe"*.

---

## 3. Practical setup (charts limited hain)

Multichart me 2 charts aate hain, to teeno index + CE/PE mirror ek saath nahi
samayenge. Monday ke liye sujhav:

**Screen 1 —** NIFTY FUT chart (study ke saath). Yahi main signal hai.
**Screen 2 —** multichart: BANKNIFTY FUT + SENSEX FUT, ya jis din mirror dekhna
ho to CE + PE.

Jinke chart khule honge, unke verdict + auto entries chalengi. Baaki indices
watchlist me rahenge — unka price, OI, CVD aur **recording** chalti rahegi, bas
verdict nahi banega. Shaam ko unka replay tab bhi chalega.

**Behtar tarika:** Monday ko **sirf NIFTY** pe auto chalao (Auto tab me baaki do
ka checkbox hata do). Ek index, poora dhyaan, saaf data. Jab wo theek chale, tab
baaki jodo.

---

## 4. SENSEX ke liye ek warning

SENSEX ke **options** khoob chalte hain, par SENSEX **future** patla hai — kam
volume. Kam volume matlab VWAP aur bands bhi patle aur jhatakedaar. Monday ko
SENSEX FUT ka chart khol ke pehle **aankhon se dekho** ki bands theek ban rahe
hain ya nahi. Agar bekaar lag rahe hain, SENSEX ka checkbox off rakho aur NIFTY
+ BANKNIFTY pe chalao.

---

## 5. Chalane se pehle 60 second ka check

1. Panel kholo → **footer ka health chip** dekho. Problem hai to wahin likha
   hoga.
2. Panel me **VIEW ONLY** to nahi likha? Likha hai matlab doosra Kite tab engine
   chala raha hai — usko band karo, warna alerts wahan ja rahe honge.
3. **Diagnostics** kholo. In cheezon pe nazar:
   - *"Auto-pilot enabled but its futures aren't streaming"* → FUT watchlist me
     nahi hai
   - *"No sigma — the chart isn't supplying it"* → us index ka chart khulo
   - *"Band multipliers not confirmed"* → nahi aana chahiye, 1.20.0 me `[1,2,3]`
     default hai. Aaye to Funds tab me set karo.
   - *"BFO not loaded"* → SENSEX kaam nahi karega
   - *"Chart doosre din pe khada hai"* → chart purane din pe framed hai (import
     ke baad hota hai), aaj pe wapas lao
4. Auto tab → master switch **ON**, jo index chahiye unke checkbox, max trades
   4 (ya jo theek lage).

---

## 6. Din ke baad

- Chart pe markers **poora din** rehte hain — 3:30 ke baad screenshot le lena,
  weekly review ke liye.
- Replay tab → aaj ka din list me aa jayega (recorder chalta raha hoga).
- Us din ko replay karo aur **Auto ON** rakho — ab wo us din ka apna sigma
  padhega (`own-replay` likha aayega, aur wahi sahi hai).
- Auto log me har entry, exit aur **skip wajah ke saath** milega. Yehi wo data
  hai jispe coil & blast ke thresholds tay karenge — andaza nahi.

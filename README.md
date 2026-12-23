# Truck Route Weather

[Türkçe](#türkçe)

A web app that helps a truck driver pick the safest route for a trip. It compares up to three routes, checks the forecast at the time the truck is expected to reach each checkpoint, and recommends one route based on weather risk, load weight and travel time.

Built with React and Django.

## What it does

- Takes an origin, a destination, a departure time and a load weight
- Finds up to three routes for a truck of that weight
- Checks the weather every 10, 25 or 50 miles
- Shows the routes, checkpoints, ETAs and risk levels on a map
- Shows a weather heatmap around the routes for the 48 hours after departure

## Running it locally

You need Python 3.12 or newer and Node.js 22.12 or newer. No API keys or database are required.

Backend:

```
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py runserver
```

On macOS or Linux, activate the environment with `source .venv/bin/activate`.

Frontend, in a second terminal:

```
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The dev server forwards `/api` requests to Django on port 8000.

If you run `npm run build` in `frontend`, Django serves the built app itself at http://localhost:8000. Restart Django after the first build.

## Tests

```
cd backend
python manage.py test
```

The tests cover the risk limits, the load rules, route ranking, arrival times and the routing fallback. They don't call any external service.

## How it works

**Routes.** Routes come from Valhalla with its truck profile. The weight sent is the load plus 33,000 lb for the empty truck. When Valhalla returns fewer than three routes, the app looks for more by going through a highway point to the side of the main route. Results that mostly follow a road already in the list, or take more than 1.5 times as long as the fastest route, are dropped. If Valhalla can't handle the trip, the app uses OSRM and shows a note that the routes are not truck specific.

**Weather.** Each checkpoint has an ETA, and the Open-Meteo forecast is read for that time. Forecasts are cached for 30 minutes.

**Risk.** Each checkpoint gets the worst of its wind, rain and snow levels.

| Condition | Low | Moderate | High | Severe | No Travel |
| --- | --- | --- | --- | --- | --- |
| Wind (mph) | under 25 | 25-34 | 35-44 | 45-54 | 55 or more |
| Rain (in/hr) | under 0.10 | 0.10-0.25 | 0.25-0.50 | 0.50-1.00 | over 1.00 |
| Snow (in/hr) | under 0.5 | 0.5-1.0 | 1.0-2.0 | 2.0-3.0 | over 3.0 |

Heavy loads make wind more dangerous:

- Over 30,000 lb, wind of 45 mph or more is No Travel
- Over 40,000 lb, wind of 35 to 44 mph is Severe

The road between two checkpoints takes the higher risk of the two.

**Recommendation.** Routes are compared in this order:

1. No Travel conditions (a route without them always wins)
2. Fewest Severe miles
3. Fewest High miles
4. Lowest average risk
5. Shortest travel time

Average risk is rounded to steps of 0.25 before comparing, so a tiny difference doesn't cause a long detour. If every route has No Travel conditions, the app recommends none and suggests leaving later.

**Heatmap.** The browser gets all 48 hours in one request and draws them on a canvas, so moving the slider doesn't call the server.

## Project structure

```
backend/
  config/            Django settings and URLs
  trips/
    views.py         API endpoints
    serializers.py   input validation
    planner.py       checkpoints, ETAs and recommendation
    routing.py       Valhalla and OSRM
    weather.py       Open-Meteo forecasts and cache
    risk.py          risk limits and load rules
    corridor.py      heatmap grid
    geocoding.py     place search
    tests/
frontend/
  src/
    components/      form, map, route list, checkpoint table, forecast panel
    lib/             API calls, heatmap drawing, formatting
```

## API

| Endpoint | Purpose |
| --- | --- |
| `GET /api/places/?q=` | Place suggestions |
| `POST /api/plan/` | Routes, checkpoints and the recommendation |
| `POST /api/heatmap/` | 48-hour weather grid around the routes |

## Limitations

- Risk uses sustained wind. Gusts are shown in the checkpoint popup but don't change the level.
- ETAs don't include traffic, fuel stops or rest breaks.
- Departure can be at most five days ahead.
- Place search covers the US, Canada and Mexico.
- The routing and weather services are free public ones, so they can be slow or limit requests.

---

## Türkçe

Kamyon şoförünün bir sefer için en güvenli rotayı seçmesine yardım eden bir web uygulaması. En fazla üç rotayı karşılaştırır, kamyonun her kontrol noktasına varacağı saatteki hava tahminine bakar ve hava riski, yük ağırlığı ve yol süresine göre bir rota önerir.

React ve Django ile yazıldı.

### Neler yapıyor

- Başlangıç, varış, kalkış saati ve yük ağırlığını alır
- Bu ağırlıktaki bir kamyon için en fazla üç rota bulur
- Hava durumunu 10, 25 veya 50 milde bir kontrol eder
- Rotaları, kontrol noktalarını, varış saatlerini ve risk seviyelerini haritada gösterir
- Kalkıştan sonraki 48 saat için rotaların çevresinde hava durumu ısı haritası gösterir

### Bilgisayarda çalıştırma

Python 3.12 veya üstü ve Node.js 22.12 veya üstü gerekir. API anahtarı ya da veritabanı gerekmez.

Backend:

```
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py runserver
```

macOS veya Linux'ta ortamı `source .venv/bin/activate` ile açın.

Frontend, ikinci bir terminalde:

```
cd frontend
npm install
npm run dev
```

http://localhost:5173 adresini açın. Geliştirme sunucusu `/api` isteklerini 8000 portundaki Django'ya iletir.

`frontend` içinde `npm run build` çalıştırırsanız derlenen uygulamayı Django http://localhost:8000 adresinde kendisi sunar. İlk derlemeden sonra Django'yu yeniden başlatın.

### Testler

```
cd backend
python manage.py test
```

Testler risk sınırlarını, yük kurallarını, rota sıralamasını, varış saatlerini ve yedek rota servisine geçişi kapsar. Dış servislere istek atmazlar.

### Nasıl çalışıyor

**Rotalar.** Rotalar Valhalla'nın kamyon profilinden gelir. Gönderilen ağırlık, yük ile boş kamyonun 33.000 lb ağırlığının toplamıdır. Valhalla üçten az rota verirse uygulama, ana rotanın yanındaki bir karayolu noktasından geçerek yeni rotalar arar. Listedeki bir rotayla büyük ölçüde aynı yolu izleyen veya en hızlı rotanın 1,5 katından uzun süren sonuçlar elenir. Valhalla seferi hesaplayamazsa OSRM kullanılır ve rotaların kamyona özel olmadığı ekranda belirtilir.

**Hava durumu.** Her kontrol noktasının tahmini bir varış saati vardır ve Open-Meteo tahmini o saat için okunur. Tahminler 30 dakika önbellekte tutulur.

**Risk.** Her kontrol noktası rüzgâr, yağmur ve kar seviyelerinden en kötüsünü alır. Sınırlar [yukarıdaki tabloda](#how-it-works).

Ağır yük, rüzgârı daha tehlikeli hale getirir:

- 30.000 lb üzerinde, 45 mph ve üstü rüzgâr No Travel sayılır
- 40.000 lb üzerinde, 35-44 mph rüzgâr Severe sayılır

İki kontrol noktası arasındaki yol, ikisinden yüksek olan riski alır.

**Öneri.** Rotalar şu sırayla karşılaştırılır:

1. No Travel koşulları (bunların olmadığı rota her zaman öne geçer)
2. En az Severe mil
3. En az High mil
4. En düşük ortalama risk
5. En kısa süre

Ortalama risk karşılaştırılmadan önce 0,25'lik adımlara yuvarlanır, böylece çok küçük bir fark uzun bir yol değişikliğine neden olmaz. Bütün rotalarda No Travel koşulu varsa uygulama hiçbirini önermez ve daha geç çıkmayı tavsiye eder.

**Isı haritası.** Tarayıcı 48 saatin tamamını tek istekte alır ve canvas üzerine çizer. Kaydırıcıyı oynatmak sunucuya istek göndermez.

Klasör yapısı ve API adresleri için [Project structure](#project-structure) ve [API](#api) bölümlerine bakabilirsiniz.

### Sınırlamalar

- Risk, sürekli rüzgâr hızına göre hesaplanır. Ani rüzgârlar kontrol noktası penceresinde görünür ama seviyeyi değiştirmez.
- Varış saatlerine trafik, yakıt ve dinlenme molaları dahil değildir.
- Kalkış en fazla beş gün sonrası için seçilebilir.
- Yer araması ABD, Kanada ve Meksika'yı kapsar.
- Rota ve hava durumu servisleri ücretsiz ve herkese açıktır, bu yüzden yavaşlayabilir veya istek sayısını sınırlayabilirler.

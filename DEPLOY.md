# Serverga o'rnatish (Docker)

Serverda bo'lishi kerak: Docker va Docker Compose v2 (`docker compose version`).

## 1. Kodni olish

```bash
git clone https://github.com/bahodir01/sklad-platform.git
cd sklad-platform
# keyingi yangilanishlarda:  git pull
```

## 2. Sozlamalar (.env)

```bash
cp .env.prod.example .env
nano .env
```

Har bir `CHANGE_ME`ni o'zgartiring. Tasodifiy qiymat yaratish: `openssl rand -hex 32`.

- `WEB_PORT`: sayt ochiladigan port (sukut bo'yicha 80).
- `REFRESH_COOKIE_SECURE`: sayt HTTPS orqali ochilsa `true`, oddiy http bo'lsa `false`.
- `INTEGRATION_SECRET_KEY`: o'rnatgandan keyin **o'zgartirmang**, chunki Telegram tokenlari shu kalit bilan shifrlanadi.
- `POSTGRES_PASSWORD`: serverda baza avval `docker-compose.yml` bilan yaratilgan bo'lsa, `POSTGRES_PASSWORD=sklad` qoldiring. Aks holda api bazaga ulana olmaydi, chunki parol faqat baza birinchi marta yaratilganda o'rnatiladi.

## 3. Ishga tushirish

```bash
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml ps
```

Sayt `http://SERVER_IP` manzilida ochiladi (`WEB_PORT` 80 bo'lmasa, `http://SERVER_IP:WEB_PORT`).
Baza migratsiyalari api ishga tushganda o'zi bajariladi.

## 4. Birinchi administrator

```bash
docker compose -f docker-compose.prod.yml exec -e SEED_ADMIN_PASSWORD='kuchli-parol' api python -m app.seed
```

Login: `admin`, parol esa yuqorida berilgan parol.

## Yangilash

```bash
git pull
docker compose -f docker-compose.prod.yml up -d --build
```

## Muammo bo'lsa

```bash
docker compose -f docker-compose.prod.yml ps -a
docker compose -f docker-compose.prod.yml logs --tail=100 api web notifier bot
```

## Eslatma

`docker-compose.yml` faqat lokal ishlab chiqish uchun. Serverda doim `-f docker-compose.prod.yml` bilan ishlang.
Serverda avval `docker-compose.yml` bilan ishga tushirilgan bo'lsa, uni to'xtating: `docker compose down`.
Ma'lumotlar o'chmaydi, chunki ikkala fayl ham bir xil `sklad_*` volume'laridan foydalanadi.

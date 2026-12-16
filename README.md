# SpaceCadet-Reborn

**هدف پروژه:** اجرای بومی بازی واقعی **3D Pinball for Windows – Space Cadet** (نسخهٔ شناخته‌شدهٔ Windows XP) روی Android؛ نه شبیه‌ساز ویندوز و نه بازی مشابه.

## مسیر فنی

این پروژه از موتور بازمهندسی‌شدهٔ بازی اصلی، یعنی [k4zmu2a/SpaceCadetPinball](https://github.com/k4zmu2a/SpaceCadetPinball)، و پورت Android آن استفاده می‌کند. کد Android در زیرماژول vendor/android-port به مخزن اصلی [fexed/Pinball-on-Android](https://github.com/fexed/Pinball-on-Android) متصل می‌شود تا تاریخچه، انتساب و مجوز upstream حفظ شود.

این روش همان بازی و منطق اصلی آن را هدف می‌گیرد؛ جایگزین‌کردن بازی با یک شبیه‌ساز یا ساخت یک پینبال تازه در برنامه نیست.

## وضعیت فعلی

- [x] مخزن پروژه ایجاد شد.
- [x] مسیر کد موتور و پورت Android مشخص شد.
- [x] زیرماژول Android upstream تعریف شد.
- [ ] بررسی کامل منابع و مجوز تک‌تک فایل‌های دارایی.
- [ ] ساخت و اجرای APK روی Android ARM64.
- [ ] آزمون کنترل لمسی، صدا، ذخیرهٔ رکورد و عملکرد روی دستگاه واقعی.

تا وقتی ساخت و آزمون واقعی انجام نشده، هیچ APKای «آماده» یا «تست‌شده» اعلام نمی‌شود.

## دریافت سورس

از دستور git clone --recurse-submodules استفاده کنید تا کد پورت Android هم دریافت شود:
https://github.com/arashrajabifar1-tech/SpaceCadet-Reborn.git

اگر مخزن را قبلاً بدون زیرماژول دریافت کرده‌اید، دستور git submodule update --init --recursive را اجرا کنید.

## ساخت Android

پورت upstream از Gradle، Android SDK، CMake و SDL2/SDL2_mixer استفاده می‌کند. پس از دریافت زیرماژول، وارد پوشه vendor/android-port شوید و assembleDebug را با Gradle اجرا کنید.

خروجی معمول Gradle در app/build/outputs/apk/debug/ قرار می‌گیرد. ساخت موفق هنوز به معنی تأیید عملکرد روی همهٔ گوشی‌ها نیست.

## دارایی‌های بازی و حق نشر

کد موتور و پورت، مجوزهای خودشان را دارند؛ این مجوزها به‌طور خودکار شامل فایل‌های داده، تصویر، فونت و صداهای Microsoft نمی‌شوند. این مخزن فعلاً هیچ ادعایی دربارهٔ مجوز بازتوزیع دارایی‌های اصلی ندارد و نباید فایل‌های استخراج‌شده از Windows XP بدون مجوز در این مخزن عمومی یا در انتشار عمومی APK قرار گیرند.

برای نسخهٔ شخصی دقیق، دارایی‌های اصلی باید از نسخه‌ای که کاربر قانوناً در اختیار دارد تهیه و به‌صورت محلی استفاده شوند. هیچ فایل اختصاصی را در commit، issue، release یا artifact عمومی بارگذاری نکنید.

## منابع upstream

- موتور اصلی: https://github.com/k4zmu2a/SpaceCadetPinball
- پورت Android: https://github.com/fexed/Pinball-on-Android
- پورت اولیه Android: https://github.com/iscle/SpaceCadetPinball

## مشارکت

هر تغییر در موتور، ورودی لمسی، صدا یا بسته‌بندی باید با هدف حفظ رفتار نسخهٔ Space Cadet انجام شود. تغییرات بصری یا گیم‌پلیِ شبیه‌سازگونه خارج از هدف پروژه‌اند.

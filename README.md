# 股票教材實戰 App (iPhone PWA + Android 原生 APK + FastAPI)

完整實作投資教材全部 5 個單元（780 頁精華）：
1. **單元 1 市場流動性**：美國 7 大流動性計分卡 (`SOMA / TGA / ON RRP / EFFR / M1 / M2`) + 中港 11 大流動性計分卡（含 `M2 - M1 > 7%` 極度悲觀逆向撈底偵測）。
2. **單元 2.0 & 2.1 利率與債券**：美國國債殖利率曲線 (`1M–30Y`)、四大緊急降息預警儀表 (`TB3SMFFM`, `HYG vs LQD 6W`, `SOFR-EFFR`, 遠期利差)。
3. **單元 3.0 宏觀板塊與基本面**：11 大 GICS 板塊輪動 (`40/30/20/10` 模型 + 崩盤保護開關)、商品超級週期四部曲、企業信用與槓桿排雷、**19 項個股泡沫監測儀 (`0–38` 分)**。
4. **單元 3.1 選股與進出場實戰**：支援任何美股、港股、台股及全球股票之 **Weinstein 四階段 + 套牢籌碼評級**、**Minervini 8 點趨勢模板**、**CAN SLIM 八大檢核**、**Code 33 三重加速**、**VCP / 杯柄 / 雙底 / 平底 / Darvas Box**、**Weinstein 整數迴避停損 + Swing Rule (`2A - B`) 目標價** 及 **Minervini 50/30/20 金字塔加碼計算機**。

---

## 📱 手機安裝方式（出街 4G/5G 隨身睇）

### 🍎 iPhone (iOS) / 跨平台全螢幕 PWA
1. 用 iPhone **Safari** 開啟：  
   👉 **https://davidleimototw-gif.github.io/stock-course-mobile-app/**
2. 點擊底部 **「分享」** ➔ **「加入主畫面」(Add to Home Screen)** ➔ **「新增」**。
3. 桌面即會出現專屬 App 圖示，全螢幕無網址列操作，支援離線瀏覽與 **盤中每 15 秒免 Key 自動即時更新報價**（及每交易日 GitHub Actions 自動更新快照）。

### 🤖 Android 原生 App (`.apk` v1.1.0 — 15秒盤中實時自動刷新版)
- 直接於手機下載並安裝 Release 版 `.apk`（免伺服器，直接透過手機網路即時抓取全球股票 K 線與 NY Fed 總經數據，支援美股盤前／盤後價）：
  - ⚡ **輕量極速版（推薦現代 64-bit Android 手機）**：👉 **[點此下載 stock-course-app-arm64.apk (v1.1.0)](https://github.com/davidleimototw-gif/stock-course-mobile-app/releases/download/v1.1.0/stock-course-app-arm64.apk)**
  - 📦 **全架構通用版（相容所有新舊款 Android 裝置）**：👉 **[點此下載 stock-course-app.apk (v1.1.0)](https://github.com/davidleimototw-gif/stock-course-mobile-app/releases/download/v1.1.0/stock-course-app.apk)**

---

## 🗂️ 專案架構
- `docs/`：iPhone / Android 全螢幕底部導覽列 PWA (`index.html`, `data.json`, `manifest.json`, `sw.js`)
- `flutter_mobile_app/`：Flutter 原生手機 App 原始碼 (`lib/course_engine.dart`, `lib/main.dart`)
- `backend/`：Python FastAPI 全市場即時計算引擎 (`macro_engine.py`, `stock_engine.py`, `app.py`)
- `.github/workflows/update_data.yml`：每交易日自動更新 `docs/data.json` 之排程
